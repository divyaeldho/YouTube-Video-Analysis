import streamlit as st
import requests

FLASK_URL = "http://127.0.0.1:5000"

st.set_page_config(
    page_title="YouTube Video Analysis",
    layout="centered"
)

st.title(" YouTube Video Analysis")
st.write("Analyze YouTube videos using AI-powered pipeline")

#  Input 
youtube_url = st.text_input("🔗 Enter YouTube URL")

language = st.selectbox(
    "🌐 Select Language (optional)",
    ["Auto Detect", "Malayalam", "Tamil", "Hindi", "English"]
)


#  Button 
if st.button(" Analyze Video"):

    if not youtube_url:
        st.error(" Please enter a YouTube URL")
    else:
        payload = {"youtube_url": youtube_url}

        if language != "Auto Detect":
            payload["language"] = language

        try:
            with st.spinner("Starting analysis pipeline..."):
                response = requests.post(
                    f"{FLASK_URL}/analyze",
                    json=payload,
                    timeout=10
                )

            if response.status_code == 202:
                st.success(" Analysis started successfully!")
                st.info(
                    " Outputs will be saved in:\n\n"
                    "- outputs/question_answer/\n"
                    "- outputs/agreement/\n"
                    "- outputs/disagreement/\n\n"
                    "⏳ Processing may take a few minutes."
                )

            else:
                st.error(f" Backend error: {response.text}")

        except requests.exceptions.ConnectionError:
            st.error(" Flask backend is not running.\n\nRun `python app.py` first.")
        except Exception as e:
            st.error(f"Unexpected error: {str(e)}")
