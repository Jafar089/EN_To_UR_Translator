import streamlit as st
from streamlit_webrtc import webrtc_streamer, AudioProcessorBase
from streamlit_webrtc import WebRtcMode
import speech_recognition as sr
from deep_translator import GoogleTranslator
from gtts import gTTS
import tempfile
import queue
import av

# ------------------------------
# Streamlit app config
# ------------------------------
st.set_page_config(page_title="Real-Time Translator", layout="centered")
st.title("🎙️ Real-Time English ↔ Urdu Speech Translator")

# Initialize session state
if "conversation" not in st.session_state:
    st.session_state.conversation = []

# Language direction selector
mode = st.radio("Choose Translation Direction", ["English to Urdu", "Urdu to English"])

# ------------------------------
# 🎤 Audio Processor (WebRTC)
# ------------------------------
class AudioProcessor(AudioProcessorBase):
    def __init__(self) -> None:
        self.q = queue.Queue()

    def recv_audio_frame(self, frame: av.AudioFrame) -> av.AudioFrame:
        # Collect audio frames in a queue
        audio = frame.to_ndarray()
        self.q.put(audio)
        return frame

# ------------------------------
# 🎤 Voice Translation Section
# ------------------------------
st.subheader("🎤 Speak Now")


webrtc_ctx = webrtc_streamer(
    key="speech-translator",
    mode=WebRtcMode.SENDONLY,
    audio_processor_factory=AudioProcessor,
    media_stream_constraints={"audio": True, "video": False},
)


if st.button("Translate Speech"):
    if not webrtc_ctx or not webrtc_ctx.audio_receiver:
        st.warning("⚠️ Please allow microphone access and speak first.")
    else:
        try:
            # Save audio from queue to file
            audio_frames = []
            while not webrtc_ctx.audio_receiver.frames.empty():
                frame = webrtc_ctx.audio_receiver.frames.get()
                audio_frames.append(frame.to_ndarray())

            if len(audio_frames) == 0:
                st.warning("⏳ No speech detected. Try again.")
            else:
                # Save temp audio file
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as fp:
                    wav_file = fp.name

                # Use SpeechRecognition on the audio
                recognizer = sr.Recognizer()
                with sr.AudioFile(wav_file) as source:
                    audio = recognizer.record(source)

                    if mode == "English to Urdu":
                        original = recognizer.recognize_google(audio, language='en-GB')
                        translated = GoogleTranslator(source='en', target='ur').translate(original)
                        tts_lang = 'ur'
                    else:
                        original = recognizer.recognize_google(audio, language='ur')
                        translated = GoogleTranslator(source='ur', target='en').translate(original)
                        tts_lang = 'en'

                # Show results
                st.success(f"🗣 You said:\n**{original}**")
                st.success(f"🌐 Translation:\n**{translated}**")

                # Play translated audio
                tts = gTTS(translated, lang=tts_lang)
                with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as fp:
                    tts.save(fp.name)
                    st.audio(fp.name, format='audio/mp3')

                # Save to history
                st.session_state.conversation.append({
                    "type": "Voice",
                    "direction": mode,
                    "original": original,
                    "translated": translated
                })

        except sr.UnknownValueError:
            st.error("❌ Could not understand speech.")
        except Exception as e:
            st.error(f"❗ Error: {e}")

# ------------------------------
# 📝 Text Translation Section
# ------------------------------
st.subheader("📝 Type or Paste Text")

text_input = st.text_area("Enter sentence below:", "")

if st.button("Translate Text"):
    if text_input.strip() == "":
        st.warning("Please enter some text.")
    else:
        try:
            if mode == "English to Urdu":
                translated = GoogleTranslator(source='en', target='ur').translate(text_input)
                tts_lang = 'ur'
            else:
                translated = GoogleTranslator(source='ur', target='en').translate(text_input)
                tts_lang = 'en'

            st.success(f"📝 Original:\n**{text_input}**")
            st.success(f"🌐 Translation:\n**{translated}**")

            # Play audio
            tts = gTTS(translated, lang=tts_lang)
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as fp:
                tts.save(fp.name)
                st.audio(fp.name, format='audio/mp3')

            # Save to history
            st.session_state.conversation.append({
                "type": "Text",
                "direction": mode,
                "original": text_input,
                "translated": translated
            })

        except Exception as e:
            st.error(f"❗ Error: {e}")

# ------------------------------
# 📜 Conversation History Section
# ------------------------------
st.markdown("---")
st.subheader("📜 Conversation History")

if st.button("🧹 Clear History"):
    st.session_state.conversation = []
    st.info("History cleared.")

for i, entry in enumerate(reversed(st.session_state.conversation), 1):
    entry_type = entry.get("type", "Unknown")
    direction = entry.get("direction", "Unknown")
    original = entry.get("original", "N/A")
    translated = entry.get("translated", "N/A")

    st.markdown(f"**{i}. [{entry_type}] {direction}**")
    st.markdown(f"- 🗣 Original: {original}")
    st.markdown(f"- 🌐 Translated: {translated}")
    st.markdown("---")
