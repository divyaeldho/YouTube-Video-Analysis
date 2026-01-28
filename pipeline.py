import sys
import os
import time

from download_video import download_video
from download_audio import extract_audio
from transcribe import transcribe
from extract_output import extract_output


def run_pipeline(youtube_url, language=None):
    """
    Central AI pipeline controller.

    Args:
        youtube_url (str): YouTube video URL
        language (str | None): Malayalam | Tamil | Hindi | English | None (Auto Detect)
    """

    try:
        print("\n Starting AI Moment Extraction Pipeline\n")

        # Step 1: Download video
        print(" Step 1: Downloading video...")
        download_video(youtube_url)

        # Step 2: Extract audio
        print(" Step 2: Extracting audio...")
        extract_audio()

        # Step 3: Transcription
        print(" Step 3: Transcribing audio...")
        transcribe(language)

        #  WAIT until transcript file exists
        transcript_path = os.path.join("transcripts", "transcript.json")
        print(" Waiting for transcript file...")

        for _ in range(180):  # wait up to 180 seconds
            if os.path.exists(transcript_path):
                print(" Transcript file detected")
                break
            time.sleep(1)
        else:
            raise FileNotFoundError("Transcript file was not created")

        # Step 4: Moment extraction + clip generation
        print(" Step 4: Extracting moments and generating clips...")
        extract_output()

        print("\n Pipeline completed successfully!\n")
        return True

    except Exception as e:
        print("\n Pipeline failed!")
        print("Error:", str(e))
        return False


#  TERMINAL EXECUTION 
if __name__ == "__main__":

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python pipeline.py <youtube_url> [language]")
        print("\nExamples:")
        print("  python pipeline.py https://youtu.be/xxxx")
        print("  python pipeline.py https://youtu.be/xxxx Malayalam")
        sys.exit(1)

    youtube_url = sys.argv[1]
    language = sys.argv[2] if len(sys.argv) > 2 else None

    run_pipeline(youtube_url, language)
