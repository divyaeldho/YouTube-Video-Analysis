import os
import json
import re
from pydub import AudioSegment
from google.cloud import speech
from google.cloud import translate_v2 as translate
from google.oauth2 import service_account

#  CONFIG 
AUDIO_PATH = "audio/extracted.wav"
CHUNK_FOLDER = "audio_chunks"
OUTPUT_FOLDER = "transcripts"
OUTPUT_FILE = "transcript.json"
CHUNK_LENGTH_MS = 50 * 1000   # 50 sec (Google sync safe)

LANGUAGE_NAME_TO_CODE = {
    "Malayalam": "ml-IN",
    "Hindi": "hi-IN",
    "Tamil": "ta-IN",
    "English": "en-IN"
}

#  AUTH 
credentials = service_account.Credentials.from_service_account_file(
    "google_key.json"
)

speech_client = speech.SpeechClient(credentials=credentials)
translate_client = translate.Client(credentials=credentials)

#  AUDIO CHUNKING
def split_audio():
    if not os.path.exists(AUDIO_PATH):
        raise FileNotFoundError(f"Audio file not found: {AUDIO_PATH}")

    os.makedirs(CHUNK_FOLDER, exist_ok=True)
    audio = AudioSegment.from_wav(AUDIO_PATH)

    chunks = []
    for idx, i in enumerate(range(0, len(audio), CHUNK_LENGTH_MS)):
        chunk = audio[i:i + CHUNK_LENGTH_MS]
        path = os.path.join(CHUNK_FOLDER, f"chunk_{idx}.wav")
        chunk.export(path, format="wav")
        chunks.append((path, i / 1000, (i + CHUNK_LENGTH_MS) / 1000))

    print(f" Created {len(chunks)} audio chunks")
    return chunks

#  CLEAN TRANSLATION 
def clean_translation(text: str) -> str:
    text = text.lower()
    text = re.sub(r"&[^;]+;", "", text)        # remove html entities
    text = re.sub(r"[^a-z0-9\s]", "", text)    # remove symbols
    text = re.sub(r"\s+", " ", text).strip()
    return text

#  TRANSCRIPTION 
def transcribe(language=None):
    """
    Args:
        language (str | None):
            Malayalam | Hindi | Tamil | English | None (Auto Detect)
    """

    if language and language in LANGUAGE_NAME_TO_CODE:
        language_code = LANGUAGE_NAME_TO_CODE[language]
        language_name = language
        print(f" Language selected: {language_name}")
    else:
        language_code = None
        language_name = "Auto Detect"
        print(" Language: Auto Detect")

    chunks = split_audio()
    segments = []

    for idx, (path, start, end) in enumerate(chunks, start=1):
        print(f"🎙 Transcribing chunk {idx}/{len(chunks)}")

        with open(path, "rb") as f:
            audio_bytes = f.read()

        audio = speech.RecognitionAudio(content=audio_bytes)

        if language_code:
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=16000,
                language_code=language_code,
                enable_automatic_punctuation=True
            )
        else:
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=16000,
                language_code="en-IN",
                alternative_language_codes=["ml-IN", "hi-IN", "ta-IN"],
                enable_automatic_punctuation=True
            )

        response = speech_client.recognize(config=config, audio=audio)

        for result in response.results:
            text = result.alternatives[0].transcript.strip()
            if not text:
                continue

            segment = {
                "start": round(start, 2),
                "end": round(end, 2),
                "source_language": language_name,
                "source_text": text
            }

            #  TRANSLATION 
            if language_code and language_code != "en-IN":
                translated = translate_client.translate(
                    text, target_language="en"
                )
                raw = translated["translatedText"]
                segment["english_translation_raw"] = raw
                segment["english_cleaned"] = clean_translation(raw)
            else:
                segment["english_translation_raw"] = text
                segment["english_cleaned"] = clean_translation(text)

            segments.append(segment)

    #  REMOVE DUPLICATES 
    unique = {}
    for seg in segments:
        key = (seg["start"], seg["end"])
        if key not in unique:
            unique[key] = seg

    final_segments = list(unique.values())

    #  SAVE TRANSCRIPT
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    output_path = os.path.join(OUTPUT_FOLDER, OUTPUT_FILE)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(final_segments, f, ensure_ascii=False, indent=2)

    print(" Transcript saved to:", output_path)
    print(f" Total segments: {len(final_segments)}")

    return final_segments

#  CLI RUN 
if __name__ == "__main__":
    transcribe()
