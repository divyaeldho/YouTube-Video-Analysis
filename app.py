from flask import Flask, request, jsonify
from pipeline import run_pipeline
import threading

app = Flask(__name__)


@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Backend running"}), 200


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True)

    if not data or "youtube_url" not in data:
        return jsonify({"error": "youtube_url is required"}), 400

    youtube_url = data["youtube_url"]
    language = data.get("language")  # Malayalam | Tamil | Hindi | English | None

    try:
        # 🔹 Run pipeline in background thread
        thread = threading.Thread(
            target=run_pipeline,
            args=(youtube_url, language)
        )
        thread.start()

        return jsonify({
            "status": "processing",
            "message": "Pipeline started",
            "selected_language": language or "Auto Detect",
            "outputs": {
                "agreement": "outputs/agreement/",
                "disagreement": "outputs/disagreement/",
                "question_answer": "outputs/question_answer/"
            }
        }), 202

    except Exception as e:
        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


if __name__ == "__main__":
    # ❗ debug=False to avoid double execution
    app.run(host="0.0.0.0", port=5000, debug=False)
