import io
import json
import os
import platform
import re
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import imageio_ffmpeg
from PIL import Image
from yt_dlp import YoutubeDL

CONFIG_PATH = Path.home() / ".ytb_downloader_config.json"

FORMAT_OPTIONS = [
    "Best Video (MP4)",
    "1080p (MP4)",
    "720p (MP4)",
    "Audio Only (MP3)",
]


def get_default_downloads_dir() -> str:
    downloads = Path.home() / "Downloads"
    if downloads.exists() and downloads.is_dir():
        return str(downloads)
    return str(Path.home())


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"output_dir": get_default_downloads_dir()}


def save_config(config: dict) -> None:
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
    except Exception:
        pass


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip()
    return cleaned.rstrip(".")


def format_duration(seconds: int | float | None) -> str:
    if not seconds:
        return "Unknown duration"
    total = int(seconds)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def pick_directory(initial_dir: str) -> str:
    """Open the OS native folder picker (Zenity/KDialog on Linux, native dialog on Windows/macOS)."""
    if platform.system() == "Linux":
        if shutil.which("zenity"):
            initial = initial_dir.rstrip("/") + "/"
            result = subprocess.run(
                [
                    "zenity",
                    "--file-selection",
                    "--directory",
                    "--title=Select Output Folder",
                    f"--filename={initial}",
                ],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return ""
        if shutil.which("kdialog"):
            result = subprocess.run(
                ["kdialog", "--getexistingdirectory", initial_dir, "--title", "Select Output Folder"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return ""

    return filedialog.askdirectory(initialdir=initial_dir, title="Select Output Folder") or ""


class YouTubeDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.title("YouTube Downloader")
        self.geometry("720x720")
        self.minsize(640, 680)

        self.config_data = load_config()
        self.is_downloading = False
        self.is_fetching = False
        self.thumbnail_image = None

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)

        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, padx=24, pady=(20, 8), sticky="ew")

        ctk.CTkLabel(
            header_frame,
            text="YouTube Downloader",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            header_frame,
            text="Download videos or MP3 audio with custom quality and output settings.",
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray65"),
        ).pack(anchor="w", pady=(2, 0))

        # URL input section
        url_frame = ctk.CTkFrame(self)
        url_frame.grid(row=1, column=0, padx=24, pady=8, sticky="ew")
        url_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            url_frame,
            text="Video URL",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=14, pady=(10, 4), sticky="w")

        self.url_entry = ctk.CTkEntry(
            url_frame,
            placeholder_text="https://www.youtube.com/watch?v=...",
            height=36,
        )
        self.url_entry.grid(row=1, column=0, padx=(14, 8), pady=(0, 12), sticky="ew")
        self.url_entry.bind("<Return>", lambda _e: self.fetch_video_info())

        self.fetch_btn = ctk.CTkButton(
            url_frame,
            text="Fetch Info",
            width=110,
            height=36,
            command=self.fetch_video_info,
        )
        self.fetch_btn.grid(row=1, column=1, padx=(0, 14), pady=(0, 12))

        # Video Preview Card
        self.preview_frame = ctk.CTkFrame(self)
        self.preview_frame.grid(row=2, column=0, padx=24, pady=8, sticky="ew")
        self.preview_frame.grid_columnconfigure(1, weight=1)

        self.thumb_label = ctk.CTkLabel(
            self.preview_frame,
            text="No preview",
            width=160,
            height=90,
            fg_color=("gray82", "gray22"),
            corner_radius=8,
            font=ctk.CTkFont(size=12),
            text_color=("gray45", "gray60"),
        )
        self.thumb_label.grid(row=0, column=0, rowspan=2, padx=14, pady=12, sticky="w")

        self.preview_title = ctk.CTkLabel(
            self.preview_frame,
            text="Paste a URL and click 'Fetch Info' to preview the video.",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
            justify="left",
            wraplength=420,
        )
        self.preview_title.grid(row=0, column=1, padx=(0, 14), pady=(14, 2), sticky="sw")

        self.preview_meta = ctk.CTkLabel(
            self.preview_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray65"),
            anchor="w",
        )
        self.preview_meta.grid(row=1, column=1, padx=(0, 14), pady=(0, 14), sticky="nw")

        # Format / Quality section
        format_frame = ctk.CTkFrame(self)
        format_frame.grid(row=3, column=0, padx=24, pady=8, sticky="ew")
        format_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            format_frame,
            text="Format & Quality",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, padx=14, pady=(10, 6), sticky="w")

        self.format_var = ctk.StringVar(value=FORMAT_OPTIONS[0])
        self.format_selector = ctk.CTkSegmentedButton(
            format_frame,
            values=FORMAT_OPTIONS,
            variable=self.format_var,
        )
        self.format_selector.grid(row=1, column=0, padx=14, pady=(0, 12), sticky="ew")

        # Output Folder & File Name section
        output_frame = ctk.CTkFrame(self)
        output_frame.grid(row=4, column=0, padx=24, pady=8, sticky="ew")
        output_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            output_frame,
            text="Output Destination",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=14, pady=(10, 4), sticky="w")

        self.folder_entry = ctk.CTkEntry(output_frame, height=34)
        self.folder_entry.insert(0, self.config_data.get("output_dir", get_default_downloads_dir()))
        self.folder_entry.grid(row=1, column=0, padx=(14, 8), pady=(0, 8), sticky="ew")

        self.browse_btn = ctk.CTkButton(
            output_frame,
            text="Browse...",
            width=110,
            height=34,
            fg_color=("gray70", "gray30"),
            hover_color=("gray60", "gray38"),
            text_color=("gray10", "gray95"),
            command=self.browse_folder,
        )
        self.browse_btn.grid(row=1, column=1, padx=(0, 14), pady=(0, 8))

        ctk.CTkLabel(
            output_frame,
            text="File Name (optional — extension added automatically)",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray65"),
        ).grid(row=2, column=0, columnspan=2, padx=14, pady=(2, 4), sticky="w")

        self.filename_entry = ctk.CTkEntry(
            output_frame,
            placeholder_text="Leave blank to use the video title",
            height=34,
        )
        self.filename_entry.grid(row=3, column=0, columnspan=2, padx=14, pady=(0, 12), sticky="ew")

        # Action & Progress section
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.grid(row=5, column=0, padx=24, pady=(8, 20), sticky="sew")
        action_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            action_frame,
            text="Ready",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray65"),
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self.progress_bar = ctk.CTkProgressBar(action_frame, height=12)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        self.download_btn = ctk.CTkButton(
            action_frame,
            text="Download",
            height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.start_download,
        )
        self.download_btn.grid(row=2, column=0, sticky="ew")

    def browse_folder(self) -> None:
        current = self.folder_entry.get().strip() or get_default_downloads_dir()
        selected = filedialog.askdirectory(initialdir=current, title="Select Output Folder")
        if selected:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, selected)
            self.config_data["output_dir"] = selected
            save_config(self.config_data)

    def fetch_video_info(self) -> None:
        if self.is_fetching or self.is_downloading:
            return

        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please paste a YouTube URL first.")
            return

        self.is_fetching = True
        self.fetch_btn.configure(state="disabled", text="Fetching...")
        self.status_label.configure(text="Fetching video info...")

        thread = threading.Thread(target=self._fetch_info_worker, args=(url,), daemon=True)
        thread.start()

    def _fetch_info_worker(self, url: str) -> None:
        try:
            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
                "noplaylist": True,
            }
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

            title = info.get("title", "Unknown title")
            uploader = info.get("uploader") or info.get("channel") or "Unknown channel"
            duration = format_duration(info.get("duration"))
            thumb_url = info.get("thumbnail")

            pil_img = None
            if thumb_url:
                try:
                    req = urllib.request.Request(thumb_url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        data = resp.read()
                    pil_img = Image.open(io.BytesIO(data)).convert("RGB")
                except Exception:
                    pil_img = None

            self.after(0, lambda: self._on_fetch_success(title, uploader, duration, pil_img))
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_fetch_error(err_msg))

    def _on_fetch_success(self, title: str, uploader: str, duration: str, pil_img) -> None:
        self.is_fetching = False
        self.fetch_btn.configure(state="normal", text="Fetch Info")
        self.status_label.configure(text="Video info loaded.")

        self.preview_title.configure(text=title)
        self.preview_meta.configure(text=f"{uploader}  •  {duration}")

        if pil_img is not None:
            self.thumbnail_image = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(160, 90))
            self.thumb_label.configure(image=self.thumbnail_image, text="")
        else:
            self.thumb_label.configure(image=None, text="No thumbnail")

        # Auto-fill filename with sanitized title
        sanitized = sanitize_filename(title)
        self.filename_entry.delete(0, "end")
        self.filename_entry.insert(0, sanitized)

    def _on_fetch_error(self, error_msg: str) -> None:
        self.is_fetching = False
        self.fetch_btn.configure(state="normal", text="Fetch Info")
        self.status_label.configure(text="Failed to fetch video info.")
        messagebox.showerror("Fetch Error", f"Could not fetch video info:\n{error_msg}")

    def start_download(self) -> None:
        if self.is_downloading:
            return

        url = self.url_entry.get().strip()
        if not url:
            messagebox.showerror("Error", "URL cannot be empty.")
            return

        output_dir = self.folder_entry.get().strip()
        if not output_dir:
            output_dir = get_default_downloads_dir()
            self.folder_entry.insert(0, output_dir)

        try:
            os.makedirs(output_dir, exist_ok=True)
        except Exception as e:
            messagebox.showerror("Folder Error", f"Cannot access or create output folder:\n{e}")
            return

        self.config_data["output_dir"] = output_dir
        save_config(self.config_data)

        custom_name = sanitize_filename(self.filename_entry.get())
        selected_format = self.format_var.get()

        self.is_downloading = True
        self.download_btn.configure(state="disabled", text="Downloading...")
        self.fetch_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.status_label.configure(text="Starting download...")

        thread = threading.Thread(
            target=self._download_worker,
            args=(url, output_dir, custom_name, selected_format),
            daemon=True,
        )
        thread.start()

    def _build_ydl_opts(self, output_dir: str, custom_name: str, selected_format: str) -> dict:
        template_name = custom_name if custom_name else "%(title)s"
        outtmpl = os.path.join(output_dir, f"{template_name}.%(ext)s")

        ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()

        ydl_opts: dict = {
            "outtmpl": outtmpl,
            "ffmpeg_location": ffmpeg_path,
            "noplaylist": True,
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
        }

        if selected_format == "Audio Only (MP3)":
            ydl_opts["format"] = "bestaudio/best"
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ]
        elif selected_format == "1080p (MP4)":
            ydl_opts["format"] = "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best"
            ydl_opts["merge_output_format"] = "mp4"
        elif selected_format == "720p (MP4)":
            ydl_opts["format"] = "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
            ydl_opts["merge_output_format"] = "mp4"
        else:
            ydl_opts["format"] = "bestvideo+bestaudio/best"
            ydl_opts["merge_output_format"] = "mp4"

        return ydl_opts

    def _progress_hook(self, d: dict) -> None:
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            pct = (downloaded / total) if total > 0 else 0.0
            speed = d.get("_speed_str", "").strip()
            eta = d.get("_eta_str", "").strip()
            pct_str = f"{pct * 100:.1f}%"
            details = " • ".join(p for p in [pct_str, speed, f"ETA {eta}" if eta else ""] if p)
            self.after(0, lambda p=pct, txt=f"Downloading... {details}": self._update_progress(p, txt))
        elif status == "finished":
            self.after(0, lambda: self._update_progress(1.0, "Processing / merging media..."))

    def _postprocessor_hook(self, d: dict) -> None:
        if d.get("status") == "started":
            self.after(0, lambda: self.status_label.configure(text="Converting / merging with FFmpeg..."))

    def _update_progress(self, fraction: float, text: str) -> None:
        self.progress_bar.set(max(0.0, min(1.0, fraction)))
        self.status_label.configure(text=text)

    def _download_worker(self, url: str, output_dir: str, custom_name: str, selected_format: str) -> None:
        try:
            ydl_opts = self._build_ydl_opts(output_dir, custom_name, selected_format)
            with YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            self.after(0, lambda: self._on_download_success(output_dir))
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_download_error(err_msg))

    def _on_download_success(self, output_dir: str) -> None:
        self.is_downloading = False
        self.download_btn.configure(state="normal", text="Download")
        self.fetch_btn.configure(state="normal")
        self.progress_bar.set(1.0)
        self.status_label.configure(text=f"Download finished! Saved to {output_dir}")
        messagebox.showinfo("Success", f"Download finished!\nSaved to:\n{output_dir}")

    def _on_download_error(self, error_msg: str) -> None:
        self.is_downloading = False
        self.download_btn.configure(state="normal", text="Download")
        self.fetch_btn.configure(state="normal")
        self.progress_bar.set(0)
        self.status_label.configure(text="Download failed.")
        messagebox.showerror("Download Error", f"An error occurred:\n{error_msg}")


if __name__ == "__main__":
    app = YouTubeDownloaderApp()
    app.mainloop()
