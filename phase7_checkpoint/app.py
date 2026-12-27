import os
import base64
import time
from datetime import date

import streamlit as st
from dotenv import load_dotenv
from sarvamai import SarvamAI

from database import (
    initialize_database,
    load_tasks,
    save_tasks,
    update_task,
    delete_task,
    search_tasks,
)

# --------------------------------------------------
# CONFIGURATION AND INITIALIZATION
# --------------------------------------------------

st.set_page_config(
    page_title="TaskPilot AI",
    page_icon="🚀",
    layout="wide",
)

load_dotenv()

api_key = os.getenv("SARVAM_API_KEY", "").strip()
client = SarvamAI(api_subscription_key=api_key) if api_key else None

initialize_database()

if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()


if "plan" not in st.session_state:
    st.session_state.plan = ""

if "execution_output" not in st.session_state:
    st.session_state.execution_output = ""

if "voice_transcript" not in st.session_state:
    st.session_state.voice_transcript = ""

if "next_task_id" not in st.session_state:
    st.session_state.next_task_id = (
        max((task["id"] for task in st.session_state.tasks), default=0) + 1
    )

if "focus_end_time" not in st.session_state:
    st.session_state.focus_end_time = None

if "focus_duration_seconds" not in st.session_state:
    st.session_state.focus_duration_seconds = 25 * 60


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.title("🚀 TaskPilot AI")
    st.caption("Your personal productivity assistant")
    st.divider()

    st.subheader("⚙️ Settings")
    st.write("AI Engine: Sarvam 105B")
    st.write("Version: 0.2")

    if client is None:
        st.warning("Sarvam API key not found. AI and voice features are unavailable.")
    else:
        st.success("Sarvam AI is configured.")

    st.info("Plan your work. Complete your goals.")


# --------------------------------------------------
# MAIN HEADER
# --------------------------------------------------

st.title("🚀 TaskPilot AI")
st.subheader("Stop procrastinating. Start accomplishing.")
st.write(
    "Organize your tasks, set priorities, manage deadlines "
    "and create AI-powered plans."
)
st.divider()


# --------------------------------------------------
# ADD NEW TASK
# --------------------------------------------------

st.header("➕ Add a New Task")

with st.form("add_task_form", clear_on_submit=True):
    task_title = st.text_input(
        "What do you need to accomplish?",
        placeholder="Example: Complete Digital Electronics assignment",
    )

    col1, col2 = st.columns(2)

    with col1:
        priority = st.selectbox(
            "Task priority",
            ["High", "Medium", "Low"],
        )

    with col2:
        deadline = st.date_input(
            "Task deadline",
            value=date.today(),
        )

    submitted = st.form_submit_button("Add Task", type="primary")

    if submitted:
        if not task_title.strip():
            st.warning("Please enter a task name.")
        else:
            task_id = st.session_state.next_task_id

            new_task = {
                "id": task_id,
                "title": task_title.strip(),
                "priority": priority,
                "deadline": deadline,
                "completed": False,
            }

            st.session_state.tasks.append(new_task)
            st.session_state[f"task_done_{task_id}"] = False
            st.session_state.next_task_id += 1

            # Save immediately so a newly added task is persisted.
            save_tasks(st.session_state.tasks)
            st.success("Task added successfully!")
            st.rerun()

st.divider()


# --------------------------------------------------
# REFRESH TASKS FROM DATABASE
# --------------------------------------------------

st.session_state.tasks = load_tasks()

# --------------------------------------------------
# PRODUCTIVITY DASHBOARD
# --------------------------------------------------

st.header("📊 Your Productivity Dashboard")

total_tasks = len(st.session_state.tasks)
completed_tasks = sum(
    bool(task["completed"]) for task in st.session_state.tasks
)
pending_tasks = total_tasks - completed_tasks

progress = completed_tasks / total_tasks if total_tasks else 0.0

c1, c2, c3 = st.columns(3)
c1.metric("Total Tasks", total_tasks)
c2.metric("Completed", completed_tasks)
c3.metric("Pending", pending_tasks)

st.write("Overall Progress")
st.progress(progress)
st.caption(f"{int(progress * 100)}% of your tasks completed")

st.divider()

# --------------------------------------------------
# PHASE 7 - STEP 6: TASK STATISTICS
# --------------------------------------------------

st.subheader("📈 Task Statistics")

today = date.today()

total_tasks = len(st.session_state.tasks)

completed_tasks = sum(
    1 for task in st.session_state.tasks
    if task["completed"]
)

pending_tasks = total_tasks - completed_tasks

high_priority_tasks = sum(
    1 for task in st.session_state.tasks
    if task["priority"] == "High" and not task["completed"]
)

overdue_tasks = sum(
    1 for task in st.session_state.tasks
    if not task["completed"] and task["deadline"] < today
)

due_today_tasks = sum(
    1 for task in st.session_state.tasks
    if not task["completed"] and task["deadline"] == today
)

stat1, stat2, stat3 = st.columns(3)

stat1.metric("🔴 High Priority", high_priority_tasks)
stat2.metric("⏰ Overdue", overdue_tasks)
stat3.metric("📅 Due Today", due_today_tasks)

stat4, stat5, stat6 = st.columns(3)

stat4.metric("✅ Completed", completed_tasks)
stat5.metric("📝 Pending", pending_tasks)
stat6.metric(
    "📊 Completion Rate",
    f"{(completed_tasks / total_tasks * 100):.1f}%"
    if total_tasks > 0 else "0%"
)


# --------------------------------------------------
# TASK MANAGEMENT
# --------------------------------------------------

st.header("📋 My Tasks")

tasks = st.session_state.tasks

if not tasks:
    st.info("You haven't added any tasks yet. Add your first task above!")

else:
    # SEARCH
    search_keyword = st.text_input(
        "🔍 Search tasks",
        placeholder="Enter task title..."
    )

    if search_keyword:
        displayed_tasks = search_tasks(search_keyword)
    else:
        displayed_tasks = tasks.copy()

    # FILTERS
    col1, col2 = st.columns(2)

    with col1:
        priority_filter = st.selectbox(
            "Filter by priority",
            ["All", "High", "Medium", "Low"]
        )

    with col2:
        status_filter = st.selectbox(
            "Filter by status",
            ["All", "Pending", "Completed", "Overdue"]
        )

    # SORTING
    sort_option = st.selectbox(
        "Sort tasks",
        ["Default", "Deadline (Earliest)", "Priority (High to Low)"]
    )

    if priority_filter != "All":
        displayed_tasks = [
            task for task in displayed_tasks
            if task["priority"] == priority_filter
        ]

    today = date.today()

    if status_filter == "Pending":
        displayed_tasks = [
            task for task in displayed_tasks
            if not task["completed"]
        ]

    elif status_filter == "Completed":
        displayed_tasks = [
            task for task in displayed_tasks
            if task["completed"]
        ]

    elif status_filter == "Overdue":
        displayed_tasks = [
            task for task in displayed_tasks
            if not task["completed"]
            and task.get("deadline")
            and (
                task["deadline"]
                if isinstance(task["deadline"], date)
                else date.fromisoformat(str(task["deadline"]))
            ) < today
        ]

    if sort_option == "Deadline (Earliest)":
        displayed_tasks.sort(
            key=lambda task: str(task.get("deadline") or "9999-12-31")
        )

    elif sort_option == "Priority (High to Low)":
        priority_order = {
            "High": 1,
            "Medium": 2,
            "Low": 3
        }

        displayed_tasks.sort(
            key=lambda task: priority_order.get(
                task["priority"], 4
            )
        )

    st.caption(f"Showing {len(displayed_tasks)} task(s)")

    # DISPLAY TASKS
    for task in displayed_tasks:

        task_id = task["id"]

        with st.container(border=True):

            col1, col2 = st.columns([4, 1])

            with col1:
                st.write(f"**{task['title']}**")

                deadline = task.get("deadline")

                if isinstance(deadline, str):
                    try:
                        deadline = date.fromisoformat(deadline)
                    except ValueError:
                        deadline = None

                deadline_text = (
                    deadline.strftime("%d %b %Y")
                    if deadline else "Not set"
                )

                st.caption(
                    f"Priority: {task['priority']} | "
                    f"Deadline: {deadline_text}"
                )

                if (
                    not task["completed"]
                    and deadline
                    and deadline < today
                ):
                    st.error("⚠️ Overdue")

                if task["completed"]:
                    st.success("Completed")
                else:
                    st.warning("Pending")

            with col2:
                if task["priority"] == "High":
                    st.error("HIGH")
                elif task["priority"] == "Medium":
                    st.warning("MEDIUM")
                else:
                    st.success("LOW")

            # EDIT TASK
            with st.expander("✏️ Edit Task"):

                with st.form(key=f"edit_task_{task_id}"):

                    new_title = st.text_input(
                        "Task title",
                        value=task["title"]
                    )

                    new_priority = st.selectbox(
                        "Priority",
                        ["High", "Medium", "Low"],
                        index=["High", "Medium", "Low"].index(
                            task["priority"]
                        )
                    )

                    deadline_enabled = st.checkbox(
                        "Set a deadline",
                        value=deadline is not None
                    )

                    if deadline_enabled:
                        new_deadline = st.date_input(
                            "Deadline",
                            value=deadline or today
                        )
                    else:
                         new_deadline = None

                    new_completed = st.checkbox(
                        "Completed",
                        value=task["completed"]
                    )

                    submitted = st.form_submit_button(
                        "Save Changes"
                    )

                    if submitted:
                        if not new_title.strip():
                            st.error("Task title cannot be empty.")

                        else:
                            success = update_task(
                                task_id,
                                new_title.strip(),
                                new_priority,
                                new_deadline,
                                new_completed
                            )

                            if success:
                                st.success("Task updated!")
                                st.session_state.tasks = load_tasks()
                                st.rerun()
                            else:
                                st.error("Task could not be updated.")

            # DELETE TASK
            if st.button(
                "🗑️ Delete Task",
                key=f"delete_task_{task_id}"
            ):

                success = delete_task(task_id)

                if success:
                    st.session_state.tasks = load_tasks()
                    st.success("Task deleted!")
                    st.rerun()
                else:
                    st.error("Task could not be deleted.")

    if not displayed_tasks:
        st.info("No tasks match your filters.")

    # CLEAR COMPLETED TASKS
    if st.button("🧹 Clear Completed Tasks"):

        completed_ids = [
            task["id"] for task in tasks
            if task["completed"]
        ]

        for task_id in completed_ids:
            delete_task(task_id)

        st.session_state.tasks = load_tasks()
        st.success("Completed tasks cleared!")
        st.rerun()

st.divider()


# --------------------------------------------------
# SARVAM AI SMART PLANNER
# --------------------------------------------------

st.header("🧠 AI Smart Planner")
st.write(
    "Tell Sarvam 105B what you need to accomplish. "
    "It will create a personalized action plan."
)

user_tasks = st.text_area(
    "Describe your tasks:",
    placeholder=(
        "Example:\n"
        "I have an electronics exam tomorrow.\n"
        "I also have an assignment and presentation.\n"
        "Help me organize everything."
    ),
    height=150,
)

if st.button("✨ Generate AI Plan", type="primary"):
    if not user_tasks.strip():
        st.warning("Please describe your tasks first.")
    elif client is None:
        st.error("Sarvam API key not found. Please check your .env file.")
    else:
        try:
            with st.spinner("TaskPilot AI is thinking..."):
                response = client.chat.completions_v2(
                    model="sarvam-105b",
                    messages=[
                        {
                            "role": "system",
                            "content": """
You are TaskPilot AI, an intelligent productivity and task execution assistant.

Your job is to help people stop procrastinating.

1. Understand their tasks.
2. Identify important tasks.
3. Prioritize their work.
4. Break large tasks into smaller steps.
5. Estimate reasonable completion times.
6. Create a practical daily schedule.
7. Suggest the first action to take.

Use this response structure:

## Your Task Overview
## Priority List
## Action Plan
## Suggested Daily Schedule
## First Step

Keep your response simple, practical and encouraging.
Never invent deadlines the user did not provide.
""",
                        },
                        {
                            "role": "user",
                            "content": user_tasks,
                        },
                    ],
                )

                st.session_state.plan = response.choices[0].message.content

        except Exception as error:
            st.error(f"Sarvam API error: {error}")

if st.session_state.plan:
    st.divider()
    st.subheader("📌 Your Personalized AI Plan")
    st.markdown(st.session_state.plan)

    st.download_button(
        "⬇️ Download My Plan",
        data=st.session_state.plan,
        file_name="taskpilot_plan.md",
        mime="text/markdown",
    )


# --------------------------------------------------
# AI TASK EXECUTION ASSISTANT
# --------------------------------------------------

st.divider()
st.header("⚡ AI Task Execution Assistant")
st.write(
    "Don't just plan your work. Let TaskPilot help you create the actual output."
)

task_type = st.selectbox(
    "What would you like TaskPilot to create?",
    [
        "Assignment Assistant",
        "Presentation Maker",
        "Study Assistant",
        "Email Writer",
        "Project Assistant",
        "General Task Assistant",
    ],
)

execution_task = st.text_area(
    "Describe what you need help completing:",
    placeholder=(
        "Example: Create a presentation about "
        "Digital Electronics with 10 slides."
    ),
    height=120,
    key="execution_task_input",
)

extra_instructions = st.text_input(
    "Additional instructions (optional)",
    placeholder="Example: Explain everything in simple English.",
)

if st.button("🚀 Execute My Task", type="primary"):
    if not execution_task.strip():
        st.warning("Please describe your task first.")
    elif client is None:
        st.error("Sarvam API key not found. Please check your .env file.")
    else:
        try:
            with st.spinner("TaskPilot is working on your task..."):
                system_prompt = """
You are TaskPilot AI, an intelligent task execution assistant.

Your goal is to help users produce useful work, not simply give generic advice.

Follow these rules:
1. Understand the user's requested output.
2. Create a complete and useful first draft.
3. Organize the output with clear headings.
4. Use simple language where appropriate.
5. Avoid unnecessary explanations.
6. Do not invent facts, references or sources.
7. If important information is missing, clearly identify assumptions.

Task-specific instructions:

ASSIGNMENT ASSISTANT:
Create a structured assignment with an introduction, main sections,
explanations and conclusion.

PRESENTATION MAKER:
Create a slide-by-slide presentation.
Include slide titles, bullet points and speaker notes.

STUDY ASSISTANT:
Explain the topic from the basics.
Include examples, key concepts and a short revision summary.

EMAIL WRITER:
Create a clear, professional email with a subject and complete email body.

PROJECT ASSISTANT:
Create a project outline with objectives, features,
implementation steps and expected results.

GENERAL TASK ASSISTANT:
Produce the most useful output for the user's request.

Return a polished, ready-to-edit result.
"""

                user_message = (
                    f"Task category: {task_type}\n\n"
                    f"Task description: {execution_task}\n\n"
                    "Additional instructions: "
                    f"{extra_instructions.strip() if extra_instructions.strip() else 'None'}"
                )

                response = client.chat.completions_v2(
                    model="sarvam-105b",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                )

                st.session_state.execution_output = (
                    response.choices[0].message.content
                )

        except Exception as error:
            st.error(f"Task execution error: {error}")

if st.session_state.execution_output:
    st.divider()
    st.subheader("📄 Your Generated Work")
    st.markdown(st.session_state.execution_output)

    st.download_button(
        label="⬇️ Download Generated Work",
        data=st.session_state.execution_output,
        file_name="taskpilot_generated_work.md",
        mime="text/markdown",
    )

    st.success("Task execution completed successfully!")


# --------------------------------------------------
# PHASE 4: VOICE INPUT
# --------------------------------------------------

st.divider()
st.header("🎙️ Voice Input Assistant")
st.write("Speak in your preferred language and convert your voice into text.")

language_options = {
    "Auto-detect": "unknown",
    "English": "en-IN",
    "Tamil": "ta-IN",
    "Telugu": "te-IN",
    "Hindi": "hi-IN",
}

selected_language = st.selectbox(
    "Choose your speaking language",
    list(language_options.keys()),
)

audio_file = st.audio_input(
    "Click here to record your voice (maximum 30 seconds)"
)

if audio_file:
    st.audio(audio_file)

    if st.button("Convert Voice to Text 🎯"):
        if client is None:
            st.error("Sarvam API key not found. Please check your .env file.")
        else:
            try:
                with st.spinner("Sarvam Saaras is transcribing your voice..."):
                    transcription_response = client.speech_to_text.transcribe(
                        file=audio_file,
                        model="saaras:v4",
                        mode="codemix",
                        language_code=language_options[selected_language],
                    )

                    st.session_state.voice_transcript = (
                        transcription_response.transcript
                    )

                st.success("Voice successfully converted into text!")

            except Exception as error:
                st.error(f"Voice transcription failed: {error}")

if st.session_state.voice_transcript:
    st.subheader("Your Voice Transcript")

    st.text_area(
        "Converted text — copy this into the AI Task Execution Assistant:",
        value=st.session_state.voice_transcript,
        height=120,
    )

    st.info(
        "Copy the transcript above and paste it into the task description box."
    )


# --------------------------------------------------
# PHASE 5: VOICE OUTPUT
# --------------------------------------------------

st.divider()
st.header("🔊 TaskPilot AI Voice Assistant")
st.write("Listen to your AI-generated answers using Sarvam Bulbul.")

generated_text = st.session_state.execution_output

if generated_text:
    st.write("Your generated answer is ready to be converted into speech.")

    if len(generated_text) > 2500:
        st.warning(
            "Your answer is longer than 2,500 characters. "
            "Only the first 2,500 characters will be spoken."
        )

    if st.button("🔊 Speak My AI Answer"):
        if client is None:
            st.error("Sarvam API key not found. Please check your .env file.")
        else:
            try:
                with st.spinner("Bulbul is generating your voice..."):
                    speech_response = client.text_to_speech.convert(
                        text=generated_text[:2500],
                        model="bulbul:v4-flash",
                        speaker="simran_en_customer",
                        language_code="en-IN",
                    )

                    audio_bytes = base64.b64decode(
                        speech_response.audios[0]
                    )

                st.success("Your voice output is ready!")
                st.audio(audio_bytes, format="audio/wav")

                st.download_button(
                    label="⬇️ Download Voice Output",
                    data=audio_bytes,
                    file_name="taskpilot_voice.wav",
                    mime="audio/wav",
                )

            except Exception as error:
                st.error(f"Voice generation failed: {error}")
else:
    st.info(
        "First generate an answer in the AI Task Execution Assistant. "
        "Then return here to listen to it."
    )


# --------------------------------------------------
# PHASE 6: FOCUS MODE
# --------------------------------------------------

st.divider()
st.header("⏳ Focus Mode")
st.write("Choose one task and concentrate on it without distractions.")

focus_minutes = st.selectbox(
    "Choose your focus duration",
    [5, 15, 25, 30, 45, 60],
    index=2,
)

if st.button("▶️ Start Focus Session"):
    st.session_state.focus_duration_seconds = focus_minutes * 60
    st.session_state.focus_end_time = (
        time.time() + st.session_state.focus_duration_seconds
    )

if st.button("⏹️ Stop Focus Session"):
    st.session_state.focus_end_time = None


@st.fragment(run_every="1s")
def focus_timer():
    end_time = st.session_state.focus_end_time

    if end_time is None:
        st.info("Your focus session has not started.")
        return

    duration = st.session_state.focus_duration_seconds
    remaining = max(0, int(end_time - time.time()))
    minutes, seconds = divmod(remaining, 60)

    st.subheader("Your Focus Timer")
    st.metric("Time Remaining", f"{minutes:02d}:{seconds:02d}")

    if remaining > 0:
        st.progress(remaining / duration if duration else 0)
    else:
        st.success("🎉 Focus session completed!")
        st.balloons()
        st.session_state.focus_end_time = None


focus_timer()


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption("TaskPilot AI v0.2 | Powered by Sarvam AI")
