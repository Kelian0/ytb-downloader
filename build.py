"""Cross-platform PyInstaller build script for YouTube Downloader.

Run on Windows to produce `dist/YouTubeDownloader.exe`.
Run on Linux to produce `dist/YouTubeDownloader`.
"""

import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "YouTubeDownloader",
        "--collect-data",
        "customtkinter",
        "--collect-binaries",
        "imageio_ffmpeg",
        str(ROOT / "main.py"),
    ]

    print(f"Building standalone executable for {platform.system()}...")
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)

    ext = ".exe" if platform.system() == "Windows" else ""
    output_path = ROOT / "dist" / f"YouTubeDownloader{ext}"
    print(f"\nBuild complete! Executable created at:\n  {output_path}")


if __name__ == "__main__":
    main()
