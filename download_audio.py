import os
import subprocess

#  CONFIG 
VIDEO_PATH = "video/source_video.webm"
AUDIO_OUTPUT_PATH = "audio/extracted.wav"


def extract_audio():
    """
    Extracts audio from downloaded video.
    Pipeline-safe: no arguments required.
    """

    print(" Extracting audio from video...")

    if not os.path.exists(VIDEO_PATH):
        raise FileNotFoundError(f"Video file not found: {VIDEO_PATH}")

    os.makedirs(os.path.dirname(AUDIO_OUTPUT_PATH), exist_ok=True)

    command = [
        "ffmpeg",
        "-y",
        "-i", VIDEO_PATH,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        AUDIO_OUTPUT_PATH
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    if result.returncode != 0:
        raise RuntimeError("FFmpeg audio extraction failed")

    print(f" Audio extracted successfully: {AUDIO_OUTPUT_PATH}")


#  TERMINAL TEST 
if __name__ == "__main__":
    extract_audio()
