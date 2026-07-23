import tkinter as tk
from tkinter import messagebox
from yt_dlp import YoutubeDL

def download(url: str, output: str, audio: bool):
    if audio:
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": f"{output}/%(title)s.%(ext)s",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
    else:
        ydl_opts = {
            "format": "bestvideo+bestaudio/best",
            "outtmpl": f"{output}/%(title)s.%(ext)s",
            "merge_output_format": "mp4",
        }

    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

def start_download():
    url = url_entry.get()
    if not url:
        messagebox.showerror("Error", "URL cannot be empty")
        return
        
    try:
        download(url, "downloads", audio_var.get())
        messagebox.showinfo("Success", "Download finished!")
        url_entry.delete(0, tk.END)
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred:\n{e}")

root = tk.Tk()
root.title("YouTube Downloader")
root.geometry("400x200")

tk.Label(root, text="URL:").pack(pady=5)
url_entry = tk.Entry(root, width=40)
url_entry.pack(pady=5)

audio_var = tk.BooleanVar()
tk.Checkbutton(root, text="MP3 (Audio only)", variable=audio_var).pack(pady=5)

tk.Button(root, text="Download", command=start_download).pack(pady=15)

if __name__ == "__main__":
    root.mainloop()