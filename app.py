import io
import datetime
import streamlit as st
import speech_recognition as sr

try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

st.set_page_config(page_title="SpeakUp AI", page_icon="🎙️", layout="wide")

# ---------- Styling ----------
st.markdown("""
<style>
.stApp { background: #101322; color: #f5f6ff; }
.hero { padding: 28px; border-radius: 18px; text-align: center;
        background: linear-gradient(130deg,#7c3aed,#2563eb); }
.hero h1 { color: white; font-size: 2.7rem; margin-bottom: .2rem; }
.hero p { color: white; font-size: 1.1rem; }
div[data-testid="stMetric"] { background: #20243b; padding: 14px; border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

# ---------- Constants ----------
LANGUAGES = {
    "English": {"speech": "en-IN", "tts": "en"},
    "Hindi": {"speech": "hi-IN", "tts": "hi"},
    "Marathi": {"speech": "mr-IN", "tts": "mr"},
}
ROLES = ["AI/ML Engineer", "Data Analyst", "Python Developer", "SQL Developer", "MIS Executive", "HR Interview"]
QUESTION_BANK = {
    "AI/ML Engineer": [
        "Tell me about yourself.",
        "What is Machine Learning?",
        "Explain supervised and unsupervised learning.",
        "What is overfitting and how can you prevent it?",
        "Explain the difference between classification and regression.",
        "What is a neural network?",
    ],
    "Data Analyst": [
        "Tell me about yourself.",
        "What is the difference between SQL WHERE and HAVING?",
        "What is a KPI?",
        "How do you handle missing data?",
        "Explain a dashboard project you have completed.",
        "What is the difference between INNER JOIN and LEFT JOIN?",
    ],
    "Python Developer": [
        "Tell me about yourself.",
        "What are Python lists and tuples?",
        "What is a dictionary in Python?",
        "What is the difference between a function and a method?",
        "Explain exception handling.",
        "What are Python libraries?",
    ],
    "SQL Developer": [
        "Tell me about yourself.",
        "What is a primary key?",
        "Explain SQL JOIN.",
        "What is the difference between GROUP BY and ORDER BY?",
        "What is a subquery?",
        "What is normalization?",
    ],
    "MIS Executive": [
        "Tell me about yourself.",
        "How do you use Excel in reporting?",
        "What is a Pivot Table?",
        "What is VLOOKUP or XLOOKUP used for?",
        "How do you check data accuracy?",
        "How would you prepare a weekly report?",
    ],
    "HR Interview": [
        "Tell me about yourself.",
        "What are your strengths?",
        "What is one weakness you are improving?",
        "Why should we hire you?",
        "Where do you see yourself in five years?",
        "Why do you want this job?",
    ],
}
PRACTICE_TOPICS = ["Self Introduction", "Confidence", "Communication Skills", "Interview Etiquette", "Group Discussion", "Professional Behaviour"]
ENGLISH_TOPICS = ["Daily English", "Interview English", "Grammar", "Vocabulary", "Self Introduction", "Professional English"]

# ---------- Session state ----------
defaults = {
    "role": "AI/ML Engineer",
    "language": "English",
    "difficulty": "Beginner",
    "history": [],
    "last_transcription": "",
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

def speech_to_text(audio_file, language_code):
    """Convert Streamlit microphone recording to text using Google's online recognition."""
    if audio_file is None:
        return ""
    recognizer = sr.Recognizer()
    try:
        raw = audio_file.getvalue()
        # Streamlit's audio_input typically provides WAV audio.
        with sr.AudioFile(io.BytesIO(raw)) as source:
            recorded = recognizer.record(source)
        return recognizer.recognize_google(recorded, language=language_code)
    except sr.UnknownValueError:
        return "I couldn't understand the audio. Please speak clearly and try again."
    except sr.RequestError:
        return "Speech recognition service unavailable. Check your internet connection."
    except Exception as exc:
        return f"Audio error: {exc}"

def make_voice(text, lang_code):
    if not GTTS_AVAILABLE:
        return None
    try:
        mp3 = io.BytesIO()
        gTTS(text=text, lang=lang_code).write_to_fp(mp3)
        mp3.seek(0)
        return mp3
    except Exception:
        return None

def evaluate_answer(question, answer):
    """Transparent basic rubric. This is not an AI/semantic evaluator."""
    cleaned = answer.strip()
    words = len(cleaned.split())
    score = 0
    notes = []
    if words >= 35:
        score += 4
        notes.append("Good answer length—add a concise, relevant example.")
    elif words >= 15:
        score += 3
        notes.append("Try to add more detail and one practical example.")
    elif words >= 5:
        score += 2
        notes.append("Expand your answer with a clear explanation and example.")
    else:
        score += 1
        notes.append("Answer is too short. Try speaking in 3–5 complete sentences.")

    if any(token in cleaned.lower() for token in ["because", "for example", "such as", "project", "experience", "first", "then"]):
        score += 2
        notes.append("You included reasoning or an example.")
    else:
        notes.append("Add words like 'because' and give a real example to explain your point.")

    if cleaned.count(".") + cleaned.count("?") + cleaned.count("!") >= 1:
        score += 1
        notes.append("Use complete sentences and pause between ideas.")
    else:
        notes.append("Use clear sentence breaks while speaking.")

    if question.lower().startswith("tell me about yourself") and any(x in cleaned.lower() for x in ["education", "bca", "mca", "skill", "project"]):
        score += 2
        notes.append("You mentioned education, skills, or projects—good for an introduction.")
    elif any(x in cleaned.lower() for x in ["python", "machine learning", "sql", "data", "model", "algorithm"]):
        score += 1
        notes.append("You used relevant technical vocabulary.")

    score = min(score, 10)
    feedback = " ".join(notes)
    return score, feedback

def add_record(question, answer, score, feedback, activity="Mock Interview"):
    st.session_state.history.append({
        "date": datetime.datetime.now().strftime("%d %b %Y %H:%M"),
        "activity": activity,
        "question": question,
        "answer": answer,
        "score": score,
        "feedback": feedback,
    })

def coach_reply(topic, user_text, selected_language):
    """Simple offline coach prompt-response (not a generative AI model)."""
    if not user_text.strip():
        return "Please type or record something first."
    replies = {
        "English": "Nice practice! Try to answer in 3–5 clear sentences. Use this structure: point → reason → example → conclusion. Review the corrected version and practise once more.",
        "Hindi": "अच्छा अभ्यास! 3–5 स्पष्ट वाक्यों में बोलें। क्रम रखें: मुख्य बात → कारण → उदाहरण → निष्कर्ष। एक बार फिर अभ्यास करें।",
        "Marathi": "छान सराव! ३–५ स्पष्ट वाक्य बोला. क्रम ठेवा: मुख्य मुद्दा → कारण → उदाहरण → निष्कर्ष. पुन्हा एकदा सराव करा.",
    }
    return replies.get(selected_language, replies["English"])

# ---------- Sidebar ----------
st.sidebar.title("🎙️ SpeakUp AI")
page = st.sidebar.radio("Navigation", ["🏠 Home", "🎤 Mock Interview", "🗣️ Personality Development", "📚 English Practice", "📊 My Progress"])
st.sidebar.divider()
st.sidebar.caption("Voice recognition and voice playback require an internet connection.")

# ---------- Home ----------
if page == "🏠 Home":
    st.markdown("""<div class="hero"><h1>🎙️ SpeakUp AI</h1>
    <p>Voice Interview & Personality Development Coach</p>
    <p>Practise speaking. Build confidence. Prepare for your career.</p></div>""", unsafe_allow_html=True)
    st.write("")
    st.subheader("Welcome! Choose your practice settings")
    a, b, c = st.columns(3)
    with a:
        role = st.selectbox("Target role", ROLES, index=ROLES.index(st.session_state.role), key="home_role")
    with b:
        language = st.selectbox("Practice language", list(LANGUAGES), index=list(LANGUAGES).index(st.session_state.language), key="home_language")
    with c:
        difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"], index=["Beginner", "Intermediate", "Advanced"].index(st.session_state.difficulty), key="home_difficulty")
    if st.button("💾 Save Settings", type="primary"):
        st.session_state.role = role
        st.session_state.language = language
        st.session_state.difficulty = difficulty
        st.success("Settings saved. Open Mock Interview from the sidebar.")
    st.markdown("### What you can practise")
    x, y, z = st.columns(3)
    x.info("🎤 **Mock Interview**\\n\\nRole-based questions and answer feedback.")
    y.info("🗣️ **Personality Development**\\n\\nPractise confidence and professional communication.")
    z.info("🌍 **English Practice**\\n\\nSpeak, transcribe and practise vocabulary.")
    st.caption("This version uses a simple feedback rubric. It does not yet use a large language model to judge technical accuracy.")

# ---------- Mock Interview ----------
elif page == "🎤 Mock Interview":
    st.title("🎤 Mock Interview")
    st.write(f"Role: **{st.session_state.role}**  |  Language: **{st.session_state.language}**  |  Level: **{st.session_state.difficulty}**")
    questions = QUESTION_BANK.get(st.session_state.role, QUESTION_BANK["AI/ML Engineer"])
    question = st.selectbox("Choose an interview question", questions, key="mock_question")
    st.info(question)
    st.subheader("✍️ Type your answer")
    typed_answer = st.text_area("Your answer", height=150, placeholder="Write your answer here...", key="mock_typed_answer")
    st.divider()
    st.subheader("🎙️ Record your answer")
    selected_language = st.selectbox("Speech recognition language", list(LANGUAGES), index=list(LANGUAGES).index(st.session_state.language), key="mock_speech_language")
    audio = st.audio_input("Record your answer", key="mock_audio_input")
    if audio is not None:
        st.audio(audio)
        if st.button("🎯 Convert voice to text", key="mock_convert"):
            with st.spinner("Transcribing your recording..."):
                transcript = speech_to_text(audio, LANGUAGES[selected_language]["speech"])
            st.session_state.mock_transcript = transcript
            st.session_state.last_transcription = transcript
    transcript = st.session_state.get("mock_transcript", "")
    if transcript:
        st.text_area("Recognized speech", value=transcript, height=120, key="mock_transcript_display")
        if transcript.startswith(("I couldn't understand", "Speech recognition service", "Audio error:")):
            st.warning(transcript)
        else:
            st.caption("You can copy/edit the transcription above by using the typed-answer box, if needed.")
    if st.button("📊 Submit & Get Feedback", type="primary", key="mock_submit"):
        final_answer = typed_answer.strip() or transcript.strip()
        if not final_answer or final_answer.startswith(("I couldn't understand", "Speech recognition service", "Audio error:")):
            st.warning("Please type an answer or record a clear voice answer first.")
        else:
            score, feedback = evaluate_answer(question, final_answer)
            add_record(question, final_answer, score, feedback)
            st.success("Answer evaluated using the basic practice rubric.")
            st.metric("Practice score", f"{score}/10")
            st.write("**Feedback:**", feedback)
            st.write("**Your submitted answer:**", final_answer)
            st.caption("Score measures basic answer structure and length—not factual/technical correctness.")

# ---------- Personality Development ----------
elif page == "🗣️ Personality Development":
    st.title("🗣️ Personality Development Coach")
    st.write("Practise confidence, communication, and professional behaviour.")
    topic = st.selectbox("Choose a topic", PRACTICE_TOPICS, key="personality_topic")
    lang = st.selectbox("Speaking language", list(LANGUAGES), key="personality_language")
    typed = st.text_area("Write your practice response", height=130, key="personality_typed")
    audio = st.audio_input("🎙️ Record your practice", key="personality_audio")
    if audio is not None:
        st.audio(audio)
        if st.button("Convert practice voice", key="personality_convert"):
            with st.spinner("Transcribing..."):
                st.session_state.personality_transcript = speech_to_text(audio, LANGUAGES[lang]["speech"])
    transcript = st.session_state.get("personality_transcript", "")
    if transcript:
        st.text_area("Speech transcription", value=transcript, key="personality_transcript_display")
    if st.button("💬 Get Coach Feedback", key="personality_feedback"):
        text = typed.strip() or transcript.strip()
        if not text:
            st.warning("Please type or record your practice first.")
        else:
            response = coach_reply(topic, text, lang)
            st.write("**Coach feedback:**", response)
            add_record(topic, text, 0, response, activity="Personality Development")
            voice = make_voice(response, LANGUAGES[lang]["tts"])
            if voice:
                st.audio(voice, format="audio/mp3")
            else:
                st.caption("Voice reply could not be generated. Install gTTS and check internet connection.")

# ---------- English Practice ----------
elif page == "📚 English Practice":
    st.title("📚 English Speaking Practice")
    topic = st.selectbox("Choose practice topic", ENGLISH_TOPICS, key="english_topic")
    sentence = st.text_area("Write a sentence or short paragraph", height=120, key="english_text")
    audio = st.audio_input("🎙️ Speak in English", key="english_audio")
    if audio is not None:
        st.audio(audio)
        if st.button("Convert English speech", key="english_convert"):
            with st.spinner("Transcribing your speech..."):
                st.session_state.english_transcript = speech_to_text(audio, "en-IN")
    transcript = st.session_state.get("english_transcript", "")
    if transcript:
        st.text_area("Recognized English", value=transcript, height=100, key="english_transcript_display")
    if st.button("🧑‍🏫 Practice feedback", key="english_feedback"):
        text = sentence.strip() or transcript.strip()
        if not text:
            st.warning("Please type or record a sentence first.")
        else:
            word_count = len(text.split())
            st.write("**Your practice:**", text)
            st.write(f"Word count: {word_count}")
            st.info("Tip: speak slowly, use complete sentences, and pause between ideas. For detailed grammar correction, an AI model/API can be connected in a future version.")
            reply = "Good practice. Keep speaking every day, and try to use complete sentences with a clear beginning and ending."
            voice = make_voice(reply, "en")
            if voice:
                st.audio(voice, format="audio/mp3")
            add_record(topic, text, 0, reply, activity="English Practice")

# ---------- Progress ----------
elif page == "📊 My Progress":
    st.title("📊 My Progress")
    history = st.session_state.history
    interviews = [item for item in history if item["activity"] == "Mock Interview"]
    scored = [item["score"] for item in interviews]
    c1, c2, c3 = st.columns(3)
    c1.metric("Completed practices", len(history))
    c2.metric("Mock interviews", len(interviews))
    c3.metric("Average interview score", f"{sum(scored)/len(scored):.1f}/10" if scored else "—")
    if history:
        st.subheader("Recent practice history")
        for item in reversed(history[-10:]):
            with st.expander(f"{item['date']} · {item['activity']} · {item['score']}/10"):
                st.write("**Prompt:**", item["question"])
                st.write("**Answer:**", item["answer"])
                st.write("**Feedback:**", item["feedback"])
    else:
        st.info("Your practice history will appear here after you submit practice. It is stored for this session only.")
    st.caption("Session history resets when the app session restarts. Persistent storage can be added later.")
