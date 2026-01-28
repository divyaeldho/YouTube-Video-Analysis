import os
import yt_dlp


#  CONFIG 
VIDEO_DIR = "video"
VIDEO_BASENAME = "source_video"
FINAL_VIDEO_PATH = f"{VIDEO_DIR}/{VIDEO_BASENAME}.webm"


def download_video(video_url):
    """
    Downloads a YouTube video and saves it as:
    video/source_video.webm

    Pipeline-safe, deterministic filename.
    """

    print("📥 Downloading YouTube video...")

    os.makedirs(VIDEO_DIR, exist_ok=True)

    ydl_options = {
        "format": "bestvideo+bestaudio/best",
        "outtmpl": f"{VIDEO_DIR}/{VIDEO_BASENAME}.%(ext)s",
        "merge_output_format": "webm",
        "quiet": True,
        "noplaylist": True
    }

    try:
        with yt_dlp.YoutubeDL(ydl_options) as downloader:
            downloader.download([video_url])

        if not os.path.exists(FINAL_VIDEO_PATH):
            raise FileNotFoundError("Final video file not created")

        print(f" Video downloaded successfully: {FINAL_VIDEO_PATH}")

    except Exception as error:
        raise RuntimeError(f"Video download failed: {error}")


#  TERMINAL TEST 
if __name__ == "__main__":
    test_url = "https://youtu.be/hFr7UsovOBQ"
    download_video(test_url)
