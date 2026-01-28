import json
import subprocess
import os
import re

from sentence_transformers import SentenceTransformer, util


#  CONFIG 
TRANSCRIPT_PATH = "transcripts/transcript.json"
VIDEO_PATH = "video/source_video.webm"

BUFFER_SECONDS = 15
OUTPUT_DURATION = 30   # seconds
MAX_CLIPS_PER_CATEGORY = 10


#  NLP MODEL 
semantic_model = SentenceTransformer("all-MiniLM-L6-v2")


#  KEYWORDS 
QUESTION_KEYWORDS = [
    "what", "why", "how", "when", "where",
    "who", "which", "can you", "could you",
    "do you", "is it", "are you"
]

AGREEMENT_KEYWORDS = [
    "i agree", "yes", "right", "correct",
    "exactly", "true", "makes sense", "i think so"
]

DISAGREEMENT_KEYWORDS = [
    "i disagree", "no", "not correct",
    "not true", "wrong", "i dont think so"
]


#  SEMANTIC TEMPLATES 
INTENT_TEMPLATES = {
    "agreement": [
        "I agree with that",
        "That is correct",
        "Yes, absolutely",
        "That makes sense"
    ],
    "disagreement": [
        "I disagree with that",
        "That is wrong",
        "I do not agree",
        "That is not correct"
    ]
}

INTENT_EMBEDDINGS = {
    intent: semantic_model.encode(phrases)
    for intent, phrases in INTENT_TEMPLATES.items()
}


#  UTILS 
def clean_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_transcript(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Transcript not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def create_output_folders():
    os.makedirs("outputs/question_answer", exist_ok=True)
    os.makedirs("outputs/agreement", exist_ok=True)
    os.makedirs("outputs/disagreement", exist_ok=True)


def semantic_score(sentence_emb, intent):
    scores = util.cos_sim(sentence_emb, INTENT_EMBEDDINGS[intent])
    return float(scores.max())


#  AUDIO FIX 
def extract_audio_once():
    """
    Extract full audio ONCE as WAV.
    Avoids WebM + Opus seek issues.
    """
    if not os.path.exists("temp_audio.wav"):
        print("🔹 Extracting master audio...")
        subprocess.run([
            "ffmpeg", "-y",
            "-i", VIDEO_PATH,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "44100",
            "-ac", "2",
            "temp_audio.wav"
        ], check=True)


def extract_video_output(start_time, category, index):
    output_start = max(0, start_time - BUFFER_SECONDS)
    output_path = f"outputs/{category}/{category}_{index}.mp4"

    temp_video = "temp_video.mp4"
    temp_audio = "temp_audio_clip.wav"

    # Video only
    subprocess.run([
        "ffmpeg", "-y",
        "-ss", str(output_start),
        "-i", VIDEO_PATH,
        "-t", str(OUTPUT_DURATION),
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        temp_video
    ], check=True)

    # Audio only
    subprocess.run([
        "ffmpeg", "-y",
        "-ss", str(output_start),
        "-i", "temp_audio.wav",
        "-t", str(OUTPUT_DURATION),
        temp_audio
    ], check=True)

    # Merge
    subprocess.run([
        "ffmpeg", "-y",
        "-i", temp_video,
        "-i", temp_audio,
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "128k",
        output_path
    ], check=True)

    os.remove(temp_video)
    os.remove(temp_audio)


#  PIPELINE FUNCTION 
def extract_output():
    """
    Pipeline-safe extraction function.
    Extracts TOP-N most accurate clips per category.
    """

    print(" Loading transcript...")
    segments = load_transcript(TRANSCRIPT_PATH)

    create_output_folders()
    extract_audio_once()

    # --------- candidate buffers ---------
    question_candidates = []
    agreement_candidates = []
    disagreement_candidates = []

    print(" Detecting moments (TOP-10 per category)...")

    for segment in segments:
        raw_text = segment.get("english_cleaned", "")
        if not raw_text:
            continue

        cleaned_text = clean_text(raw_text)
        start_time = segment["start"]

        # Precompute embedding ONCE
        emb = semantic_model.encode(cleaned_text)

        #  Question 
        if any(q in cleaned_text for q in QUESTION_KEYWORDS):
            question_candidates.append({
                "start": start_time,
                "score": 1.0
            })
            continue

        #  Agreement 
        if any(w in cleaned_text for w in AGREEMENT_KEYWORDS):
            agreement_score = 1.0
        else:
            agreement_score = semantic_score(emb, "agreement")

        if agreement_score > 0.45:
            agreement_candidates.append({
                "start": start_time,
                "score": agreement_score
            })
            continue

        #  Disagreement 
        if any(w in cleaned_text for w in DISAGREEMENT_KEYWORDS):
            disagreement_score = 1.0
        else:
            disagreement_score = semantic_score(emb, "disagreement")

        if disagreement_score > 0.45:
            disagreement_candidates.append({
                "start": start_time,
                "score": disagreement_score
            })

    #  TOP-K EXTRACTION 
    def extract_top(candidates, category):
        top = sorted(
            candidates,
            key=lambda x: x["score"],
            reverse=True
        )[:MAX_CLIPS_PER_CATEGORY]

        for idx, item in enumerate(top, start=1):
            extract_video_output(item["start"], category, idx)

        print(f" {category}: extracted {len(top)} clips")

    extract_top(question_candidates, "question_answer")
    extract_top(agreement_candidates, "agreement")
    extract_top(disagreement_candidates, "disagreement")

    print(" Extraction completed (TOP clips only, with audio)!")


#  TERMINAL TEST 
if __name__ == "__main__":
    extract_output()
