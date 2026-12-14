import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:path_provider/path_provider.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:webview_flutter/webview_flutter.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ScanproYtApp());
}

class ScanproYtApp extends StatefulWidget {
  const ScanproYtApp({super.key});

  @override
  State<ScanproYtApp> createState() => _ScanproYtAppState();
}

class _ScanproYtAppState extends State<ScanproYtApp> {
  ThemeMode _themeMode = ThemeMode.dark;

  void _toggleTheme() {
    setState(() {
      _themeMode = _themeMode == ThemeMode.dark ? ThemeMode.light : ThemeMode.dark;
    });
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'YouTube Downloader',
      debugShowCheckedModeBanner: false,
      themeMode: _themeMode,
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.light,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFFF59E0B),
          brightness: Brightness.light,
        ),
        scaffoldBackgroundColor: const Color(0xFFF8FAFC),
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFFF59E0B),
          brightness: Brightness.dark,
        ),
        scaffoldBackgroundColor: const Color(0xFF0E0E12),
      ),
      home: HomeScreen(
        isDark: _themeMode == ThemeMode.dark,
        onToggleTheme: _toggleTheme,
      ),
    );
  }
}

class DownloadTaskItem {
  final String id;
  final String url;
  final String title;
  final String thumbnail;
  final String badge;
  final String mode;
  final int height;
  final String upscale;

  String status;
  double progress;
  String stage;
  String speed;
  String filePath;
  String error;

  DownloadTaskItem({
    required this.id,
    required this.url,
    required this.title,
    required this.thumbnail,
    required this.badge,
    required this.mode,
    required this.height,
    required this.upscale,
    this.status = 'queued',
    this.progress = 0.0,
    this.stage = 'Menunggu...',
    this.speed = 'Antrean',
    this.filePath = '',
    this.error = '',
  });

  Map<String, dynamic> toJson() => {
        'id': id,
        'url': url,
        'title': title,
        'thumbnail': thumbnail,
        'badge': badge,
        'mode': mode,
        'height': height,
        'upscale': upscale,
        'status': status,
        'progress': progress,
        'stage': stage,
        'speed': speed,
        'filePath': filePath,
        'error': error,
      };

  factory DownloadTaskItem.fromJson(Map<String, dynamic> j) => DownloadTaskItem(
        id: j['id']?.toString() ?? '',
        url: j['url']?.toString() ?? '',
        title: j['title']?.toString() ?? 'Video',
        thumbnail: j['thumbnail']?.toString() ?? '',
        badge: j['badge']?.toString() ?? 'MP4',
        mode: j['mode']?.toString() ?? 'video',
        height: (j['height'] as num?)?.toInt() ?? 0,
        upscale: j['upscale']?.toString() ?? 'none',
        status: j['status']?.toString() ?? 'queued',
        progress: (j['progress'] as num?)?.toDouble() ?? 0.0,
        stage: j['stage']?.toString() ?? 'Menunggu...',
        speed: j['speed']?.toString() ?? '',
        filePath: j['filePath']?.toString() ?? '',
        error: j['error']?.toString() ?? '',
      );
}

class HomeScreen extends StatefulWidget {
  final bool isDark;
  final VoidCallback onToggleTheme;

  const HomeScreen({
    super.key,
    required this.isDark,
    required this.onToggleTheme,
  });

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  static const String kAppVersion = '1.0.3';
  static const String kGithubRepo = 'aanarewak/YoutubeDownloader';
  static const MethodChannel _engine = MethodChannel('id.my.scanpro.scanpro_yt/engine');
  static const EventChannel _progressChannel = EventChannel('id.my.scanpro.scanpro_yt/progress');
  static const EventChannel _shareChannel = EventChannel('id.my.scanpro.scanpro_yt/share');

  final TextEditingController _urlCtrl = TextEditingController();
  final List<DownloadTaskItem> _tasks = [];

  int _tabIndex = 0;
  bool _isFetching = false;
  bool _isLoggedIn = false;
  String _cookiePath = '';
  String _tasksStatePath = '';
  String _outputDir = '/storage/emulated/0/Download/ScanproYT';

  int _parallelLimit = 2;
  bool _embedMetadata = true;
  bool _embedSubtitles = false;
  bool _skipExisting = false;

  late final WebViewController _browserCtrl;
  String _browserCurrentUrl = 'https://m.youtube.com';
  int _browserLoadPct = 0;
  int _adsBlockedCount = 0;

  StreamSubscription? _progSub;
  StreamSubscription? _shareSub;

  static const List<String> _adHosts = [
    'doubleclick.net',
    'googlesyndication.com',
    'googleadservices.com',
    'adservice.google.com',
    'pagead2.googlesyndication.com',
    'ads.youtube.com',
    'pubads.g.doubleclick.net',
    'securepubads.g.doubleclick.net',
  ];

  // Menyaring iklan pada API youtubei (fetch & XHR) + CSS Hider + Auto-Skipper 16x
  static const String _adBlockScript = '''
    (function() {
      function notifyBlocked(n) {
        try {
          if (window.ScanproAdBlock && n > 0) {
            window.ScanproAdBlock.postMessage(String(n));
          }
        } catch(e) {}
      }

      const adKeys = new Set([
        'adPlacements',
        'playerAds',
        'adSlots',
        'adSlotRenderer',
        'promotedSparklesWebRenderer',
        'inFeedAdLayoutRenderer',
        'promotedVideoRenderer',
        'companionAdRenderer',
        'statementBannerRenderer',
        'masthead',
        'bannerPromoRenderer'
      ]);

      function stripAdsFromJson(obj) {
        let count = 0;
        function walk(node) {
          if (!node || typeof node !== 'object') return;
          if (Array.isArray(node)) {
            for (let i = node.length - 1; i >= 0; i--) {
              const item = node[i];
              if (item && typeof item === 'object') {
                let hasAdKey = false;
                for (const k of Object.keys(item)) {
                  if (adKeys.has(k)) {
                    hasAdKey = true;
                    break;
                  }
                }
                if (hasAdKey) {
                  node.splice(i, 1);
                  count++;
                  continue;
                }
              }
              walk(item);
            }
          } else {
            for (const key of Object.keys(node)) {
              if (adKeys.has(key)) {
                delete node[key];
                count++;
              } else {
                walk(node[key]);
              }
            }
          }
        }
        walk(obj);
        return count;
      }

      if (!window.__scanproNetHooked) {
        window.__scanproNetHooked = true;

        const origFetch = window.fetch;
        window.fetch = async function(input, init) {
          const url = typeof input === 'string' ? input : (input && input.url ? input.url : '');
          if (url.includes('/pagead/') || url.includes('doubleclick.net') || url.includes('/api/stats/ads')) {
            notifyBlocked(1);
            return new Response('', { status: 204 });
          }
          const resp = await origFetch.apply(this, arguments);
          if (url.includes('/youtubei/v1/')) {
            try {
              const clone = resp.clone();
              const text = await clone.text();
              if (text && (text.includes('adPlacements') || text.includes('playerAds') || text.includes('adSlots') || text.includes('adSlotRenderer'))) {
                const json = JSON.parse(text);
                const removed = stripAdsFromJson(json);
                if (removed > 0) {
                  notifyBlocked(removed);
                  return new Response(JSON.stringify(json), {
                    status: resp.status,
                    statusText: resp.statusText,
                    headers: resp.headers
                  });
                }
              }
            } catch(e) {}
          }
          return resp;
        };

        const origOpen = XMLHttpRequest.prototype.open;
        const origSend = XMLHttpRequest.prototype.send;
        XMLHttpRequest.prototype.open = function(method, url) {
          this.__scanproUrl = typeof url === 'string' ? url : '';
          return origOpen.apply(this, arguments);
        };
        XMLHttpRequest.prototype.send = function() {
          if (this.__scanproUrl && this.__scanproUrl.includes('/youtubei/v1/')) {
            this.addEventListener('readystatechange', function() {
              if (this.readyState === 4 && this.responseText) {
                try {
                  if (this.responseText.includes('adPlacements') || this.responseText.includes('playerAds') || this.responseText.includes('adSlots')) {
                    const json = JSON.parse(this.responseText);
                    const removed = stripAdsFromJson(json);
                    if (removed > 0) {
                      notifyBlocked(removed);
                      const cleaned = JSON.stringify(json);
                      Object.defineProperty(this, 'responseText', { get: () => cleaned });
                      Object.defineProperty(this, 'response', { get: () => cleaned });
                    }
                  }
                } catch(e) {}
              }
            });
          }
          return origSend.apply(this, arguments);
        };
      }

      if (!document.getElementById('scanpro-adblock-css')) {
        const style = document.createElement('style');
        style.id = 'scanpro-adblock-css';
        style.textContent = `
          .ytp-ad-module, .ytp-ad-overlay-container, #player-ads,
          ytd-ad-slot-renderer, ytm-ad-slot-renderer,
          ytm-promoted-sparkles-web-renderer, ytm-promoted-video-renderer,
          ytm-in-feed-ad-layout-renderer, ytm-companion-ad-renderer,
          ytm-statement-banner-renderer, ytm-masthead-ad-v3-renderer,
          [layout="display-ad-"], .ad-showing .ytp-ad-player-overlay {
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
            max-height: 0 !important;
          }
        `;
        (document.head || document.documentElement).appendChild(style);
      }

      if (!window.__scanproSkipTimer) {
        window.__scanproSkipTimer = setInterval(function() {
          const adShowing = document.querySelector('.ad-showing, .ad-interrupting');
          const video = document.querySelector('video');
          if (adShowing && video) {
            video.muted = true;
            video.playbackRate = 16.0;
            if (isFinite(video.duration) && video.duration > 0) {
              video.currentTime = video.duration;
            }
          }
          const skipBtns = document.querySelectorAll(
            '.ytp-ad-skip-button, .ytp-ad-skip-button-modern, .ytp-skip-ad-button, [class*="skip-button"]'
          );
          skipBtns.forEach(function(btn) {
            try {
              btn.click();
              notifyBlocked(1);
            } catch(e) {}
          });
        }, 250);
      }
    })();
  ''';

  @override
  void initState() {
    super.initState();
    _initBrowser();
    _bootstrapApp();
  }

  void _initBrowser() {
    _browserCtrl = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setUserAgent(
        'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36',
      )
      ..addJavaScriptChannel(
        'ScanproAdBlock',
        onMessageReceived: (msg) {
          final add = int.tryParse(msg.message) ?? 1;
          if (mounted) {
            setState(() => _adsBlockedCount += add);
          }
        },
      )
      ..setNavigationDelegate(
        NavigationDelegate(
          onProgress: (pct) {
            if (mounted) setState(() => _browserLoadPct = pct);
            if (pct >= 30) {
              _browserCtrl.runJavaScript(_adBlockScript);
            }
          },
          onUrlChange: (change) {
            if (change.url != null && mounted) {
              setState(() => _browserCurrentUrl = change.url!);
              _browserCtrl.runJavaScript(_adBlockScript);
            }
          },
          onPageStarted: (url) {
            _browserCtrl.runJavaScript(_adBlockScript);
          },
          onPageFinished: (url) async {
            await _browserCtrl.runJavaScript(_adBlockScript);
            await _syncCookiesFromWebView();
          },
          onNavigationRequest: (req) {
            final lower = req.url.toLowerCase();
            final isAd = _adHosts.any((h) => lower.contains(h)) ||
                lower.contains('/pagead/') ||
                lower.contains('/api/stats/ads');
            if (isAd) {
              if (mounted) setState(() => _adsBlockedCount++);
              return NavigationDecision.prevent;
            }
            return NavigationDecision.navigate;
          },
        ),
      )
      ..loadRequest(Uri.parse('https://m.youtube.com'));
  }

  Future<void> _bootstrapApp() async {
    await _requestStoragePermissions();
    await Future.delayed(const Duration(milliseconds: 400));

    final docDir = await getApplicationDocumentsDirectory();
    _cookiePath = '${docDir.path}/yt_cookies.txt';
    _tasksStatePath = '${docDir.path}/tasks_state.json';

    await _restoreSavedTasks();

    try {
      final defDir = await _engine.invokeMethod<String>('getDefaultOutputDir');
      if (defDir != null && defDir.isNotEmpty) {
        _outputDir = defDir;
      }
    } catch (_) {}

    await _syncCookiesFromWebView();

    _progSub = _progressChannel.receiveBroadcastStream().listen(_onEngineProgress);
    _shareSub = _shareChannel.receiveBroadcastStream().listen((event) {
      if (event is String && event.isNotEmpty) {
        _handleIncomingUrl(event);
      }
    });

    unawaited(_checkForAppUpdate());
    unawaited(_engine.invokeMethod('initEngine').then((_) {
      _engine.invokeMethod('updateYtDlp').catchError((_) {});
    }).catchError((_) {}));

    try {
      final initialUrl = await _engine.invokeMethod<String>('getInitialSharedUrl');
      if (initialUrl != null && initialUrl.isNotEmpty) {
        _handleIncomingUrl(initialUrl);
      }
    } catch (_) {}
  }

  Future<void> _restoreSavedTasks() async {
    try {
      final file = File(_tasksStatePath);
      if (await file.exists()) {
        final raw = await file.readAsString();
        final decoded = jsonDecode(raw);
        if (decoded is List) {
          final restored = decoded
              .whereType()
              .map((e) => DownloadTaskItem.fromJson(Map<String, dynamic>.from(e)))
              .toList();
          if (mounted) {
            setState(() {
              _tasks.clear();
              _tasks.addAll(restored);
            });
          }
        }
      }
      final nativeStates = await _engine.invokeMethod('getActiveTaskStates');
      if (nativeStates != null && mounted) {
        setState(() {
          for (final item in _tasks) {
            final st = nativeStates[item.id];
            if (st is Map) {
              item.status = st['status']?.toString() ?? item.status;
              item.progress = (st['progress'] as num?)?.toDouble() ?? item.progress;
              item.stage = st['stage']?.toString() ?? item.stage;
              item.speed = st['speed']?.toString() ?? item.speed;
              if ((st['filePath']?.toString() ?? '').isNotEmpty) {
                item.filePath = st['filePath'].toString();
              }
            }
          }
        });
      }
    } catch (_) {}
  }

  Future<void> _persistTasks() async {
    if (_tasksStatePath.isEmpty) return;
    try {
      final file = File(_tasksStatePath);
      final encoded = jsonEncode(_tasks.map((e) => e.toJson()).toList());
      await file.writeAsString(encoded);
    } catch (_) {}
  }

  Future<void> _requestStoragePermissions() async {
    await [
      Permission.storage,
      Permission.videos,
      Permission.audio,
      Permission.notification,
    ].request();
  }

  Future<void> _syncCookiesFromWebView() async {
    if (_cookiePath.isEmpty) return;
    try {
      final ok = await _engine.invokeMethod<bool>('exportCookies', {'cookiePath': _cookiePath});
      if (mounted && ok != null) {
        setState(() => _isLoggedIn = ok);
      }
    } catch (_) {}
  }

  void _handleIncomingUrl(String url) {
    if (!mounted) return;
    setState(() {
      _tabIndex = 0;
      _urlCtrl.text = url.trim();
    });
    _fetchVideoInfo(url.trim());
  }

  @override
  void dispose() {
    _progSub?.cancel();
    _shareSub?.cancel();
    _urlCtrl.dispose();
    super.dispose();
  }

  bool _isNewerVersion(String remote, String local) {
    final rParts = remote.replaceAll(RegExp(r'[^0-9.]'), '').split('.');
    final lParts = local.replaceAll(RegExp(r'[^0-9.]'), '').split('.');
    final maxLen = rParts.length > lParts.length ? rParts.length : lParts.length;
    for (int i = 0; i < maxLen; i++) {
      final r = i < rParts.length ? (int.tryParse(rParts[i]) ?? 0) : 0;
      final l = i < lParts.length ? (int.tryParse(lParts[i]) ?? 0) : 0;
      if (r > l) return true;
      if (r < l) return false;
    }
    return false;
  }

  Future<void> _checkForAppUpdate() async {
    try {
      final client = HttpClient()..connectionTimeout = const Duration(seconds: 10);
      final req = await client.getUrl(
        Uri.parse('https://api.github.com/repos/$kGithubRepo/releases?per_page=15'),
      );
      req.headers.set('User-Agent', 'ScanproYT-Android-Updater');
      req.headers.set('Accept', 'application/vnd.github+json');
      final resp = await req.close();
      if (resp.statusCode != 200) return;

      final body = await resp.transform(utf8.decoder).join();
      final releases = jsonDecode(body);
      if (releases is! List) return;

      String bestVer = kAppVersion;
      String? apkUrl;
      String releaseNotes = '';

      for (final rel in releases) {
        if (rel is! Map || rel['draft'] == true || rel['prerelease'] == true) continue;
        final tag = (rel['tag_name'] ?? '').toString();
        if (!tag.toLowerCase().startsWith('android-v')) continue;

        final ver = tag.replaceFirst(RegExp(r'^android-v', caseSensitive: false), '');
        if (_isNewerVersion(ver, bestVer)) {
          final assets = rel['assets'];
          if (assets is List) {
            for (final asset in assets) {
              if (asset is Map) {
                final name = (asset['name'] ?? '').toString().toLowerCase();
                final dlUrl = (asset['browser_download_url'] ?? '').toString();
                if (name.endsWith('.apk') && dlUrl.isNotEmpty) {
                  bestVer = ver;
                  apkUrl = dlUrl;
                  releaseNotes = (rel['body'] ?? '').toString();
                  break;
                }
              }
            }
          }
        }
      }

      if (apkUrl != null && mounted) {
        await _showForcedUpdateDialog(bestVer, apkUrl, releaseNotes);
      }
    } catch (_) {}
  }

  Future<void> _showAboutAppDialog() async {
    Future<void> openExternal(String url) async {
      await Clipboard.setData(ClipboardData(text: url));
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Tautan disalin ke clipboard: $url')));
      }
    }
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Row(
          children: [
            const Icon(Icons.play_circle_fill_rounded, color: Color(0xFFEF4444), size: 28),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text('Scanpro YT Downloader', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                  Text('Versi v$kAppVersion \u2022 Android', style: TextStyle(fontSize: 12, color: Theme.of(ctx).colorScheme.onSurfaceVariant)),
                ],
              ),
            ),
          ],
        ),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: const [
              Text('Pengembang: Moh. Aan Khunaifi (Scanpro)', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
              SizedBox(height: 10),
              Text(
                '\u2022 Unduh video YouTube hingga 1080p60 / 4K & audio MP3 192kbps\n'
                '\u2022 Playlist multi-select dengan antrean paralel\n'
                '\u2022 Auto-Upscale video langsung di perangkat via FFmpeg\n'
                '\u2022 Browser YT Tanpa Iklan (No Ads) & integrasi menu Share YouTube\n'
                '\u2022 Login Akun Google & Auto-Update otomatis dari GitHub',
                style: TextStyle(fontSize: 12.5, height: 1.45),
              ),
            ],
          ),
        ),
        actions: [
          TextButton.icon(
            onPressed: () => openExternal('https://github.com/aanarewak/YoutubeDownloader'),
            icon: const Icon(Icons.code_rounded, size: 18),
            label: const Text('GitHub'),
          ),
          TextButton.icon(
            onPressed: () => openExternal('https://saweria.co/aanarewak'),
            icon: const Icon(Icons.favorite_rounded, size: 18),
            label: const Text('Saweria'),
          ),
          FilledButton(onPressed: () => Navigator.pop(ctx), child: const Text('Tutup')),
        ],
      ),
    );
  }

  Future<void> _showForcedUpdateDialog(String newVersion, String apkUrl, String notes) async {
    double dlProgress = 0.0;
    String statusText = 'Mengunduh pembaruan v$newVersion...';
    String? downloadedApkPath;
    bool isDownloading = true;
    bool startedDownload = false;

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          Future<void> runDownloadAndInstall() async {
            setDialogState(() {
              isDownloading = true;
              dlProgress = 0.0;
              statusText = 'Menghubungkan ke server GitHub...';
            });
            try {
              final cacheDir = await getTemporaryDirectory();
              final savePath = '${cacheDir.path}/ScanproYT_update_v$newVersion.apk';
              final outFile = File(savePath);
              if (await outFile.exists()) await outFile.delete();

              final client = HttpClient();
              final req = await client.getUrl(Uri.parse(apkUrl));
              req.headers.set('User-Agent', 'ScanproYT-Android-Updater');
              final resp = await req.close();

              final totalBytes = resp.contentLength;
              int receivedBytes = 0;
              final sink = outFile.openWrite();

              await for (final chunk in resp) {
                sink.add(chunk);
                receivedBytes += chunk.length;
                if (totalBytes > 0 && ctx.mounted) {
                  setDialogState(() {
                    dlProgress = (receivedBytes / totalBytes).clamp(0.0, 1.0);
                    final mbDone = (receivedBytes / (1024 * 1024)).toStringAsFixed(1);
                    final mbTotal = (totalBytes / (1024 * 1024)).toStringAsFixed(1);
                    statusText = 'Mengunduh: $mbDone MB / $mbTotal MB';
                  });
                }
              }
              await sink.close();
              downloadedApkPath = savePath;

              if (ctx.mounted) {
                setDialogState(() {
                  isDownloading = false;
                  dlProgress = 1.0;
                  statusText = 'Unduhan selesai. Membuka installer...';
                });
              }

              final installRes = await _engine.invokeMethod<String>('installApk', {'apkPath': savePath});
              if (installRes != null && installRes.startsWith('ERROR') && ctx.mounted) { setDialogState(() { statusText = 'Gagal membuka installer: $installRes'; }); }
              if (installRes == 'NEED_PERMISSION' && ctx.mounted) {
                setDialogState(() {
                  statusText = 'Aktifkan izin "Instal aplikasi tidak dikenal", lalu ketuk Pasang Pembaruan.';
                });
              }
            } catch (e) {
              if (ctx.mounted) {
                setDialogState(() {
                  isDownloading = false;
                  statusText = 'Gagal mengunduh: $e';
                });
              }
            }
          }

          if (!startedDownload) {
            startedDownload = true;
            Future.microtask(runDownloadAndInstall);
          }

          return PopScope(
            canPop: false,
            child: AlertDialog(
              title: Row(
                children: [
                  const Icon(Icons.system_update_rounded, color: Color(0xFFF59E0B)),
                  const SizedBox(width: 8),
                  Expanded(child: Text('Update Wajib v$newVersion')),
                ],
              ),
              content: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Versi terbaru aplikasi tersedia di GitHub. Aplikasi sedang memperbarui komponen secara otomatis.',
                    style: TextStyle(fontSize: 13),
                  ),
                  if (notes.trim().isNotEmpty) ...[
                    const SizedBox(height: 10),
                    Container(
                      constraints: const BoxConstraints(maxHeight: 110),
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: Colors.black12,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: SingleChildScrollView(
                        child: Text(notes, style: const TextStyle(fontSize: 11)),
                      ),
                    ),
                  ],
                  const SizedBox(height: 16),
                  LinearProgressIndicator(value: dlProgress > 0 ? dlProgress : null),
                  const SizedBox(height: 8),
                  Text(statusText, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                ],
              ),
              actions: [
                if (!isDownloading && downloadedApkPath != null)
                  FilledButton.icon(
                    onPressed: () async {
                      await _engine.invokeMethod<String>('installApk', {'apkPath': downloadedApkPath});
                    },
                    icon: const Icon(Icons.install_mobile_rounded),
                    label: const Text('Pasang Pembaruan'),
                  )
                else if (!isDownloading)
                  FilledButton.icon(
                    onPressed: runDownloadAndInstall,
                    icon: const Icon(Icons.refresh_rounded),
                    label: const Text('Coba Unduh Lagi'),
                  ),
              ],
            ),
          );
        },
      ),
    );
  }

  String _buildCopyrightText() {
    const startYear = 2026;
    final nowYear = DateTime.now().year;
    final yearStr = nowYear > startYear ? '$startYear–$nowYear' : '$nowYear';
    return '© $yearStr Moh. Aan Khunaifi. All rights reserved.';
  }

  Future<void> _fetchVideoInfo([String? customQuery]) async {
    final query = (customQuery ?? _urlCtrl.text).trim();
    if (query.isEmpty || _isFetching) return;

    FocusScope.of(context).unfocus();
    setState(() => _isFetching = true);

    try {
      final rawJson = await _engine.invokeMethod<String>('fetchInfo', {
        'query': query,
        'cookiePath': _isLoggedIn ? _cookiePath : '',
      });
      if (!mounted || rawJson == null) return;

      final meta = jsonDecode(rawJson) as Map<String, dynamic>;
      if (meta['kind'] == 'playlist') {
        await _showPlaylistSheet(meta);
      } else {
        await _showSingleVideoSheet(meta);
      }
    } catch (e) {
      if (!mounted) return;
      final errMsg = e is PlatformException ? (e.message ?? e.toString()) : e.toString();
      _showErrorDialog(errMsg);
    } finally {
      if (mounted) setState(() => _isFetching = false);
    }
  }

  void _showErrorDialog(String err) {
    final lower = err.toLowerCase();
    final needAuth = !_isLoggedIn &&
        (lower.contains('sign in') ||
            lower.contains('confirm you') ||
            lower.contains('not a bot') ||
            lower.contains('age'));

    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(needAuth ? 'Perlu Login Akun Google' : 'Gagal Memuat Video'),
        content: SingleChildScrollView(
          child: Text(
            needAuth
                ? 'Video ini memerlukan verifikasi akun Google / usia. Silakan login terlebih dahulu.\n\nDetail:\n$err'
                : err,
          ),
        ),
        actions: [
          if (needAuth)
            FilledButton.icon(
              onPressed: () {
                Navigator.pop(ctx);
                _openGoogleLoginSheet();
              },
              icon: const Icon(Icons.key_rounded),
              label: const Text('Login Google'),
            ),
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Tutup'),
          ),
        ],
      ),
    );
  }

  Future<void> _showSingleVideoSheet(Map<String, dynamic> meta) async {
    final List<dynamic> rawHeights = meta['available_resolutions'] ?? [];
    final Map<String, dynamic> resFps = Map<String, dynamic>.from(meta['res_fps'] ?? {});
    final List<int> nativeHeights = rawHeights.map((e) => (e as num).toInt()).where((h) => h >= 360).toList()
      ..sort((a, b) => b.compareTo(a));

    final List options = [];
    for (final h in nativeHeights) {
      final fps = (resFps[h.toString()] as num?)?.toInt() ?? 30;
      final fpsTag = fps >= 50 ? '$fps' : '';
      options.add({
        'label': '${h}p$fpsTag  MP4 — Resolusi Asli (Direct)',
        'mode': 'video',
        'height': h,
        'upscale': 'none',
        'badge': '${h}p$fpsTag Asli',
      });
    }

    final maxNative = nativeHeights.isNotEmpty ? nativeHeights.first : 0;
    for (final upH in [1080, 1440, 2160]) {
      if (upH > maxNative) {
        options.add({
          'label': '${upH}p  MP4 — Auto-Upscale (FFmpeg)',
          'mode': 'video',
          'height': upH,
          'upscale': 'force',
          'badge': '${upH}p Upscale',
        });
      }
    }

    options.add({
      'label': 'Audio Only  MP3 192kbps — Direct',
      'mode': 'audio',
      'height': 0,
      'upscale': 'none',
      'badge': 'MP3 192k',
    });

    int selectedIdx = 0;

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) {
          return Padding(
            padding: EdgeInsets.fromLTRB(20, 4, 20, MediaQuery.of(ctx).viewInsets.bottom + 20),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(8),
                      child: Image.network(
                        meta['thumbnail'] ?? '',
                        width: 112,
                        height: 63,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => Container(
                          width: 112,
                          height: 63,
                          color: Colors.black26,
                          child: const Icon(Icons.movie_outlined),
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            meta['title'] ?? 'Video',
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            '${meta['author'] ?? 'YouTube'} \u2022 ${_formatDuration(meta['duration'])}',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(fontSize: 12, color: Theme.of(ctx).hintColor),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const Text('Pilih Format & Resolusi:', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                const SizedBox(height: 8),
                DropdownButtonFormField<int>(
                  value: selectedIdx,
                  isExpanded: true,
                  decoration: InputDecoration(
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                  ),
                  items: List.generate(options.length, (i) {
                    return DropdownMenuItem<int>(
                      value: i,
                      child: Text(options[i]['label'], overflow: TextOverflow.ellipsis),
                    );
                  }),
                  onChanged: (val) {
                    if (val != null) setSheetState(() => selectedIdx = val);
                  },
                ),
                const SizedBox(height: 16),
                SizedBox(
                  width: double.infinity,
                  height: 46,
                  child: FilledButton.icon(
                    onPressed: () {
                      final chosen = options[selectedIdx];
                      final targetUrl = (meta['url'] ?? _urlCtrl.text).toString();
                      Navigator.pop(ctx);
                      _urlCtrl.clear();
                      _enqueueTask(
                        DownloadTaskItem(
                          id: DateTime.now().microsecondsSinceEpoch.toString(),
                          url: targetUrl,
                          title: meta['title'] ?? 'Scanpro Video',
                          thumbnail: meta['thumbnail'] ?? '',
                          badge: chosen['badge'],
                          mode: chosen['mode'],
                          height: chosen['height'],
                          upscale: chosen['upscale'],
                        ),
                      );
                    },
                    icon: const Icon(Icons.download_rounded),
                    label: const Text('Mulai Unduh', style: TextStyle(fontWeight: FontWeight.bold)),
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  Future<void> _showPlaylistSheet(Map<String, dynamic> meta) async {
    final List<dynamic> entries = meta['entries'] ?? [];
    final Set<int> selectedIndices = Set<int>.from(List.generate(entries.length, (i) => i));

    final presets = [
      {'label': 'Resolusi Asli Tertinggi (Auto)', 'mode': 'video', 'height': 0, 'upscale': 'none', 'badge': 'Best Asli'},
      {'label': '1080p MP4 (Auto-Upscale jika <1080p)', 'mode': 'video', 'height': 1080, 'upscale': 'auto', 'badge': '1080p Auto'},
      {'label': '720p MP4 (Hemat Kuota)', 'mode': 'video', 'height': 720, 'upscale': 'none', 'badge': '720p'},
      {'label': 'Audio Only MP3 192kbps', 'mode': 'audio', 'height': 0, 'upscale': 'none', 'badge': 'MP3 192k'},
    ];
    int presetIdx = 0;

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) {
          return DraggableScrollableSheet(
            expand: false,
            initialChildSize: 0.78,
            maxChildSize: 0.92,
            minChildSize: 0.5,
            builder: (ctx, scrollCtrl) {
              return Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      meta['title'] ?? 'YouTube Playlist',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                    ),
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        Text('${selectedIndices.length} dari ${entries.length} video dipilih',
                            style: TextStyle(fontSize: 12, color: Theme.of(ctx).hintColor)),
                        const Spacer(),
                        TextButton(
                          onPressed: () {
                            setSheetState(() {
                              if (selectedIndices.length == entries.length) {
                                selectedIndices.clear();
                              } else {
                                selectedIndices.addAll(List.generate(entries.length, (i) => i));
                              }
                            });
                          },
                          child: Text(selectedIndices.length == entries.length ? 'Batal Semua' : 'Pilih Semua'),
                        ),
                      ],
                    ),
                    DropdownButtonFormField<int>(
                      value: presetIdx,
                      isExpanded: true,
                      decoration: InputDecoration(
                        isDense: true,
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      items: List.generate(presets.length, (i) {
                        return DropdownMenuItem<int>(
                          value: i,
                          child: Text(presets[i]['label'] as String, overflow: TextOverflow.ellipsis),
                        );
                      }),
                      onChanged: (v) {
                        if (v != null) setSheetState(() => presetIdx = v);
                      },
                    ),
                    const SizedBox(height: 8),
                    Expanded(
                      child: ListView.builder(
                        controller: scrollCtrl,
                        itemCount: entries.length,
                        itemBuilder: (ctx, i) {
                          final item = entries[i] as Map<String, dynamic>;
                          final checked = selectedIndices.contains(i);
                          return CheckboxListTile(
                            value: checked,
                            dense: true,
                            contentPadding: EdgeInsets.zero,
                            controlAffinity: ListTileControlAffinity.leading,
                            title: Text(
                              item['title'] ?? 'Video',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                            ),
                            subtitle: Text(
                              '${item['author']} \u2022 ${_formatDuration(item['duration'])}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 11),
                            ),
                            onChanged: (val) {
                              setSheetState(() {
                                if (val == true) {
                                  selectedIndices.add(i);
                                } else {
                                  selectedIndices.remove(i);
                                }
                              });
                            },
                          );
                        },
                      ),
                    ),
                    const SizedBox(height: 8),
                    SizedBox(
                      width: double.infinity,
                      height: 46,
                      child: FilledButton.icon(
                        onPressed: selectedIndices.isEmpty
                            ? null
                            : () {
                                final p = presets[presetIdx];
                                final sorted = selectedIndices.toList()..sort();
                                Navigator.pop(ctx);
                                _urlCtrl.clear();
                                for (final idx in sorted) {
                                  final e = entries[idx] as Map<String, dynamic>;
                                  _enqueueTask(
                                    DownloadTaskItem(
                                      id: '${DateTime.now().microsecondsSinceEpoch}_$idx',
                                      url: e['url'],
                                      title: e['title'] ?? 'Playlist Video',
                                      thumbnail: e['thumbnail'] ?? '',
                                      badge: p['badge'] as String,
                                      mode: p['mode'] as String,
                                      height: p['height'] as int,
                                      upscale: p['upscale'] as String,
                                    ),
                                  );
                                }
                              },
                        icon: const Icon(Icons.playlist_add_check_rounded),
                        label: Text('Unduh ${selectedIndices.length} Video Terpilih'),
                      ),
                    ),
                  ],
                ),
              );
            },
          );
        },
      ),
    );
  }

  void _enqueueTask(DownloadTaskItem task) {
    setState(() {
      _tabIndex = 0;
      _tasks.insert(0, task);
    });
    _persistTasks();
    _scheduleQueue();
  }

  void _scheduleQueue() {
    int running = _tasks.where((t) => t.status == 'running').length;
    if (running >= _parallelLimit) return;

    for (final task in _tasks.reversed) {
      if (task.status == 'queued') {
        setState(() {
          task.status = 'running';
          task.stage = 'Memulai...';
          task.speed = 'Menghubungkan...';
        });
        _engine.invokeMethod('startDownload', {
          'taskId': task.id,
          'url': task.url,
          'title': task.title,
          'mode': task.mode,
          'height': task.height,
          'upscale': task.upscale,
          'embedMetadata': _embedMetadata,
          'embedSubtitles': _embedSubtitles,
          'skipExisting': _skipExisting,
          'cookiePath': _isLoggedIn ? _cookiePath : '',
          'outputDir': _outputDir,
        });
        running++;
        if (running >= _parallelLimit) break;
      }
    }
    _persistTasks();
  }

  void _onEngineProgress(dynamic raw) {
    if (raw is! Map || !mounted) return;
    final taskId = raw['taskId']?.toString() ?? '';
    final idx = _tasks.indexWhere((t) => t.id == taskId);
    if (idx == -1) return;

    final status = raw['status']?.toString() ?? 'running';
    final progress = (raw['progress'] as num?)?.toDouble() ?? 0.0;
    final stage = raw['stage']?.toString() ?? '';
    final speed = raw['speed']?.toString() ?? '';
    final filePath = raw['filePath']?.toString() ?? '';
    final error = raw['error']?.toString() ?? '';

    setState(() {
      final item = _tasks[idx];
      if (item.status == 'cancelled' && status == 'running') return;
      item.status = status;
      item.progress = progress;
      if (stage.isNotEmpty) item.stage = stage;
      if (speed.isNotEmpty) item.speed = speed;
      if (filePath.isNotEmpty) item.filePath = filePath;
      if (error.isNotEmpty) item.error = error;
    });

    if (status == 'done' || status == 'failed' || status == 'cancelled') {
      _persistTasks();
      _scheduleQueue();
    }
  }

  Future<void> _cancelTask(DownloadTaskItem item) async {
    await _engine.invokeMethod('cancelDownload', {'taskId': item.id});
    setState(() {
      item.status = 'cancelled';
      item.stage = 'Dibatalkan';
      item.speed = 'Dihentikan';
    });
    _persistTasks();
    _scheduleQueue();
  }

  void _clearCompleted() {
    setState(() {
      _tasks.removeWhere((t) => t.status == 'done' || t.status == 'failed' || t.status == 'cancelled');
    });
    _persistTasks();
  }

  Future<void> _openGoogleLoginSheet() async {
    final loginCtrl = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setUserAgent(
        'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36',
      )
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageFinished: (_) async {
            await _syncCookiesFromWebView();
          },
        ),
      )
      ..loadRequest(Uri.parse('https://accounts.google.com/ServiceLogin?service=youtube&continue=https://m.youtube.com'));

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (ctx) => SizedBox(
        height: MediaQuery.of(ctx).size.height * 0.88,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
              child: Row(
                children: [
                  const Icon(Icons.key_rounded, size: 20),
                  const SizedBox(width: 8),
                  const Expanded(
                    child: Text('Login Akun Google (YouTube)', style: TextStyle(fontWeight: FontWeight.bold)),
                  ),
                  if (_isLoggedIn)
                    TextButton(
                      onPressed: () async {
                        await _engine.invokeMethod('clearCookies', {'cookiePath': _cookiePath});
                        if (mounted) setState(() => _isLoggedIn = false);
                        if (ctx.mounted) Navigator.pop(ctx);
                      },
                      child: const Text('Logout', style: TextStyle(color: Colors.redAccent)),
                    ),
                  FilledButton(
                    onPressed: () async {
                      await _syncCookiesFromWebView();
                      if (ctx.mounted) Navigator.pop(ctx);
                    },
                    child: const Text('Selesai'),
                  ),
                ],
              ),
            ),
            const Divider(height: 1),
            Expanded(child: WebViewWidget(controller: loginCtrl)),
          ],
        ),
      ),
    );
    await _syncCookiesFromWebView();
  }

  void _openSettingsSheet() {
    showModalBottomSheet(
      context: context,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) {
          return Padding(
            padding: const EdgeInsets.fromLTRB(20, 4, 20, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Pengaturan Aplikasi', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                const SizedBox(height: 12),
                Text('Folder Simpan: $_outputDir', style: TextStyle(fontSize: 12, color: Theme.of(ctx).hintColor)),
                const SizedBox(height: 12),
                Row(
                  children: [
                    const Expanded(child: Text('Unduhan Paralel Maksimal')),
                    DropdownButton<int>(
                      value: _parallelLimit,
                      items: [1, 2, 3, 4]
                          .map((n) => DropdownMenuItem(value: n, child: Text('$n Tugas')))
                          .toList(),
                      onChanged: (v) {
                        if (v != null) {
                          setSheetState(() => _parallelLimit = v);
                          setState(() => _parallelLimit = v);
                          _scheduleQueue();
                        }
                      },
                    ),
                  ],
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Sematkan Metadata & Thumbnail'),
                  value: _embedMetadata,
                  onChanged: (v) {
                    setSheetState(() => _embedMetadata = v);
                    setState(() => _embedMetadata = v);
                  },
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Sematkan Subtitle Otomatis (ID/EN)'),
                  value: _embedSubtitles,
                  onChanged: (v) {
                    setSheetState(() => _embedSubtitles = v);
                    setState(() => _embedSubtitles = v);
                  },
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Lewati File yang Sudah Ada'),
                  value: _skipExisting,
                  onChanged: (v) {
                    setSheetState(() => _skipExisting = v);
                    setState(() => _skipExisting = v);
                  },
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: () async {
                      Navigator.pop(ctx);
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Memeriksa pembaruan yt-dlp...')),
                      );
                      try {
                        final res = await _engine.invokeMethod<String>('updateYtDlp');
                        if (mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text('Status yt-dlp: $res')),
                          );
                        }
                      } catch (e) {
                        if (mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text('Gagal update: $e')),
                          );
                        }
                      }
                    },
                    icon: const Icon(Icons.system_update_alt_rounded),
                    label: const Text('Perbarui Engine yt-dlp Sekarang'),
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  String _formatDuration(dynamic secRaw) {
    final sec = (secRaw as num?)?.toInt() ?? 0;
    if (sec <= 0) return 'Live / 00:00';
    final h = sec ~/ 3600;
    final m = (sec % 3600) ~/ 60;
    final s = sec % 60;
    if (h > 0) {
      return '${h.toString().padLeft(2, '0')}:${m.toString().padLeft(2, '0')}:${s.toString().padLeft(2, '0')}';
    }
    return '${m.toString().padLeft(2, '0')}:${s.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    final isDark = widget.isDark;
    final surfaceColor = isDark ? const Color(0xFF16161C) : Colors.white;
    final borderColor = isDark ? const Color(0xFF27272A) : const Color(0xFFE4E4E7);

    return Scaffold(
      appBar: AppBar(
        backgroundColor: surfaceColor,
        surfaceTintColor: Colors.transparent,
        titleSpacing: 14,
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(6),
              child: Image.asset('assets/app_icon.png', width: 26, height: 26),
            ),
            const SizedBox(width: 10),
            const Flexible(
              child: Text(
                'YouTube Downloader',
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontWeight: FontWeight.w800, fontSize: 18),
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Ganti Tema',
            icon: Icon(isDark ? Icons.wb_sunny_rounded : Icons.nightlight_round,
                color: isDark ? const Color(0xFFFBBF24) : null),
            onPressed: widget.onToggleTheme,
          ),
          IconButton(
            tooltip: 'Tentang Aplikasi',
            icon: const Icon(Icons.info_outline_rounded),
            onPressed: _showAboutAppDialog,
          ),
          IconButton(
            tooltip: _isLoggedIn ? 'Akun Google Terhubung' : 'Login Akun Google',
            icon: Icon(Icons.key_rounded, color: _isLoggedIn ? const Color(0xFF22C55E) : null),
            onPressed: _openGoogleLoginSheet,
          ),
          IconButton(
            tooltip: 'Pengaturan',
            icon: const Icon(Icons.settings_rounded),
            onPressed: _openSettingsSheet,
          ),
        ],
        bottom: _isFetching
            ? const PreferredSize(
                preferredSize: Size.fromHeight(3),
                child: LinearProgressIndicator(minHeight: 3),
              )
            : null,
      ),
      body: Column(
        children: [
          Expanded(
            child: IndexedStack(
              index: _tabIndex,
              children: [
                _buildDownloaderTab(surfaceColor, borderColor),
                _buildAdFreeBrowserTab(surfaceColor, borderColor),
              ],
            ),
          ),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 12),
            decoration: BoxDecoration(
              color: surfaceColor,
              border: Border(top: BorderSide(color: borderColor, width: 1)),
            ),
            child: Text(
              _buildCopyrightText(),
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 11,
                color: isDark ? const Color(0xFFA1A1AA) : const Color(0xFF71717A),
              ),
            ),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        height: 62,
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: [
          NavigationDestination(
            icon: Badge(
              isLabelVisible: _tasks.any((t) => t.status == 'running' || t.status == 'queued'),
              label: Text('${_tasks.where((t) => t.status == 'running' || t.status == 'queued').length}'),
              child: const Icon(Icons.download_for_offline_outlined),
            ),
            selectedIcon: const Icon(Icons.download_for_offline_rounded),
            label: 'Unduhan',
          ),
          const NavigationDestination(
            icon: Icon(Icons.shield_outlined),
            selectedIcon: Icon(Icons.shield_rounded),
            label: 'Browser YT (No Ads)',
          ),
        ],
      ),
    );
  }

  Widget _buildDownloaderTab(Color surfaceColor, Color borderColor) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 12, 14, 8),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            decoration: BoxDecoration(
              color: surfaceColor,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: borderColor),
            ),
            child: Row(
              children: [
                const Icon(Icons.search_rounded, size: 20),
                const SizedBox(width: 8),
                Expanded(
                  child: TextField(
                    controller: _urlCtrl,
                    textInputAction: TextInputAction.search,
                    onSubmitted: (_) => _fetchVideoInfo(),
                    decoration: const InputDecoration(
                      hintText: 'Tempel link YouTube / cari judul...',
                      border: InputBorder.none,
                      isDense: true,
                    ),
                  ),
                ),
                IconButton(
                  tooltip: 'Tempel dari Clipboard',
                  icon: const Icon(Icons.content_paste_rounded, size: 20),
                  onPressed: () async {
                    final data = await Clipboard.getData('text/plain');
                    if (data?.text != null && data!.text!.trim().isNotEmpty) {
                      _urlCtrl.text = data.text!.trim();
                      _fetchVideoInfo();
                    }
                  },
                ),
                IconButton.filled(
                  tooltip: 'Analisis URL',
                  icon: const Icon(Icons.arrow_forward_rounded, size: 20),
                  onPressed: _isFetching ? null : () => _fetchVideoInfo(),
                ),
              ],
            ),
          ),
        ),
        if (_tasks.isEmpty)
          Expanded(
            child: Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(18),
                      child: Image.asset('assets/app_icon.png', width: 84, height: 84),
                    ),
                    const SizedBox(height: 12),
                    const Text(
                      'Unduh Video & Auto-Upscale di Android',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Tempel link di atas, bagikan langsung dari tombol Share aplikasi YouTube, atau buka tab Browser YT (No Ads).',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 13, color: Theme.of(context).hintColor),
                    ),
                  ],
                ),
              ),
            ),
          )
        else ...[
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            child: Row(
              children: [
                const Text('Daftar Unduhan', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                const Spacer(),
                TextButton(
                  onPressed: _clearCompleted,
                  child: const Text('Bersihkan Selesai'),
                ),
              ],
            ),
          ),
          Expanded(
            child: ListView.separated(
              padding: const EdgeInsets.fromLTRB(14, 4, 14, 14),
              itemCount: _tasks.length,
              separatorBuilder: (_, __) => const SizedBox(height: 8),
              itemBuilder: (ctx, i) => _buildQueueCard(_tasks[i], surfaceColor, borderColor),
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildQueueCard(DownloadTaskItem item, Color surfaceColor, Color borderColor) {
    final isDark = widget.isDark;
    Color fillColor = const Color(0xFFF59E0B);
    Color filledText = const Color(0xFF111115);
    if (item.status == 'done') {
      fillColor = const Color(0xFF22C55E);
      filledText = const Color(0xFF052E16);
    } else if (item.status == 'failed' || item.status == 'cancelled') {
      fillColor = const Color(0xFFEF4444);
      filledText = Colors.white;
    }

    final trackColor = isDark ? const Color(0xFF27272A) : const Color(0xFFE4E4E7);
    final unfilledText = isDark ? const Color(0xFFF4F4F6) : const Color(0xFF18181B);
    final pctLabel = item.status == 'done'
        ? '100%'
        : (item.status == 'queued' ? '0%' : '${item.progress.toStringAsFixed(1)}%');

    return Tooltip(
      message: item.title,
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: surfaceColor,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: borderColor),
        ),
        child: Row(
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: Image.network(
                item.thumbnail,
                width: 80,
                height: 46,
                fit: BoxFit.cover,
                errorBuilder: (_, __, ___) => Container(
                  width: 80,
                  height: 46,
                  color: Colors.black26,
                  child: const Icon(Icons.video_file_outlined, size: 22),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          item.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: trackColor,
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          item.badge,
                          style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  LayoutBuilder(
                    builder: (ctx, box) {
                      final ratio = (item.progress.clamp(0.0, 100.0)) / 100.0;
                      final fillW = box.maxWidth * ratio;
                      return ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: SizedBox(
                          height: 17,
                          width: box.maxWidth,
                          child: Stack(
                            alignment: Alignment.center,
                            children: [
                              Container(color: trackColor),
                              Positioned(
                                left: 0,
                                top: 0,
                                bottom: 0,
                                width: fillW,
                                child: Container(color: fillColor),
                              ),
                              Text(
                                pctLabel,
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.bold,
                                  color: unfilledText,
                                ),
                              ),
                              ClipRect(
                                clipper: _WidthClipper(fillW),
                                child: Center(
                                  child: Text(
                                    pctLabel,
                                    style: TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.bold,
                                      color: filledText,
                                    ),
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            SizedBox(
              width: 82,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(
                    item.stage,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: item.status == 'done'
                          ? const Color(0xFF22C55E)
                          : (item.status == 'failed' ? const Color(0xFFEF4444) : null),
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    item.speed,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(fontSize: 10, color: Theme.of(context).hintColor),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 4),
            if (item.status == 'done') ...[
              IconButton(
                visualDensity: VisualDensity.compact,
                tooltip: 'Buka Folder',
                icon: const Icon(Icons.folder_open_rounded, size: 20),
                onPressed: () => _engine.invokeMethod('openFolder', {'folderPath': _outputDir}),
              ),
              IconButton(
                visualDensity: VisualDensity.compact,
                tooltip: 'Putar Media',
                icon: const Icon(Icons.play_circle_fill_rounded, color: Color(0xFF22C55E), size: 22),
                onPressed: () => _engine.invokeMethod('openFile', {'filePath': item.filePath}),
              ),
            ] else if (item.status == 'running' || item.status == 'queued')
              IconButton(
                visualDensity: VisualDensity.compact,
                tooltip: 'Batalkan',
                icon: const Icon(Icons.cancel_rounded, color: Color(0xFFEF4444), size: 20),
                onPressed: () => _cancelTask(item),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildAdFreeBrowserTab(Color surfaceColor, Color borderColor) {
    final canDownloadCurrent = _browserCurrentUrl.contains('watch?v=') ||
        _browserCurrentUrl.contains('/shorts/') ||
        _browserCurrentUrl.contains('playlist?list=') ||
        _browserCurrentUrl.contains('youtu.be/');

    return Stack(
      children: [
        Column(
          children: [
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: surfaceColor,
                border: Border(bottom: BorderSide(color: borderColor)),
              ),
              child: Row(
                children: [
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    icon: const Icon(Icons.arrow_back_ios_new_rounded, size: 18),
                    onPressed: () async {
                      if (await _browserCtrl.canGoBack()) {
                        await _browserCtrl.goBack();
                      }
                    },
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    icon: const Icon(Icons.home_rounded, size: 20),
                    onPressed: () => _browserCtrl.loadRequest(Uri.parse('https://m.youtube.com')),
                  ),
                  Expanded(
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      decoration: BoxDecoration(
                        color: widget.isDark ? const Color(0xFF22222A) : const Color(0xFFF1F5F9),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.verified_user_rounded, size: 14, color: Color(0xFF22C55E)),
                          const SizedBox(width: 6),
                          Expanded(
                            child: Text(
                              _browserCurrentUrl,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 11),
                            ),
                          ),
                          if (_adsBlockedCount > 0)
                            Text(
                              'AdBlock: $_adsBlockedCount',
                              style: const TextStyle(
                                  fontSize: 10, fontWeight: FontWeight.bold, color: Color(0xFF22C55E)),
                            ),
                        ],
                      ),
                    ),
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    icon: const Icon(Icons.refresh_rounded, size: 20),
                    onPressed: () => _browserCtrl.reload(),
                  ),
                ],
              ),
            ),
            if (_browserLoadPct > 0 && _browserLoadPct < 100)
              LinearProgressIndicator(value: _browserLoadPct / 100.0, minHeight: 2),
            Expanded(
              child: WebViewWidget(controller: _browserCtrl),
            ),
          ],
        ),
        Positioned(
          right: 16,
          bottom: 16,
          child: FloatingActionButton.extended(
            onPressed: _isFetching
                ? null
                : () {
                    final target = canDownloadCurrent ? _browserCurrentUrl : '';
                    if (target.isEmpty) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Buka salah satu video atau playlist YouTube terlebih dahulu.')),
                      );
                      return;
                    }
                    _fetchVideoInfo(target);
                  },
            icon: const Icon(Icons.download_rounded),
            label: Text(canDownloadCurrent ? 'Unduh Video Ini' : 'Pilih Video YT'),
          ),
        ),
      ],
    );
  }
}

class _WidthClipper extends CustomClipper<Rect> {
  final double width;
  _WidthClipper(this.width);

  @override
  Rect getClip(Size size) => Rect.fromLTWH(0, 0, width, size.height);

  @override
  bool shouldReclip(_WidthClipper oldClipper) => oldClipper.width != width;
}