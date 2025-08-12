import io
import tempfile
import streamlit as st
import speech_recognition as sr
from deep_translator import GoogleTranslator
from gtts import gTTS

# Simple, robust browser recorder
from st_audiorec import st_audiorec

# -----------------------------------
# App setup
# -----------------------------------
st.set_page_config(page_title="Real-Time Translator", layout="centered")
st.title("🎙️ Real-Time English ↔ Urdu Speech Translator")

if "conversation" not in st.session_state:
    st.session_state.conversation = []

recognizer = sr.Recognizer()
mode = st.radio("Choose Translation Direction", ["English to Urdu", "Urdu to English"])

# -----------------------------------
# Helpers
# -----------------------------------
def translate_and_speak(original_text: str, direction: str):
    if direction == "English to Urdu":
        translated = GoogleTranslator(source="en", target="ur").translate(original_text)
        tts_lang = "ur"
    else:
        translated = GoogleTranslator(source="ur", target="en").translate(original_text)
        tts_lang = "en"

    st.success(f"🗣 You said:\n**{original_text}**")
    st.success(f"🌐 Translation:\n**{translated}**")

    tts = gTTS(translated, lang=tts_lang)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
        tts.save(fp.name)
        st.audio(fp.name, format="audio/mp3")

    st.session_state.conversation.append({
        "type": "Voice",
        "direction": direction,
        "original": original_text,
        "translated": translated
    })

# -----------------------------------
# 🎤 Voice Translation Section
# -----------------------------------
st.subheader("🎤 Speak Now")

st.caption("Click the mic, speak, then click again to stop.")
wav_bytes = st_audiorec()  # returns WAV bytes (or None while idle)

if wav_bytes is not None:
    # Play back what was captured
    st.audio(wav_bytes, format="audio/wav")

    # Send to Google Speech
    try:
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio = recognizer.record(source)

        if mode == "English to Urdu":
            original = recognizer.recognize_google(audio, language="en-GB")
        else:
            # If accuracy is low, try "ur-PK"
            # original = recognizer.recognize_google(audio, language="ur-PK")
            original = recognizer.recognize_google(audio, language="ur")

        translate_and_speak(original, mode)

    except sr.UnknownValueError:
        st.error("❌ Could not understand speech. Try speaking closer to the mic.")
    except Exception as e:
        st.error(f"❗ Error: {e}")

# -----------------------------------
# 📝 Text Translation Section
# -----------------------------------
st.subheader("📝 Type or Paste Text")
text_input = st.text_area("Enter sentence below:", "")

if st.button("Translate Text"):
    if text_input.strip() == "":
        st.warning("Please enter some text.")
    else:
        try:
            if mode == "English to Urdu":
                translated = GoogleTranslator(source="en", target="ur").translate(text_input)
                tts_lang = "ur"
            else:
                translated = GoogleTranslator(source="ur", target="en").translate(text_input)
                tts_lang = "en"

            st.success(f"📝 Original:\n**{text_input}**")
            st.success(f"🌐 Translation:\n**{translated}**")

            tts = gTTS(translated, lang=tts_lang)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                tts.save(fp.name)
                st.audio(fp.name, format="audio/mp3")

            st.session_state.conversation.append({
                "type": "Text",
                "direction": mode,
                "original": text_input,
                "translated": translated
            })

        except Exception as e:
            st.error(f"❗ Error: {e}")

# -----------------------------------
# 📜 Conversation History
# -----------------------------------
st.markdown("---")
st.subheader("📜 Conversation History")

if st.button("🧹 Clear History"):
    st.session_state.conversation = []
    st.info("History cleared.")

for i, entry in enumerate(reversed(st.session_state.conversation), 1):
    st.markdown(f"**{i}. [{entry.get('type','Unknown')}] {entry.get('direction','Unknown')}**")
    st.markdown(f"- 🗣 Original: {entry.get('original','N/A')}")
    st.markdown(f"- 🌐 Translated: {entry.get('translated','N/A')}")
    st.markdown("---")
