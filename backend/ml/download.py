# ml/download_youtube.py
import yt_dlp
from pathlib import Path

SAVE_DIR = Path("../datasets/raw/pro")
SAVE_DIR.mkdir(parents=True, exist_ok=True)

def download_video(url, filename):
    ydl_opts = {
        'outtmpl': str(SAVE_DIR / f"{filename}.mp4"),
        'format': 'mp4',
        'quiet': False,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])


if __name__ == "__main__":
    videos = [
        # Rory
        ("https://www.youtube.com/shorts/HY0M2fo93as", "rory_001"),
        # Tiger
        ("https://www.youtube.com/shorts/W2eTvNqb0s8", "tiger_001"),
        #viktor hovland
        ("https://www.youtube.com/shorts/kBiF8lEpwPQ", "viktor_001"),
        

    ]

    for url, name in videos:
        download_video(url, name)