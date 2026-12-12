import streamlit as st
import os
import json
from groq import Groq


# -------------------------------
# PAGE CONFIGURATION
# -------------------------------

st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="📝",
    layout="centered"
)

st.title("📝 AI Quiz Generator")
st.write("Create your own quiz using Artificial Intelligence!")
st.divider()


# -------------------------------
# GET GROQ API KEY
# -------------------------------

def get_api_key():
    # First, check environment variable
    api_key = os.getenv("GROQ_API_KEY", "")

    if api_key:
        return api_key

    # If not found, check Streamlit Cloud Secrets
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return ""


# -------------------------------
# GENERATE QUIZ
# -------------------------------

def generate_quiz(topic, number, difficulty):

    api_key = get_api_key()

    if not api_key:
        st.error(
            "API key not found. Please add GROQ_API_KEY "
            "to your Colab Secrets or Streamlit Cloud Secrets."
        )
        return None

    client = Groq(api_key=api_key)

    prompt = f"""
    Create a multiple-choice quiz about: {topic}

    Requirements:
    - Generate exactly {number} questions.
    - Difficulty level: {difficulty}.
    - Each question must have exactly four options.
    - Only one option must be correct.
    - Provide a short explanation for each answer.

    Return only valid JSON using this exact structure:

    {{
        "questions": [
            {{
                "question": "Question text",
                "options": [
                    "Option A",
                    "Option B",
                    "Option C",
                    "Option D"
                ],
                "correct_answer": "Option A",
                "explanation": "Explanation of the correct answer"
            }}
        ]
    }}

    Make sure correct_answer exactly matches one of the four options.
    """

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert quiz generator. Return valid JSON only."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.7,
            max_tokens=6000
        )

        result = json.loads(response.choices[0].message.content)

        questions = result.get("questions", [])

        # Validate generated questions
        if len(questions) != number:
            st.error("The AI generated an unexpected number of questions. Please try again.")
            return None

        for q in questions:
            if (
                not isinstance(q.get("question"), str)
                or not isinstance(q.get("options"), list)
                or len(q["options"]) != 4
                or q.get("correct_answer") not in q["options"]
                or not isinstance(q.get("explanation"), str)
            ):
                st.error("The AI returned an invalid question. Please generate another quiz.")
                return None

        return questions

    except Exception as e:
        st.error(f"Something went wrong while generating the quiz: {e}")
        return None


# -------------------------------
# SESSION STATE
# -------------------------------

if "quiz" not in st.session_state:
    st.session_state.quiz = None

if "submitted" not in st.session_state:
    st.session_state.submitted = False

if "score" not in st.session_state:
    st.session_state.score = 0


# -------------------------------
# QUIZ SETTINGS
# -------------------------------

st.subheader("Create Your Quiz")

topic = st.text_input(
    "Enter your quiz topic",
    placeholder="Example: Python, Artificial Intelligence, Science"
)

number = st.selectbox(
    "Number of questions",
    [5, 10, 15, 20]
)

difficulty = st.selectbox(
    "Select difficulty",
    ["Easy", "Medium", "Hard"]
)


# -------------------------------
# GENERATE QUIZ BUTTON
# -------------------------------

if st.button("✨ Generate Quiz", use_container_width=True):

    if not topic.strip():
        st.warning("Please enter a quiz topic.")

    else:
        with st.spinner("AI is generating your quiz..."):

            questions = generate_quiz(
                topic.strip(),
                number,
                difficulty
            )

            if questions:
                st.session_state.quiz = questions
                st.session_state.submitted = False
                st.session_state.score = 0

                # Clear previous answers
                for key in list(st.session_state.keys()):
                    if key.startswith("answer_"):
                        del st.session_state[key]

                st.rerun()


# -------------------------------
# DISPLAY QUIZ
# -------------------------------

if st.session_state.quiz:

    st.divider()
    st.subheader("Your Quiz")

    questions = st.session_state.quiz

    # Display all questions inside a form
    with st.form("quiz_form"):

        for i, q in enumerate(questions):

            st.markdown(f"**Q{i + 1}. {q['question']}**")

            st.radio(
                "Choose your answer:",
                q["options"],
                index=None,
                key=f"answer_{i}"
            )

            st.write("")

        submitted = st.form_submit_button(
            "Submit Answers",
            use_container_width=True
        )

    # -------------------------------
    # CALCULATE SCORE
    # -------------------------------

    if submitted:

        unanswered = [
            i for i in range(len(questions))
            if not st.session_state.get(f"answer_{i}")
        ]

        if unanswered:
            st.warning("Please answer all questions before submitting.")

        else:
            score = 0

            for i, q in enumerate(questions):

                user_answer = st.session_state.get(f"answer_{i}")

                if user_answer == q["correct_answer"]:
                    score += 1

            st.session_state.score = score
            st.session_state.submitted = True
            st.rerun()


# -------------------------------
# SHOW RESULTS
# -------------------------------

if st.session_state.submitted:

    questions = st.session_state.quiz
    score = st.session_state.score
    total = len(questions)

    percentage = (score / total) * 100

    st.divider()
    st.subheader("🎉 Quiz Results")

    st.metric("Your Score", f"{score} / {total}")
    st.metric("Percentage", f"{percentage:.1f}%")

    if percentage >= 80:
        st.success("Excellent work! You did a great job!")

    elif percentage >= 50:
        st.info("Good effort! Keep practicing.")

    else:
        st.warning("Keep learning! You can improve with practice.")

    st.divider()
    st.subheader("Answer Review")

    for i, q in enumerate(questions):

        user_answer = st.session_state.get(f"answer_{i}")
        correct_answer = q["correct_answer"]

        st.markdown(f"**Q{i + 1}. {q['question']}**")

        if user_answer == correct_answer:
            st.success(f"Your answer: {user_answer} — Correct!")

        else:
            st.error(f"Your answer: {user_answer} — Incorrect")

        st.info(f"Correct answer: {correct_answer}")

        st.write(f"**Explanation:** {q['explanation']}")

        st.divider()

    # Generate another quiz
    if st.button("🔄 Generate Another Quiz", use_container_width=True):

        st.session_state.quiz = None
        st.session_state.submitted = False
        st.session_state.score = 0

        for key in list(st.session_state.keys()):
            if key.startswith("answer_"):
                del st.session_state[key]

        st.rerun()
