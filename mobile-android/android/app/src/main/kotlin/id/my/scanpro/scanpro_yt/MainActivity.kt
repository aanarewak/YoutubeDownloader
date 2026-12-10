package id.my.scanpro.scanpro_yt

import android.content.Intent
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.webkit.CookieManager
import android.webkit.MimeTypeMap
import androidx.core.content.FileProvider
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.EventChannel
import io.flutter.plugin.common.MethodChannel
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.Executors

class MainActivity : FlutterActivity() {
    private val METHOD_CHANNEL = "id.my.scanpro.scanpro_yt/engine"
    private val EVENT_CHANNEL = "id.my.scanpro.scanpro_yt/progress"
    private val SHARE_CHANNEL = "id.my.scanpro.scanpro_yt/share"

    private val executor = Executors.newCachedThreadPool()
    private val mainHandler = Handler(Looper.getMainLooper())
    private val taskStates = ConcurrentHashMap<String, Map<String, Any>>()
    private var eventSink: EventChannel.EventSink? = null
    private var shareSink: EventChannel.EventSink? = null
    private var pendingSharedUrl: String? = null
    @Volatile private var isEngineReady = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val initial = extractUrlFromIntent(intent)
        if (!initial.isNullOrEmpty()) {
            pendingSharedUrl = initial
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        val url = extractUrlFromIntent(intent)
        if (!url.isNullOrEmpty()) {
            if (shareSink != null) {
                mainHandler.post { shareSink?.success(url) }
            } else {
                pendingSharedUrl = url
            }
        }
    }

    private fun extractUrlFromIntent(intent: Intent?): String? {
        if (intent == null) return null
        return when (intent.action) {
            Intent.ACTION_SEND -> {
                val sharedText = intent.getStringExtra(Intent.EXTRA_TEXT) ?: return null
                Regex("""https?://\S+""").find(sharedText)?.value
            }
            Intent.ACTION_VIEW -> intent.dataString
            else -> null
        }
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        EventChannel(flutterEngine.dartExecutor.binaryMessenger, EVENT_CHANNEL)
            .setStreamHandler(object : EventChannel.StreamHandler {
                override fun onListen(arguments: Any?, events: EventChannel.EventSink?) {
                    eventSink = events
                }
                override fun onCancel(arguments: Any?) {
                    eventSink = null
                }
            })

        EventChannel(flutterEngine.dartExecutor.binaryMessenger, SHARE_CHANNEL)
            .setStreamHandler(object : EventChannel.StreamHandler {
                override fun onListen(arguments: Any?, events: EventChannel.EventSink?) {
                    shareSink = events
                }
                override fun onCancel(arguments: Any?) {
                    shareSink = null
                }
            })

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, METHOD_CHANNEL)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "getInitialSharedUrl" -> {
                        val url = pendingSharedUrl
                        pendingSharedUrl = null
                        result.success(url)
                    }

                    "getActiveTaskStates" -> {
                        result.success(HashMap(taskStates))
                    }

                    "exportCookies" -> {
                        val targetPath = call.argument<String>("cookiePath") ?: ""
                        result.success(exportWebViewCookies(targetPath))
                    }

                    "clearCookies" -> {
                        val targetPath = call.argument<String>("cookiePath") ?: ""
                        try {
                            CookieManager.getInstance().removeAllCookies(null)
                            CookieManager.getInstance().flush()
                            if (targetPath.isNotEmpty()) File(targetPath).delete()
                        } catch (_: Throwable) {}
                        result.success(true)
                    }

                    "initEngine" -> {
                        executor.execute {
                            try {
                                ensureEngineInitialized()
                                mainHandler.post { result.success(true) }
                            } catch (t: Throwable) {
                                mainHandler.post {
                                    result.error("INIT_ERROR", t.message ?: t.javaClass.simpleName, null)
                                }
                            }
                        }
                    }

                    "updateYtDlp" -> {
                        executor.execute {
                            try {
                                ensureEngineInitialized()
                                val status = YoutubeDL.getInstance().updateYoutubeDL(applicationContext)
                                mainHandler.post { result.success(status?.name ?: "ALREADY_UP_TO_DATE") }
                            } catch (t: Throwable) {
                                mainHandler.post {
                                    result.error("UPDATE_ERROR", t.message ?: t.javaClass.simpleName, null)
                                }
                            }
                        }
                    }

                    "getDefaultOutputDir" -> {
                        result.success(getPublicDownloadDir().absolutePath)
                    }

                    "fetchInfo" -> {
                        val query = call.argument<String>("query") ?: ""
                        val cookiePath = call.argument<String>("cookiePath") ?: ""
                        executor.execute {
                            try {
                                ensureEngineInitialized()
                                val infoJson = probeVideoOrPlaylist(query, cookiePath)
                                mainHandler.post { result.success(infoJson) }
                            } catch (t: Throwable) {
                                mainHandler.post {
                                    result.error("FETCH_ERROR", t.message ?: t.javaClass.simpleName, null)
                                }
                            }
                        }
                    }

                    "startDownload" -> {
                        val args = call.arguments as? Map<*, *> ?: emptyMap<String, Any>()
                        executor.execute {
                            try {
                                executeDownloadTask(args)
                            } catch (t: Throwable) {
                                val taskId = args["taskId"] as? String ?: ""
                                if (taskId.isNotEmpty()) {
                                    emitEvent(taskId, "failed", 0.0, "Gagal", "Cek error", "", t.message ?: t.javaClass.simpleName)
                                }
                            }
                        }
                        result.success(true)
                    }

                    "cancelDownload" -> {
                        val taskId = call.argument<String>("taskId") ?: ""
                        val stopped = try {
                            YoutubeDL.getInstance().destroyProcessById(taskId)
                        } catch (_: Throwable) {
                            false
                        }
                        if (taskId.isNotEmpty()) {
                            emitEvent(taskId, "cancelled", 0.0, "Dibatalkan", "Dihentikan", "")
                        }
                        result.success(stopped)
                    }

                    "openFile" -> {
                        val filePath = call.argument<String>("filePath") ?: ""
                        result.success(openMediaFile(filePath))
                    }

                    "installApk" -> {
                        val apkPath = call.argument<String>("apkPath") ?: ""
                        result.success(triggerApkInstall(apkPath))
                    }

                    "openFolder" -> {
                        val folderPath = call.argument<String>("folderPath") ?: getPublicDownloadDir().absolutePath
                        result.success(openDownloadFolder(folderPath))
                    }

                    else -> result.notImplemented()
                }
            }
    }

    private fun exportWebViewCookies(targetPath: String): Boolean {
        if (targetPath.isEmpty()) return false
        return try {
            val cm = CookieManager.getInstance()
            cm.flush()
            val domains = listOf(
                "https://www.youtube.com" to ".youtube.com",
                "https://m.youtube.com" to ".youtube.com",
                "https://accounts.google.com" to ".google.com"
            )
            val seen = mutableSetOf<String>()
            val sb = StringBuilder("# Netscape HTTP Cookie File\n")
            var hasAuthCookie = false

            for ((url, domain) in domains) {
                val raw = cm.getCookie(url) ?: continue
                for (pair in raw.split(";")) {
                    val idx = pair.indexOf('=')
                    if (idx <= 0) continue
                    val name = pair.substring(0, idx).trim()
                    val value = pair.substring(idx + 1).trim()
                    val key = "$domain|$name"
                    if (seen.add(key)) {
                        sb.append("$domain\tTRUE\t/\tTRUE\t2147483647\t$name\t$value\n")
                        if (name in listOf("SID", "SAPISID", "__Secure-1PSID", "__Secure-3PSID", "LOGIN_INFO")) {
                            hasAuthCookie = true
                        }
                    }
                }
            }

            if (hasAuthCookie) {
                val outFile = File(targetPath)
                outFile.parentFile?.mkdirs()
                outFile.writeText(sb.toString(), Charsets.UTF_8)
            }
            hasAuthCookie
        } catch (_: Throwable) {
            false
        }
    }

    @Synchronized
    private fun ensureEngineInitialized() {
        if (!isEngineReady) {
            YoutubeDL.getInstance().init(applicationContext)
            FFmpeg.getInstance().init(applicationContext)
            isEngineReady = true
        }
    }

    private fun getPublicDownloadDir(): File {
        val base = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS)
        val appDir = File(base, "ScanproYT")
        if (!appDir.exists()) appDir.mkdirs()
        return appDir
    }

    private fun buildStrategyChain(cookiePath: String): List<List<String>> {
        val base = listOf("--force-ipv4", "--geo-bypass")
        val cFile = File(cookiePath)
        return if (cookiePath.isNotEmpty() && cFile.exists() && cFile.length() > 50L) {
            listOf(
                base + listOf("--cookies", cookiePath),
                base + listOf("--cookies", cookiePath, "--extractor-args", "youtube:player_client=tv,web_safari,web"),
                base + listOf("--extractor-args", "youtube:player_client=tv,web_safari"),
                base
            )
        } else {
            listOf(
                base,
                base + listOf("--extractor-args", "youtube:player_client=tv,web_safari"),
                base + listOf("--extractor-args", "youtube:player_client=android_vr,ios,mweb")
            )
        }
    }

    private fun probeVideoOrPlaylist(rawQuery: String, cookiePath: String): String {
        var target = rawQuery.trim()
        if (!target.startsWith("http://") && !target.startsWith("https://")) {
            target = if (Regex("^[A-Za-z0-9_-]{11}$").matches(target)) {
                "https://www.youtube.com/watch?v=$target"
            } else {
                "ytsearch1:$target"
            }
        }

        val strategies = buildStrategyChain(cookiePath)
        var bestJson: JSONObject? = null
        var bestMaxHeight = -1
        var usedStrategy = strategies.first()
        var lastError = "Gagal terhubung ke YouTube."

        for (strat in strategies) {
            try {
                val req = YoutubeDLRequest(target)
                req.addOption("--flat-playlist")
                req.addOption("--dump-single-json")
                applyStrategyOptions(req, strat)

                val resp = YoutubeDL.getInstance().execute(req)
                val out = resp.out.trim()
                if (out.isNotEmpty()) {
                    val parsed = JSONObject(out)
                    if (parsed.optString("_type") == "playlist") {
                        bestJson = parsed
                        usedStrategy = strat
                        break
                    }
                    val maxH = extractMaxHeight(parsed)
                    if (maxH > bestMaxHeight) {
                        bestMaxHeight = maxH
                        bestJson = parsed
                        usedStrategy = strat
                    }
                    if (bestMaxHeight >= 720) break
                }
            } catch (t: Throwable) {
                lastError = t.message ?: lastError
            }
        }

        var data = bestJson ?: throw Exception(lastError)

        if (data.optString("_type") == "playlist" && target.startsWith("ytsearch1:")) {
            val entries = data.optJSONArray("entries")
            if (entries == null || entries.length() == 0) throw Exception("Video tidak ditemukan.")
            val first = entries.getJSONObject(0)
            val firstUrl = first.optString("url").ifEmpty {
                "https://www.youtube.com/watch?v=${first.optString("id")}"
            }
            val req2 = YoutubeDLRequest(firstUrl)
            req2.addOption("--no-playlist")
            req2.addOption("--dump-single-json")
            applyStrategyOptions(req2, usedStrategy)
            val resp2 = YoutubeDL.getInstance().execute(req2)
            data = JSONObject(resp2.out.trim())
        }

        if (data.optString("_type") == "playlist" && data.has("entries")) {
            val rawEntries = data.getJSONArray("entries")
            val cleanEntries = JSONArray()
            for (i in 0 until rawEntries.length()) {
                val entry = rawEntries.optJSONObject(i) ?: continue
                val vidId = entry.optString("id")
                val vidUrl = entry.optString("url").ifEmpty {
                    if (vidId.isNotEmpty()) "https://www.youtube.com/watch?v=$vidId" else ""
                }
                if (vidUrl.isEmpty()) continue

                val item = JSONObject()
                item.put("id", vidId)
                item.put("url", vidUrl)
                item.put("title", entry.optString("title", "Untitled Video"))
                item.put("author", entry.optString("uploader").ifEmpty { entry.optString("channel", "YouTube") })
                item.put("duration", entry.optDouble("duration", 0.0))
                item.put("thumbnail", if (vidId.isNotEmpty()) "https://i.ytimg.com/vi/$vidId/hqdefault.jpg" else "")
                cleanEntries.put(item)
            }
            if (cleanEntries.length() == 0) throw Exception("Playlist kosong atau bersifat pribadi.")
            val resObj = JSONObject()
            resObj.put("kind", "playlist")
            resObj.put("title", data.optString("title", "YouTube Playlist"))
            resObj.put("entries", cleanEntries)
            return resObj.toString()
        }

        val resFps = mutableMapOf<Int, Int>()
        val formats = data.optJSONArray("formats") ?: JSONArray()
        for (i in 0 until formats.length()) {
            val f = formats.optJSONObject(i) ?: continue
            val h = f.optInt("height", 0)
            val vcodec = f.optString("vcodec", "none")
            if (h > 0 && vcodec != "none") {
                val fps = Math.round(f.optDouble("fps", 30.0)).toInt()
                if (fps > (resFps[h] ?: 0)) resFps[h] = fps
            }
        }

        val sortedHeights = resFps.keys.sortedDescending()
        val heightsArr = JSONArray()
        val fpsMapObj = JSONObject()
        for (h in sortedHeights) {
            heightsArr.put(h)
            fpsMapObj.put(h.toString(), resFps[h] ?: 30)
        }

        val vidId = data.optString("id")
        val thumbUrl = if (vidId.isNotEmpty()) {
            "https://i.ytimg.com/vi/$vidId/hqdefault.jpg"
        } else {
            data.optString("thumbnail")
        }

        val outObj = JSONObject()
        outObj.put("kind", "video")
        outObj.put("id", vidId)
        outObj.put("url", data.optString("webpage_url").ifEmpty { target })
        outObj.put("title", data.optString("title", "Unknown Video"))
        outObj.put("author", data.optString("uploader").ifEmpty { data.optString("channel", "YouTube") })
        outObj.put("duration", data.optDouble("duration", 0.0))
        outObj.put("thumbnail", thumbUrl)
        outObj.put("available_resolutions", heightsArr)
        outObj.put("res_fps", fpsMapObj)
        return outObj.toString()
    }

    private fun extractMaxHeight(info: JSONObject): Int {
        var maxH = 0
        val formats = info.optJSONArray("formats") ?: return 0
        for (i in 0 until formats.length()) {
            val f = formats.optJSONObject(i) ?: continue
            if (f.optString("vcodec", "none") != "none") {
                val h = f.optInt("height", 0)
                if (h > maxH) maxH = h
            }
        }
        return maxH
    }

    private fun applyStrategyOptions(req: YoutubeDLRequest, strat: List<String>) {
        var i = 0
        while (i < strat.size) {
            val flag = strat[i]
            if (flag == "--cookies" || flag == "--extractor-args") {
                if (i + 1 < strat.size) {
                    req.addOption(flag, strat[i + 1])
                    i += 2
                    continue
                }
            } else {
                req.addOption(flag)
            }
            i++
        }
    }

    private fun executeDownloadTask(args: Map<*, *>) {
        val taskId = args["taskId"] as? String ?: return
        val url = args["url"] as? String ?: return
        val rawTitle = args["title"] as? String ?: "Scanpro_Video"
        val mode = args["mode"] as? String ?: "video"
        val targetHeight = (args["height"] as? Number)?.toInt() ?: 0
        val upscaleMode = args["upscale"] as? String ?: "none"
        val embedMetadata = args["embedMetadata"] as? Boolean ?: true
        val embedSubtitles = args["embedSubtitles"] as? Boolean ?: false
        val skipExisting = args["skipExisting"] as? Boolean ?: false
        val cookiePath = args["cookiePath"] as? String ?: ""
        val customOutDir = args["outputDir"] as? String ?: ""

        val outDir = if (customOutDir.isNotEmpty()) File(customOutDir) else getPublicDownloadDir()
        if (!outDir.exists()) outDir.mkdirs()

        val safeTitle = sanitizeFilename(rawTitle)
        val strategies = buildStrategyChain(cookiePath)

        try {
            ensureEngineInitialized()

            var needUpscale = (upscaleMode == "force")
            if (mode == "video" && upscaleMode == "auto" && targetHeight > 0) {
                emitEvent(taskId, "running", 2.0, "Cek resolusi", "Memeriksa...", "")
                for (strat in strategies) {
                    try {
                        val pReq = YoutubeDLRequest(url)
                        pReq.addOption("--no-playlist")
                        pReq.addOption("--dump-single-json")
                        applyStrategyOptions(pReq, strat)
                        val pResp = YoutubeDL.getInstance().execute(pReq)
                        val pObj = JSONObject(pResp.out.trim())
                        val maxH = extractMaxHeight(pObj)
                        if (maxH >= 720 || strat == strategies.last()) {
                            needUpscale = targetHeight > maxH
                            break
                        }
                    } catch (_: Throwable) {}
                }
            }

            var lastErr = "Gagal mengunduh media."
            for (strat in strategies) {
                try {
                    val req = YoutubeDLRequest(url)
                    req.addOption("--continue")
                    req.addOption("--no-playlist")
                    req.addOption("--newline")
                    applyStrategyOptions(req, strat)

                    if (skipExisting) req.addOption("--no-overwrites")
                    if (embedMetadata) {
                        req.addOption("--embed-metadata")
                        req.addOption("--embed-thumbnail")
                    }
                    if (embedSubtitles) {
                        req.addOption("--write-auto-subs")
                        req.addOption("--embed-subs")
                        req.addOption("--sub-langs", "id,en")
                    }

                    val expectedFile: File
                    if (mode == "audio") {
                        expectedFile = File(outDir, "$safeTitle.mp3")
                        req.addOption("-x")
                        req.addOption("--audio-format", "mp3")
                        req.addOption("--audio-quality", "192K")
                        req.addOption("-o", File(outDir, "$safeTitle.%(ext)s").absolutePath)
                    } else if (needUpscale && targetHeight > 0) {
                        val suffix = "[${targetHeight}p Upscale]"
                        expectedFile = File(outDir, "$safeTitle $suffix.mp4")
                        req.addOption("-f", "bestvideo+bestaudio/best")
                        req.addOption("--merge-output-format", "mp4")
                        req.addOption("--recode-video", "mp4")
                        req.addOption(
                            "--postprocessor-args",
                            "VideoConvertor:-vf scale=-2:$targetHeight:flags=lanczos -pix_fmt yuv420p -c:v libx264 -preset veryfast -crf 23 -c:a copy"
                        )
                        req.addOption("-o", File(outDir, "$safeTitle $suffix.%(ext)s").absolutePath)
                    } else {
                        val resTag = if (targetHeight > 0) "${targetHeight}p" else "Best"
                        expectedFile = File(outDir, "$safeTitle [$resTag].mp4")
                        val fmt = if (targetHeight > 0) {
                            "bestvideo[height<=$targetHeight]+bestaudio/best[height<=$targetHeight]"
                        } else {
                            "bestvideo+bestaudio/best"
                        }
                        req.addOption("-f", fmt)
                        req.addOption("--merge-output-format", "mp4")
                        req.addOption("-o", File(outDir, "$safeTitle [$resTag].%(ext)s").absolutePath)
                    }

                    val speedRegex = Regex("""at\s+([0-9.]+\s*[KMG]i?B/s)""")
                    val resp = YoutubeDL.getInstance().execute(req, taskId) { progress, eta, line ->
                        val cleanPct = if (progress >= 0f) progress.toDouble().coerceIn(0.0, 99.5) else 0.0
                        val stage = when {
                            line.contains("[VideoConvertor]") || line.contains("frame=") -> "Upscale FFmpeg"
                            line.contains("[Merger]") -> "Menggabungkan"
                            line.contains("[ExtractAudio]") -> "Konversi MP3"
                            mode == "audio" -> "Unduh MP3"
                            else -> "Mengunduh"
                        }
                        val spdMatch = speedRegex.find(line)
                        val speedStr = spdMatch?.groupValues?.get(1) ?: (if (eta > 0) "ETA ${eta}s" else "Berjalan...")
                        emitEvent(taskId, "running", cleanPct, stage, speedStr, "")
                    }

                    if (resp.exitCode == 0) {
                        val finalFile = resolveOutputFile(expectedFile, outDir, safeTitle, if (mode == "audio") ".mp3" else ".mp4")
                        MediaScannerConnection.scanFile(applicationContext, arrayOf(finalFile.absolutePath), null, null)
                        emitEvent(taskId, "done", 100.0, "Selesai", "Tersimpan", finalFile.absolutePath)
                        return
                    }
                } catch (t: Throwable) {
                    val msg = t.message ?: "Gagal memproses"
                    if (msg.contains("destroyed", ignoreCase = true) || msg.contains("cancel", ignoreCase = true)) {
                        emitEvent(taskId, "cancelled", 0.0, "Dibatalkan", "Dihentikan", "")
                        return
                    }
                    lastErr = msg
                }
            }

            emitEvent(taskId, "failed", 0.0, "Gagal", "Cek error", "", lastErr)
        } catch (t: Throwable) {
            emitEvent(taskId, "failed", 0.0, "Gagal", "Cek error", "", t.message ?: "Terjadi kesalahan")
        }
    }

    private fun resolveOutputFile(expected: File, dir: File, prefix: String, ext: String): File {
        if (expected.exists()) return expected
        val candidates = dir.listFiles { f ->
            f.isFile && f.name.startsWith(prefix) && f.name.endsWith(ext, ignoreCase = true)
        }?.sortedByDescending { it.lastModified() }
        return candidates?.firstOrNull() ?: expected
    }

    private fun sanitizeFilename(name: String): String {
        val cleaned = name.replace(Regex("""[\\/*?:"<>|]"""), "_").trim()
        return if (cleaned.isEmpty()) "Scanpro_Video" else cleaned.take(120)
    }

    private fun emitEvent(
        taskId: String,
        status: String,
        progress: Double,
        stage: String,
        speed: String,
        filePath: String,
        error: String = ""
    ) {
        val payload = mapOf(
            "taskId" to taskId,
            "status" to status,
            "progress" to progress,
            "stage" to stage,
            "speed" to speed,
            "filePath" to filePath,
            "error" to error
        )
        taskStates[taskId] = payload
        mainHandler.post { eventSink?.success(payload) }
    }

    private fun triggerApkInstall(apkPath: String): String {
        return try {
            val file = File(apkPath)
            if (!file.exists()) return "FILE_NOT_FOUND"

            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) {
                if (!packageManager.canRequestPackageInstalls()) {
                    val permIntent = Intent(
                        android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                        Uri.parse("package:$packageName")
                    ).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    startActivity(permIntent)
                    return "NEED_PERMISSION"
                }
            }

            val uri: Uri = FileProvider.getUriForFile(this, "${packageName}.fileprovider", file)
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "application/vnd.android.package-archive")
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            "STARTED"
        } catch (t: Throwable) {
            "ERROR: ${t.message}"
        }
    }

    private fun openMediaFile(path: String): Boolean {
        return try {
            val file = File(path)
            if (!file.exists()) return false
            val uri: Uri = FileProvider.getUriForFile(this, "${packageName}.fileprovider", file)
            val ext = file.extension.lowercase()
            val mime = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext)
                ?: if (ext == "mp3") "audio/*" else "video/*"
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, mime)
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(Intent.createChooser(intent, "Putar dengan"))
            true
        } catch (_: Throwable) {
            false
        }
    }

    private fun openDownloadFolder(folderPath: String): Boolean {
        return try {
            val dir = File(folderPath)
            val uri = Uri.parse(dir.absolutePath)
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "resource/folder")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            if (intent.resolveActivity(packageManager) != null) {
                startActivity(intent)
            } else {
                val dlIntent = Intent(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                startActivity(dlIntent)
            }
            true
        } catch (_: Throwable) {
            false
        }
    }
}