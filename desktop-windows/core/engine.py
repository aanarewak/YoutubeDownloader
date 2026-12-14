import ctypes
import json
import os
import re
import subprocess
import urllib.request
import uuid
from pathlib import Path
from PySide6.QtCore import QObject, QRunnable, QThread, Signal
from PySide6.QtGui import QPixmap
from core.paths import get_ffmpeg_path, get_ytdlp_path

NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def set_process_tree_paused(pid: int, pause: bool):
    if os.name != "nt" or not pid:
        return
    try:
        kernel32 = ctypes.windll.kernel32
        ntdll = ctypes.windll.ntdll
        pids = [pid]

        class PROCESSENTRY32(ctypes.Structure):
            _fields_ = [
                ("dwSize", ctypes.c_uint32), ("cntUsage", ctypes.c_uint32),
                ("th32ProcessID", ctypes.c_uint32), ("th32DefaultHeapID", ctypes.c_void_p),
                ("th32ModuleID", ctypes.c_uint32), ("cntThreads", ctypes.c_uint32),
                ("th32ParentProcessID", ctypes.c_uint32), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", ctypes.c_uint32), ("szExeFile", ctypes.c_char * 260),
            ]

        snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
        if snap != -1:
            pe = PROCESSENTRY32()
            pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
            if kernel32.Process32First(snap, ctypes.byref(pe)):
                while True:
                    if pe.th32ParentProcessID in pids and pe.th32ProcessID not in pids:
                        pids.append(pe.th32ProcessID)
                    if not kernel32.Process32Next(snap, ctypes.byref(pe)):
                        break
            kernel32.CloseHandle(snap)

        for target_pid in pids:
            h_proc = kernel32.OpenProcess(0x0800, False, target_pid)
            if h_proc:
                if pause:
                    ntdll.NtSuspendProcess(h_proc)
                else:
                    ntdll.NtResumeProcess(h_proc)
                kernel32.CloseHandle(h_proc)
    except Exception:
        pass


def format_duration(seconds) -> str:
    if not seconds:
        return "00:00"
    sec = int(float(seconds))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/*?:"<>|]', "_", name).strip()
    return cleaned[:140] if cleaned else "Scanpro_Video"


def build_thumbnail_candidates(vid_id: str, raw_thumb: str = "") -> list[str]:
    urls = []
    if vid_id:
        urls.extend([
            f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg",
            f"https://i.ytimg.com/vi/{vid_id}/mqdefault.jpg",
            f"https://i.ytimg.com/vi/{vid_id}/maxresdefault.jpg",
        ])
    if raw_thumb and raw_thumb not in urls:
        urls.append(raw_thumb)
    return urls


def detect_hardware_encoder(custom_ffmpeg: str = "") -> str:
    ffmpeg = get_ffmpeg_path(custom_ffmpeg)
    for enc in ["h264_nvenc", "h264_qsv", "h264_amf"]:
        cmd = [
            ffmpeg, "-v", "error", "-f", "lavfi",
            "-i", "color=black:s=128x128:d=0.1",
            "-c:v", enc, "-f", "null", "-"
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW)
            if res.returncode == 0:
                return enc
        except Exception:
            pass
    return "libx264"


class _ThumbSignals(QObject):
    loaded = Signal(int, QPixmap)


class ThumbnailTask(QRunnable):
    def __init__(self, index: int, urls: list[str]):
        super().__init__()
        self.index = index
        self.urls = urls
        self.signals = _ThumbSignals()

    def run(self):
        for url in self.urls:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = resp.read()
                pix = QPixmap()
                if pix.loadFromData(data) and not pix.isNull():
                    self.signals.loaded.emit(self.index, pix)
                    return
            except Exception:
                continue


class ThumbnailWorker(QThread):
    loaded = Signal(QPixmap)

    def __init__(self, urls):
        super().__init__()
        self.urls = [urls] if isinstance(urls, str) else [u for u in (urls or []) if u]

    def run(self):
        for url in self.urls:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = resp.read()
                pix = QPixmap()
                if pix.loadFromData(data) and not pix.isNull():
                    self.loaded.emit(pix)
                    return
            except Exception:
                continue


class UpdateYtDlpWorker(QThread):
    finished_msg = Signal(str)

    def _ensure_deno_runtime(self):
        import shutil, tempfile, zipfile
        from core.paths import get_app_data_dir, get_deno_path
        if get_deno_path():
            return
        local_bin = get_app_data_dir() / "bin"
        local_bin.mkdir(parents=True, exist_ok=True)
        target_deno = local_bin / "deno.exe"
        tmp_zip = Path(tempfile.gettempdir()) / "scanpro_deno_x64.zip"
        try:
            url = "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip"
            req = urllib.request.Request(url, headers={"User-Agent": "ScanproYT-Updater"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_zip, "wb") as out_f:
                shutil.copyfileobj(resp, out_f)
            with zipfile.ZipFile(tmp_zip, "r") as zf:
                for member in zf.namelist():
                    if member.lower().endswith("deno.exe"):
                        tmp_exe = local_bin / "deno.exe.tmp"
                        with zf.open(member) as src, open(tmp_exe, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                        tmp_exe.replace(target_deno)
                        break
        except Exception:
            pass
        finally:
            tmp_zip.unlink(missing_ok=True)

    def run(self):
        try:
            self._ensure_deno_runtime()
            proc = subprocess.run(
                [get_ytdlp_path(), "-U"], capture_output=True, text=True,
                encoding="utf-8", errors="replace", creationflags=NO_WINDOW
            )
            out = (proc.stdout or proc.stderr or "").strip()
            self.finished_msg.emit(out.splitlines()[-1] if out else "yt-dlp sudah versi terbaru.")
        except Exception as exc:
            self.finished_msg.emit(f"Gagal update: {exc}")


class InfoWorker(QThread):
    result_ready = Signal(dict)
    error_occurred = Signal(str)

    def __init__(self, query: str, strategy_chain: list[list[str]]):
        super().__init__()
        self.query = query.strip()
        self.strategy_chain = strategy_chain

    def _run_json_probe(self, ytdlp: str, args: list[str], target: str) -> tuple[bool, dict | None, str]:
        cmd = [ytdlp, "--flat-playlist", "--dump-single-json", *args, target]
        proc = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", creationflags=NO_WINDOW
        )
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                return True, json.loads(proc.stdout), ""
            except Exception as e:
                return False, None, str(e)
        err_lines = [l for l in proc.stderr.splitlines() if "ERROR:" in l]
        return False, None, ("\n".join(err_lines) or proc.stderr.strip() or "Gagal memuat info.")

    def run(self):
        try:
            ytdlp = get_ytdlp_path()
            target = self.query
            if not target.startswith(("http://", "https://")):
                if re.fullmatch(r"[A-Za-z0-9_-]{11}", target):
                    target = f"https://www.youtube.com/watch?v={target}"
                else:
                    target = f"ytsearch1:{target}"

            data = None
            best_max_h = -1
            last_err = "Gagal terhubung ke YouTube."
            used_args = self.strategy_chain[0]

            # Cari strategi yang berhasil dan memberikan resolusi asli tertinggi (min >= 720p)
            for strat_args in self.strategy_chain:
                ok, parsed, err = self._run_json_probe(ytdlp, strat_args, target)
                if ok and parsed:
                    if parsed.get("_type") == "playlist":
                        data = parsed
                        used_args = strat_args
                        break
                    h_list = [
                        int(f["height"]) for f in parsed.get("formats", [])
                        if f.get("height") and f.get("vcodec") != "none"
                    ]
                    cur_max = max(h_list) if h_list else 0
                    if cur_max > best_max_h:
                        best_max_h = cur_max
                        data = parsed
                        used_args = strat_args
                    if best_max_h >= 1080:
                        break
                else:
                    last_err = err

            if not data:
                self.error_occurred.emit(last_err)
                return

            if data.get("_type") == "playlist" and str(target).startswith("ytsearch1:"):
                entries = data.get("entries") or []
                if not entries:
                    self.error_occurred.emit("Video tidak ditemukan.")
                    return
                first_url = entries[0].get("url") or f"https://www.youtube.com/watch?v={entries[0].get('id')}"
                proc2 = subprocess.run(
                    [ytdlp, "--no-playlist", "--dump-single-json", *used_args, first_url],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW
                )
                if proc2.returncode != 0:
                    self.error_occurred.emit(proc2.stderr.strip() or "Gagal memuat detail video.")
                    return
                data = json.loads(proc2.stdout)

            if data.get("_type") == "playlist" and data.get("entries"):
                items = []
                for entry in data.get("entries", []):
                    if not entry:
                        continue
                    vid_id = entry.get("id", "")
                    vid_url = entry.get("url") or (f"https://www.youtube.com/watch?v={vid_id}" if vid_id else "")
                    if not vid_url:
                        continue
                    thumbs = entry.get("thumbnails") or []
                    raw_t = thumbs[-1].get("url") if thumbs else ""
                    items.append({
                        "id": vid_id,
                        "url": vid_url,
                        "title": entry.get("title") or "Untitled Video",
                        "author": entry.get("uploader") or entry.get("channel") or "YouTube",
                        "duration": entry.get("duration") or 0,
                        "thumbnails": build_thumbnail_candidates(vid_id, raw_t),
                    })
                if not items:
                    self.error_occurred.emit("Playlist kosong atau bersifat pribadi.")
                    return
                self.result_ready.emit({
                    "kind": "playlist",
                    "title": data.get("title") or "YouTube Playlist",
                    "entries": items,
                })
                return

            res_fps = {}
            for f in data.get("formats", []):
                h = f.get("height")
                if h and f.get("vcodec") != "none":
                    h_int = int(h)
                    fps_val = int(round(float(f.get("fps") or 30)))
                    if fps_val > res_fps.get(h_int, 0):
                        res_fps[h_int] = fps_val

            heights = sorted(res_fps.keys())
            vid_id = data.get("id", "")
            thumb_list = []
            if vid_id:
                thumb_list.extend([
                    f"https://i.ytimg.com/vi/{vid_id}/maxresdefault.jpg",
                    f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg",
                ])
            if data.get("thumbnail"):
                thumb_list.append(data["thumbnail"])

            self.result_ready.emit({
                "kind": "video",
                "id": vid_id,
                "url": data.get("webpage_url") or target,
                "title": data.get("title") or "Unknown Video",
                "author": data.get("uploader") or data.get("channel") or "YouTube",
                "duration": float(data.get("duration") or 0),
                "thumbnails": thumb_list,
                "available_resolutions": heights,
                "res_fps": res_fps,
            })
        except Exception as exc:
            self.error_occurred.emit(str(exc))


class DownloadTaskWorker(QThread):
    progress_changed = Signal(float, str)
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, task: dict, config, detected_encoder: str):
        super().__init__()
        self.task = task
        self.config = config
        self.detected_encoder = detected_encoder
        self._cancelled = False
        self._paused = False
        self._proc = None

    def set_paused(self, pause: bool):
        if self._paused == pause:
            return
        self._paused = pause
        if self._proc and self._proc.poll() is None:
            set_process_tree_paused(self._proc.pid, pause)

    def cancel(self):
        self._cancelled = True
        if self._paused:
            self.set_paused(False)
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass

    def _resolve_encoder_chain(self) -> list[str]:
        mode = self.config.get("encoder_mode", "auto")
        if mode == "cpu":
            return ["libx264"]
        if mode in ("h264_nvenc", "h264_qsv", "h264_amf"):
            return [mode, "libx264"]
        if self.detected_encoder != "libx264":
            return [self.detected_encoder, "libx264"]
        return ["libx264"]

    def _build_base_ytdlp_args(self, ffmpeg: str, strat_args: list[str]) -> list[str]:
        args = [
            "--continue", "--retries", "3", "--fragment-retries", "5",
            "--progress", "--newline", "--no-playlist",
            "--progress-template",
            "download:PROG_DL::%(progress._percent_str)s::%(progress._speed_str)s",
            "--ffmpeg-location", ffmpeg,
            *strat_args
        ]
        if self.config.get("skip_existing", False):
            args.append("--no-overwrites")
        if self.config.get("embed_metadata", True):
            args.extend(["--embed-metadata", "--embed-thumbnail"])
        if self.config.get("embed_subtitles", False):
            args.extend(["--write-auto-subs", "--embed-subs", "--sub-langs", "id,en"])
        return args

    def _iter_unbuffered_lines(self, proc):
        fd = proc.stdout.fileno()
        buf = bytearray()
        while True:
            try:
                chunk = os.read(fd, 256)
            except OSError:
                break
            if not chunk:
                break
            for b in chunk:
                if b in (10, 13):
                    if buf:
                        yield buf.decode("utf-8", errors="replace")
                        buf.clear()
                else:
                    buf.append(b)
        if buf:
            yield buf.decode("utf-8", errors="replace")

    def _run_subprocess(self, cmd: list[str], stage: str, base_pct: float, span_pct: float, duration: float) -> tuple[bool, str]:
        self._proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            bufsize=0, creationflags=NO_WINDOW
        )
        if self._paused:
            set_process_tree_paused(self._proc.pid, True)

        pct_re = re.compile(r"\[download\]\s+(\d+(?:\.\d+)?)%")
        time_re = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")
        speed_re = re.compile(r"speed=\s*([0-9.]+x)")
        captured_path = ""
        self._last_error_line = ""

        for raw_line in self._iter_unbuffered_lines(self._proc):
            line = raw_line.strip()
            if not line:
                continue
            if self._cancelled:
                self._proc.terminate()
                return False, ""

            if "ERROR:" in line:
                self._last_error_line = line.split("ERROR:", 1)[1].strip()[:90]

            if line.startswith("FINAL_PATH::"):
                captured_path = line.split("FINAL_PATH::", 1)[1].strip()
                continue

            if line.startswith("PROG_DL::"):
                parts = line.split("::")
                pct_str = parts[1].replace("%", "").strip() if len(parts) > 1 else ""
                spd_str = parts[2].strip() if len(parts) > 2 else ""
                try:
                    val = float(pct_str)
                    total = min(base_pct + (val / 100.0) * span_pct, 99.5)
                    extra = f" ({spd_str})" if spd_str and spd_str != "NA" else ""
                    self.progress_changed.emit(total, f"{stage} {val:.1f}%{extra}")
                except ValueError:
                    pass
                continue

            if line.startswith("[Merger]") or line.startswith("[ExtractAudio]"):
                self.progress_changed.emit(min(base_pct + span_pct * 0.96, 99.5), "Menggabungkan...")
                continue

            m_dl = pct_re.search(line)
            if m_dl:
                val = float(m_dl.group(1))
                total = min(base_pct + (val / 100.0) * span_pct, 99.5)
                self.progress_changed.emit(total, f"{stage} {val:.1f}%")
                continue

            m_tm = time_re.search(line)
            if m_tm and duration > 0:
                hrs, mins, secs = float(m_tm.group(1)), float(m_tm.group(2)), float(m_tm.group(3))
                elapsed = hrs * 3600 + mins * 60 + secs
                ratio = min(elapsed / duration, 1.0)
                total = min(base_pct + ratio * span_pct, 99.5)
                m_spd = speed_re.search(line)
                spd_txt = f" ({m_spd.group(1)})" if m_spd else ""
                self.progress_changed.emit(total, f"{stage} {ratio * 100:.1f}%{spd_txt}")

        self._proc.wait()
        return (self._proc.returncode == 0 and not self._cancelled), captured_path

    def _encode_with_ffmpeg(self, ffmpeg: str, src_path: str, final_file: Path,
                            target_height: int, encoder: str, duration: float) -> bool:
        if encoder == "h264_nvenc":
            enc_args = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "20"]
            label = "Upscale NVENC"
        elif encoder == "h264_qsv":
            enc_args = ["-c:v", "h264_qsv", "-preset", "medium", "-global_quality", "20"]
            label = "Upscale QSV"
        elif encoder == "h264_amf":
            enc_args = ["-c:v", "h264_amf", "-quality", "balanced", "-qp_i", "20", "-qp_p", "20"]
            label = "Upscale AMF"
        else:
            enc_args = ["-c:v", "libx264", "-preset", "fast", "-crf", "21"]
            label = "Upscale CPU"

        up_cmd = [
            ffmpeg, "-y", "-i", src_path,
            "-vf", f"scale=-2:{target_height}:flags=lanczos",
            "-pix_fmt", "yuv420p",
            *enc_args,
            "-c:a", "copy",
            str(final_file)
        ]
        ok, _ = self._run_subprocess(up_cmd, label, 40, 60, duration)
        return ok and final_file.exists() and final_file.stat().st_size > 0

    def run(self):
        out_dir = Path(self.config.get("output_dir"))
        out_dir.mkdir(parents=True, exist_ok=True)
        ytdlp = get_ytdlp_path()
        ffmpeg = get_ffmpeg_path(self.config.get("ffmpeg_custom_path", ""))

        url = self.task["url"]
        title = sanitize_filename(self.task["title"])
        mode = self.task["mode"]
        target_height = self.task["height"]
        upscale_mode = self.task["upscale"]
        duration = float(self.task.get("duration") or 0)
        strategies = self.config.get_strategy_chain()

        try:
            if mode == "audio":
                out_tpl = str(out_dir / f"{title}.%(ext)s")
                for strat in strategies:
                    if self._cancelled:
                        return
                    cmd = [
                        ytdlp, *self._build_base_ytdlp_args(ffmpeg, strat),
                        "-x", "--audio-format", "mp3", "--audio-quality", "192K",
                        "--print", "after_move:FINAL_PATH::%(filepath)s",
                        "-o", out_tpl, url
                    ]
                    ok, final_path = self._run_subprocess(cmd, "Unduh MP3", 0, 100, duration)
                    if ok:
                        guess = final_path if (final_path and Path(final_path).exists()) else str(out_dir / f"{title}.mp3")
                        self.progress_changed.emit(100.0, "Selesai")
                        self.completed.emit(guess)
                        return
                if not self._cancelled:
                    self.failed.emit(getattr(self, "_last_error_line", "") or "Gagal mengunduh audio MP3.")
                return

            need_upscale = (upscale_mode == "force")
            if upscale_mode == "auto" and target_height > 0:
                self.progress_changed.emit(2.0, "Cek resolusi...")
                for strat in strategies:
                    probe = subprocess.run(
                        [ytdlp, "--no-playlist", "--dump-single-json", *strat, url],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW
                    )
                    if probe.returncode == 0 and probe.stdout.strip():
                        pdata = json.loads(probe.stdout)
                        duration = float(pdata.get("duration") or duration)
                        max_h = max([int(f["height"]) for f in pdata.get("formats", []) if f.get("height")] or [0])
                        if max_h >= 1080 or strat == strategies[-1]:
                            need_upscale = target_height > max_h
                            break

            if not need_upscale:
                res_label = f"{target_height}p" if target_height > 0 else "Best"
                out_tpl = str(out_dir / f"{title} [{res_label}].%(ext)s")
                fmt = (
                    f"bestvideo[height<={target_height}]+bestaudio/best[height<={target_height}]"
                    if target_height > 0 else "bestvideo+bestaudio/best"
                )
                for strat in strategies:
                    if self._cancelled:
                        return
                    cmd = [
                        ytdlp, *self._build_base_ytdlp_args(ffmpeg, strat),
                        "-f", fmt, "--merge-output-format", "mp4",
                        "--print", "after_move:FINAL_PATH::%(filepath)s",
                        "-o", out_tpl, url
                    ]
                    ok, final_path = self._run_subprocess(cmd, "Mengunduh", 0, 100, duration)
                    if ok:
                        guess = final_path if (final_path and Path(final_path).exists()) else str(out_dir / f"{title} [{res_label}].mp4")
                        self.progress_changed.emit(100.0, "Selesai")
                        self.completed.emit(guess)
                        return
                if not self._cancelled:
                    self.failed.emit(getattr(self, "_last_error_line", "") or "Gagal mengunduh video.")
                return

            job_tag = uuid.uuid4().hex[:6]
            temp_tpl = str(out_dir / f"_src_{job_tag}.%(ext)s")
            ok_dl = False
            src_path = ""
            for strat in strategies:
                if self._cancelled:
                    return
                dl_cmd = [
                    ytdlp, "--continue", "--progress", "--newline", "--no-playlist",
                    "--progress-template",
                    "download:PROG_DL::%(progress._percent_str)s::%(progress._speed_str)s",
                    "--ffmpeg-location", ffmpeg, *strat,
                    "-f", "bestvideo+bestaudio/best", "--merge-output-format", "mp4",
                    "--print", "after_move:FINAL_PATH::%(filepath)s",
                    "-o", temp_tpl, url
                ]
                ok_dl, src_path = self._run_subprocess(dl_cmd, "Unduh Sumber", 0, 40, duration)
                if ok_dl and src_path and Path(src_path).exists():
                    break

            if not ok_dl or not src_path or not Path(src_path).exists():
                if not self._cancelled:
                    self.failed.emit(getattr(self, "_last_error_line", "") or "Gagal mengunduh sumber video.")
                return

            final_file = out_dir / f"{title} [{target_height}p Upscale].mp4"
            if final_file.exists() and not self.config.get("skip_existing", False):
                final_file = out_dir / f"{title} [{target_height}p Upscale_{job_tag}].mp4"

            ok_up = False
            for enc in self._resolve_encoder_chain():
                if self._cancelled:
                    break
                ok_up = self._encode_with_ffmpeg(ffmpeg, src_path, final_file, target_height, enc, duration)
                if ok_up:
                    break

            try:
                Path(src_path).unlink(missing_ok=True)
            except Exception:
                pass

            if ok_up:
                self.progress_changed.emit(100.0, "Selesai")
                self.completed.emit(str(final_file))
            elif not self._cancelled:
                self.failed.emit("Proses FFmpeg Upscale gagal.")

        except Exception as exc:
            self.failed.emit(str(exc))