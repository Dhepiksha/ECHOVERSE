import streamlit as st
from gtts import gTTS
from googletrans import Translator
import io
from pypdf import PdfReader # For PDF text extraction
import os # To clean up audio files

# --- Configuration ---
# Language mapping: Key is display name, value is language code for gTTS and googletrans
languages = {
    "English": "en",
    "Hindi": "hi",
    "Tamil": "ta",
    "Malayalam": "ml",
    "Kannada": "kn",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Telugu": "te",
    "Marathi": "mr",
    "Gujarati": "gu",
    "Bengali": "bn",
    "Japanese": "ja",
    "Korean": "ko",
    "Chinese (Mandarin)": "zh-cn"
}

# --- Helper Functions ---
def extract_text_from_pdf(pdf_file):
    """Extracts text from a PDF file."""
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        # Check if page.extract_text() returns None (e.g., image-based PDFs)
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
        else:
            st.warning(f"Could not extract text from a page in '{pdf_file.name}'. It might be an image-only PDF.")
    return text.strip()

def extract_text_from_txt(txt_file):
    """Extracts text from a TXT file."""
    # Decode as UTF-8, handling potential errors
    return txt_file.getvalue().decode("utf-8", errors="ignore").strip()

# --- Streamlit UI ---
st.set_page_config(
    page_title="Multilingual Text-to-Speech Platform",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🗣️ Multilingual Text-to-Speech Platform")
st.markdown("""
Welcome to the Text-to-Speech platform! You can either type text, upload a `.txt` or `.pdf` file,
translate it to your desired language, and generate speech.
""")

# --- Sidebar for Settings ---
st.sidebar.header("Settings")
selected_lang_name = st.sidebar.selectbox("Select Target Language:", list(languages.keys()), index=0)
target_lang_code = languages[selected_lang_name]

# Voice mood selection - placeholder for gTTS limitations
st.sidebar.subheader("Voice Style/Mood (Limited by gTTS)")
voice_mood = st.sidebar.selectbox(
    "Choose a Voice Style:",
    ["Standard", "Slow/Deliberate"], # gTTS only realistically supports 'slow'
    help="Note: gTTS has limited voice style control. 'Slow/Deliberate' uses gTTS's 'slow' parameter. For true expressive moods (dramatic, sensual, inspiring), advanced TTS APIs (e.g., Google Cloud TTS, AWS Polly) are required."
)



# --- Main Content Area ---

uploaded_file = st.file_uploader("Upload a text (.txt) or PDF (.pdf) file", type=["txt", "pdf"])
raw_text_from_file = ""

if uploaded_file is not None:
    file_extension = uploaded_file.name.split('.')[-1].lower()
    if file_extension == "txt":
        raw_text_from_file = extract_text_from_txt(uploaded_file)
        st.info(f"Loaded text from {uploaded_file.name}")
    elif file_extension == "pdf":
        with st.spinner("Extracting text from PDF... This may take a moment for large files."):
            try:
                raw_text_from_file = extract_text_from_pdf(uploaded_file)
                st.info(f"Loaded text from {uploaded_file.name}")
            except Exception as e:
                st.error(f"Error extracting text from PDF: {e}")
                raw_text_from_file = ""
    st.markdown("---")

user_text = st.text_area(
    "Or, enter your text here (overrides file content if both are present):",
    value=raw_text_from_file, # Pre-fill with uploaded text
    height=250,
    placeholder="Type or paste your English text here..."
)

# --- Processing ---
if st.button("Generate Speech"):
    if not user_text.strip():
        st.warning("Please enter some text or upload a file to convert.")
    else:
        translator = Translator()
        translated_text = ""
        translation_successful = False

        with st.spinner(f"Translating and generating speech in {selected_lang_name}..."):
            try:
                # Determine source language (assuming English for input as per prompt)
                # If target is English, no translation needed
                if target_lang_code == "en":
                    translated_text = user_text
                    st.info("No translation needed (target language is English).")
                else:
                    # Translate to target language
                    translation_result = translator.translate(user_text, dest=target_lang_code)
                    translated_text = translation_result.text
                    st.success(f"Text successfully translated to {selected_lang_name}.")
                translation_successful = True
            except Exception as e:
                st.error(f"Error during translation: {e}. Please try again.")
                st.warning("Translation relies on an unofficial Google Translate API which can be unstable or rate-limited. If it fails, try again later or with shorter text.")


            if translation_successful:
                st.subheader(f"Translated Text ({selected_lang_name}):")
                st.write(translated_text)

                # Configure gTTS based on selected mood (limited)
                is_slow = (voice_mood == "Slow/Deliberate")

                try:
                    # Generate speech
                    # Create a unique filename based on language and mood to avoid conflicts
                    audio_file_name = f"speech_{selected_lang_name}_{voice_mood.replace('/', '_').lower().replace(' ', '_')}.mp3"
                    tts = gTTS(text=translated_text, lang=target_lang_code, slow=is_slow)
                    tts.save(audio_file_name)

                    st.success(f"Speech generated successfully in {selected_lang_name} ({voice_mood} style)!")
                    st.audio(audio_file_name, format="audio/mpeg")

                    with open(audio_file_name, "rb") as f:
                        st.download_button(
                            label="Download Audio",
                            data=f,
                            file_name=audio_file_name,
                            mime="audio/mpeg"
                        )
                    # Clean up the generated audio file after offering download
                    os.remove(audio_file_name)

                except Exception as e:
                    st.error(f"Error generating speech: {e}. This might happen for very long texts, an unsupported language code by gTTS, or network issues.")
                    st.info("Please try with shorter text or a different language/voice style.")

# --- Footer ---
st.markdown("---")
st.markdown("Developed with ❤️ using Streamlit, gTTS, and googletrans.")
