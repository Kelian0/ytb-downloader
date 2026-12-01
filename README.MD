# YouTube Downloader

A modern, lightweight desktop application for downloading YouTube videos (MP4) and audio (MP3), built with Python, [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), and [yt-dlp](https://github.com/yt-dlp/yt-dlp).

<!-- Screenshot placeholder: replace with an actual screenshot of the app -->
<!-- ![YouTube Downloader Screenshot](assets/screenshot.png) -->

## Features

- **Modern UI** — Clean dark/light interface powered by CustomTkinter (automatically matches your system theme).
- **Video Preview** — Fetch and preview the video title, channel, duration, and thumbnail before downloading.
- **Format & Quality Selection** — Download in **Best Video (MP4)**, **1080p (MP4)**, **720p (MP4)**, or **Audio Only (MP3)**.
- **Custom Output Destination** — Choose any output folder (defaults to your `Downloads` folder and remembers your last choice) and customize the file name (auto-filled from the video title when previewed, or defaults to the title if left blank).
- **Non-Blocking Progress** — Downloads run in a background thread with a live progress bar, speed, and ETA.
- **Zero External FFmpeg Setup** — Uses `imageio-ffmpeg` so FFmpeg is bundled automatically for MP3 conversion and MP4 merging.
- **Portable Standalone Executable** — Build a single executable for **Windows (`.exe`)** or **Linux** that can be launched from anywhere.

---

## Running from Source

### Prerequisites

- Python 3.10 or newer (or a Conda environment)

### Installation

```bash
git clone <your-repo-url>
cd ytb-downloader
pip install -r requirements.txt
```

If you use Conda:

```bash
conda activate ytb_downloader
pip install -r requirements.txt
```

### Launch the App

```bash
python main.py
```

---

## Building a Standalone Executable (Linux & Windows)

PyInstaller builds native executables for the operating system it runs on:
- Run `build.py` on **Windows** to generate `dist/YouTubeDownloader.exe`
- Run `build.py` on **Linux** to generate `dist/YouTubeDownloader`

```bash
python build.py
```

Once complete, you can copy `dist/YouTubeDownloader` (or `dist/YouTubeDownloader.exe` on Windows) anywhere and launch it directly — no Python or FFmpeg installation required.

---

## Troubleshooting

- **Downloads fail with HTTP 403 / extractor errors**  
  YouTube frequently updates its site. Update `yt-dlp` and rebuild the executable:
  ```bash
  pip install -U yt-dlp
  python build.py
  ```
- **Windows SmartScreen / Antivirus warning on `.exe`**  
  Unsigned PyInstaller executables can occasionally trigger false positives. Building locally on your own machine or signing the binary resolves this.
- **Linux: `tkinter` not found**  
  If using system Python on Debian/Ubuntu, install `python3-tk`:
  ```bash
  sudo apt install python3-tk
  ```
