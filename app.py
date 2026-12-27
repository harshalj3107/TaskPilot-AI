
import os
import base64
import time
import json
from datetime import date, datetime

import streamlit as st
from dotenv import load_dotenv
from sarvamai import SarvamAI

from scheduler import (
    generate_schedule,
    format_schedule,
)

from supabase import create_client
from database import (
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY,
    validate_supabase_config,
    initialize_database,
    load_tasks,
    add_task,
    update_task,
    delete_task,
    search_tasks,
    get_scheduling_preferences,
    update_scheduling_preference,
    update_all_scheduling_preferences,
    reset_scheduling_preferences,
)

APP_URL = "https://taskpilot-ai-3107.streamlit.app"

st.set_page_config(
    page_title="TaskPilot AI",
    page_icon="🚀",
    layout="wide",
)

# --------------------------------------------------
# SUPABASE AUTHENTICATION
# --------------------------------------------------

def save_auth_session(auth_session):
    """Save the authenticated user's tokens in this Streamlit session."""
    if auth_session is None:
        return

    st.session_state["supabase_access_token"] = (
        auth_session.access_token
    )
    st.session_state["supabase_refresh_token"] = (
        auth_session.refresh_token
    )


def clear_auth_session():
    """Clear authentication and user-specific application state."""
    keys_to_clear = [
        "supabase_access_token",
        "supabase_refresh_token",
        "tasks",
        "plan",
        "execution_output",
        "voice_transcript",
        "schedule_result",
        "ai_duration_estimates",
    ]

    for key in keys_to_clear:
        st.session_state.pop(key, None)


def show_auth_page():
    """Display login and registration forms."""
    st.title("TaskPilot-AI")
    st.subheader("Your personal productivity workspace")
    st.write("Sign in or create an account to continue.")

    login_tab, signup_tab = st.tabs(["Login", "Register"])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address", key="login_email")
            password = st.text_input(
                "Password",
                type="password",
                key="login_password",
            )
            login_clicked = st.form_submit_button(
                "Login",
                use_container_width=True,
            )

        if login_clicked:
            if not email.strip() or not password:
                st.error("Enter your email and password.")
            else:
                try:
                    response = auth_client.auth.sign_up({
                        "email": new_email.strip(),
                        "password": new_password,
                        "options": {
                            "email_redirect_to": APP_URL,
                        },
                    })

                    if response.session:
                        save_auth_session(response.session)
                        st.success("Account created successfully.")
                        st.rerun()
                    else:
                        st.success(
                            "Account created. Check your email for the "
                            "confirmation link, then return here to log in."
                        )

                except Exception:
                    st.error(
                        "Login failed. Check your email and password "
                        "and try again."
                    )

    with signup_tab:
        with st.form("signup_form"):
            new_email = st.text_input(
                "Email address",
                key="signup_email",
            )
            new_password = st.text_input(
                "Password",
                type="password",
                key="signup_password",
            )
            confirm_password = st.text_input(
                "Confirm password",
                type="password",
                key="signup_confirm_password",
            )
            signup_clicked = st.form_submit_button(
                "Create account",
                use_container_width=True,
            )

        if signup_clicked:
            if not new_email.strip():
                st.error("Enter an email address.")
            elif len(new_password) < 8:
                st.error("Use a password with at least 8 characters.")
            elif new_password != confirm_password:
                st.error("The passwords do not match.")
            else:
                try:
                    response = auth_client.auth.sign_up({
                        "email": new_email.strip(),
                        "password": new_password,
                    })

                    if response.session:
                        save_auth_session(response.session)
                        st.success("Account created successfully.")
                        st.rerun()
                    else:
                        st.success(
                            "Account created. Check your email for the "
                            "confirmation link, then return here to log in."
                        )

                except Exception:
                    st.error(
                        "Registration failed. The email may already "
                        "be registered, or the password may be invalid."
                    )


# Validate configuration and create a client for this Streamlit session.
validate_supabase_config()

auth_client = create_client(
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY,
)

authenticated_user = None

access_token = st.session_state.get("supabase_access_token")
refresh_token = st.session_state.get("supabase_refresh_token")

if access_token and refresh_token:
    try:
        auth_client.auth.set_session(
            access_token,
            refresh_token,
        )

        user_response = auth_client.auth.get_user()
        authenticated_user = user_response.user

        # Store tokens again in case the SDK refreshed the session.
        current_session = auth_client.auth.get_session()

        if current_session:
            save_auth_session(current_session)

    except Exception:
        clear_auth_session()
        authenticated_user = None


# Stop here unless the user has authenticated.
if authenticated_user is None:
    show_auth_page()
    st.stop()


# The UUID comes from Supabase Auth, not from a user-entered value.
supabase_client = auth_client
user_id = str(authenticated_user.id)
user_email = authenticated_user.email or ""

# Only initialize and load data after authentication.
initialize_database(supabase_client, user_id)

if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks(
        supabase_client,
        user_id,
    )


# --------------------------------------------------
# CONFIGURATION AND INITIALIZATION
# --------------------------------------------------



# --------------------------------------------------
# PHASE 11.1 - GLOBAL DARK THEME
# --------------------------------------------------

st.markdown("""
<style>

/* MODERN SAAS TYPOGRAPHY - INTER FONT */

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* MODERN SAAS TYPOGRAPHY - INTER FONT */

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* Main application typography */
html,
body,
.stApp {
    font-family: 'Inter', sans-serif;
}

/* Text elements */
.stApp p,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp h5,
.stApp h6,
.stApp label,
.stApp input,
.stApp textarea,
.stApp button,
.stApp [data-testid="stMarkdownContainer"] {
    font-family: 'Inter', sans-serif !important;
}

/* Preserve Streamlit's built-in icons */
.stApp [data-testid="stIconMaterial"] {
    font-family: 'Material Symbols Rounded' !important;
    font-weight: normal !important;
}

/* Heading appearance */
h1, h2, h3, h4, h5, h6 {
    font-weight: 700 !important;
    letter-spacing: -0.5px;
}

/* Headings */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Inter', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: -0.5px;
}

/* Buttons */
button {
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
}

/* Input fields */
input,
textarea {
    font-family: 'Inter', sans-serif !important;
}

/* Main application */
.stApp {
    background: #0B1020;
    color: #E5E7EB;
}

/* Main content */
[data-testid="stMainBlockContainer"] {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

/* Header */
[data-testid="stHeader"] {
    background: rgba(11, 16, 32, 0.9);
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #11182B;
    border-right: 1px solid #263149;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] p {
    color: #E5E7EB;
}

/* Headings */
h1, h2, h3 {
    color: #F8FAFC !important;
    font-weight: 700 !important;
}

/* Normal text */
p, label, span {
    color: #CBD5E1;
}

/* Cards and containers */
[data-testid="stMetric"],
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #151E32;
    border: 1px solid #293650;
    border-radius: 14px;
    padding: 12px;
}

/* Metrics */
[data-testid="stMetricValue"] {
    color: #A78BFA;
    font-weight: 700;
}

[data-testid="stMetricLabel"] {
    color: #94A3B8;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #6366F1, #8B5CF6);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 0.55rem 1rem;
    transition: 0.2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: linear-gradient(135deg, #4F46E5, #7C3AED);
    color: white;
    border: none;
}

/* Input fields */
.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background: #151E32;
    color: #F8FAFC;
    border: 1px solid #35435F;
    border-radius: 9px;
}

/* Select boxes */
[data-testid="stSelectbox"] div[data-baseweb="select"] {
    background: #151E32;
}

/* Dividers */
hr {
    border-color: #293650;
}

/* Expanders */
[data-testid="stExpander"] {
    background: #151E32;
    border: 1px solid #293650;
    border-radius: 12px;
}

/* Success, warning and error messages */
[data-testid="stAlert"] {
    border-radius: 10px;
}

/* Progress bar */
.stProgress > div > div > div {
    background: #8B5CF6;
}

/* Captions */
.stCaption {
    color: #94A3B8;
}

/* Responsive layout */
@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"] {
        padding: 1rem;
    }
}

/* --------------------------------------------------
   STAGE 11.5 - TASK CARD POLISH
-------------------------------------------------- */

/* Compact task cards */
div[class*="st-key-task_card_"] {
    padding: 14px 16px !important;
    margin-bottom: 14px !important;
    border-radius: 14px !important;
}

div[class*="st-key-task_card_"] [data-testid="stVerticalBlock"] {
    gap: 0.65rem;
}

/* Red delete button */
div[class*="st-key-delete_action_"] button {
    background: linear-gradient(135deg, #DC2626, #991B1B) !important;
    color: white !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
}

div[class*="st-key-delete_action_"] button:hover {
    background: #B91C1C !important;
    border: none !important;
    color: white !important;
}

/* Compact status badges */
.task-status {
    display: inline-block;
    padding: 5px 12px;
    border-radius: 20px;
    font-size: 13px;
    font-weight: 600;
    margin: 5px 0 10px 0;
}

.task-status.pending {
    background: rgba(245, 158, 11, 0.15);
    color: #FBBF24;
    border: 1px solid rgba(245, 158, 11, 0.35);
}

.task-status.completed {
    background: rgba(34, 197, 94, 0.15);
    color: #4ADE80;
    border: 1px solid rgba(34, 197, 94, 0.35);
}

.task-status.overdue {
    background: rgba(239, 68, 68, 0.15);
    color: #F87171;
    border: 1px solid rgba(239, 68, 68, 0.35);
}
</style>
""", unsafe_allow_html=True)

# END PHASE 11.1


load_dotenv(override=True)

api_key = os.getenv("SARVAM_API_KEY", "").strip()
client = SarvamAI(api_subscription_key=api_key) if api_key else None



# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def normalize_deadline(value):
    """Convert a deadline into a date object safely."""

    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    try:
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def format_duration(value):
    """Format estimated duration for display."""

    if value is None:
        return "Not specified"

    minutes = int(value)

    if minutes < 60:
        return f"{minutes} minutes"

    hours, remaining_minutes = divmod(minutes, 60)

    if remaining_minutes:
        return f"{hours} hour(s) {remaining_minutes} minutes"

    return f"{hours} hour(s)"


# --------------------------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------------------------


if "plan" not in st.session_state:
    st.session_state.plan = ""

if "schedule_result" not in st.session_state:
    st.session_state.schedule_result = None

if "execution_output" not in st.session_state:
    st.session_state.execution_output = ""

if "voice_transcript" not in st.session_state:
    st.session_state.voice_transcript = ""


if "focus_end_time" not in st.session_state:
    st.session_state.focus_end_time = None

if "focus_duration_seconds" not in st.session_state:
    st.session_state.focus_duration_seconds = 25 * 60

if "task_success_message" not in st.session_state:
    st.session_state.task_success_message = False


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------


# --------------------------------------------------
# PHASE 11.2 - SIDEBAR REDESIGN
# --------------------------------------------------

with st.sidebar:

    # App branding
    st.markdown(
        """
        <div style="padding: 12px 0 18px 0;">
            <h2 style="margin-bottom: 4px;">🚀 TaskPilot AI</h2>
            <p style="color: #94A3B8; font-size: 13px;">
                Your personal productivity assistant
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # Settings section
    st.markdown("### ⚙️ Settings")

    with st.container(border=True):
        st.markdown("**AI Engine**")
        st.write("Sarvam 105B")

        st.markdown("**Application Version**")
        st.write("Version 0.2")

    # API connection status
    st.markdown("### 🔌 Connection Status")

    if client is None:
        st.warning(
            "Sarvam API key not found. "
            "AI and voice features are unavailable."
        )
    else:
        st.success("Sarvam AI is configured.")

    st.divider()

    # Sidebar information
    st.markdown(
        """
        <div style="
            background: #1E293B;
            padding: 15px;
            border-radius: 12px;
            border: 1px solid #334155;
        ">
            <h4 style="margin-top: 0;">🎯 Stay Productive</h4>
            <p style="
                color: #CBD5E1;
                font-size: 13px;
                margin-bottom: 0;
            ">
                Plan your work. Complete your goals.
                Make every day productive.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# END PHASE 11.2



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
# PHASE 9 - TASK DURATION OPTIONS
# --------------------------------------------------

DURATION_OPTIONS = [
    None,
    15,
    30,
    45,
    60,
    90,
    120
]


def duration_label(value):
    if value is None:
        return "Not specified"

    return format_duration(value)



# --------------------------------------------------
# PHASE 11.4 - ADD TASK INTERFACE REDESIGN
# --------------------------------------------------

st.header("➕ Create a New Task")
st.caption("Add a task, set its priority and choose when you want to finish it.")

if st.session_state.task_success_message:
    st.success("✅ Task added successfully!")
    st.session_state.task_success_message = False

with st.container(border=True):

    st.markdown("### 📝 Task Details")
    st.caption("Start by describing what you need to accomplish.")

    with st.form("add_task_form", clear_on_submit=True):

        task_title = st.text_input(
            "Task name",
            placeholder="Example: Complete Digital Electronics assignment",
        )

        st.markdown("#### ⚙️ Task Settings")

        col1, col2 = st.columns(2)

        with col1:
            priority = st.selectbox(
                "Priority",
                ["High", "Medium", "Low"],
            )

        with col2:
            deadline = st.date_input(
                "Deadline",
                value=date.today(),
            )

        estimated_duration = st.selectbox(
            "Estimated duration",
            options=DURATION_OPTIONS,
            format_func=duration_label,
            help="How long do you expect this task to take?",
        )

        st.markdown("---")

        submitted = st.form_submit_button(
            "➕ Create Task",
            type="primary",
            use_container_width=True,
        )

        if submitted:

            if not task_title.strip():

                st.warning("Please enter a task name.")

            else:

                new_task = {
                    "title": task_title.strip(),
                    "priority": priority,
                    "deadline": deadline,
                    "completed": False,
                    "category": "Other",
                    "estimated_duration": estimated_duration,
                }

                created_task = add_task(
                    supabase_client,
                    user_id,
                    new_task,
                )

                st.session_state.tasks.append(created_task)

                st.session_state[
                    f"task_done_{created_task['id']}"
                ] = False

                st.session_state.task_success_message = True

                st.rerun()

                st.session_state.task_success_message = True

                st.rerun()

st.divider()

# END PHASE 11.4



# --------------------------------------------------
# REFRESH TASKS FROM DATABASE
# --------------------------------------------------

st.session_state.tasks = load_tasks(
    supabase_client,
    user_id,
)


# --------------------------------------------------
# PHASE 11.3 - PRODUCTIVITY DASHBOARD REDESIGN
# --------------------------------------------------

st.header("📊 Productivity Overview")
st.caption("Track your progress and stay on top of your goals.")

# Main dashboard calculations
total_tasks = len(st.session_state.tasks)

completed_tasks = sum(
    bool(task["completed"])
    for task in st.session_state.tasks
)

pending_tasks = total_tasks - completed_tasks

progress = (
    completed_tasks / total_tasks
    if total_tasks
    else 0.0
)

# Main summary cards
c1, c2, c3 = st.columns(3)

with c1:
    with st.container(border=True):
        st.metric("📋 Total Tasks", total_tasks)
        st.caption("All your tasks")

with c2:
    with st.container(border=True):
        st.metric("✅ Completed", completed_tasks)
        st.caption("Tasks finished")

with c3:
    with st.container(border=True):
        st.metric("⏳ Pending", pending_tasks)
        st.caption("Tasks remaining")

# Productivity progress
st.write("")
with st.container(border=True):
    st.subheader("🎯 Overall Productivity")

    progress_col1, progress_col2 = st.columns([3, 1])

    with progress_col1:
        st.progress(progress)

    with progress_col2:
        st.markdown(
            f"### {int(progress * 100)}%"
        )

    st.caption(
        f"You have completed {completed_tasks} "
        f"out of {total_tasks} tasks."
    )

st.divider()


# --------------------------------------------------
# TASK STATISTICS
# --------------------------------------------------

st.subheader("📈 Task Statistics")
st.caption("A closer look at your workload.")

today = date.today()

high_priority_tasks = sum(
    1 for task in st.session_state.tasks
    if task["priority"] == "High"
    and not task["completed"]
)

overdue_tasks = sum(
    1 for task in st.session_state.tasks
    if not task["completed"]
    and normalize_deadline(task.get("deadline"))
    and normalize_deadline(task.get("deadline")) < today
)

due_today_tasks = sum(
    1 for task in st.session_state.tasks
    if not task["completed"]
    and normalize_deadline(task.get("deadline")) == today
)

completion_rate = (
    f"{(completed_tasks / total_tasks * 100):.1f}%"
    if total_tasks > 0
    else "0%"
)

# First statistics row
stat1, stat2, stat3 = st.columns(3)

with stat1:
    with st.container(border=True):
        st.metric("🔴 High Priority", high_priority_tasks)
        st.caption("Important pending tasks")

with stat2:
    with st.container(border=True):
        st.metric("⚠️ Overdue", overdue_tasks)
        st.caption("Past their deadline")

with stat3:
    with st.container(border=True):
        st.metric("📅 Due Today", due_today_tasks)
        st.caption("Tasks due today")

# Second statistics row
stat4, stat5, stat6 = st.columns(3)

with stat4:
    with st.container(border=True):
        st.metric("✅ Completed", completed_tasks)
        st.caption("Successfully finished")

with stat5:
    with st.container(border=True):
        st.metric("📝 Pending", pending_tasks)
        st.caption("Still to be completed")

with stat6:
    with st.container(border=True):
        st.metric("📊 Completion Rate", completion_rate)
        st.caption("Overall task completion")

st.divider()

# END PHASE 11.3




# --------------------------------------------------
# STAGE 11.5 - TASK MANAGEMENT REDESIGN
# --------------------------------------------------

st.header("📋 My Tasks")

tasks = st.session_state.tasks

# --------------------------------------------------
# EMPTY STATE
# --------------------------------------------------

if not tasks:

    st.info(
        "You haven't added any tasks yet. "
        "Add your first task above!"
    )

else:

    # --------------------------------------------------
    # SEARCH
    # --------------------------------------------------

    st.markdown("### 🔍 Find Your Tasks")

    search_keyword = st.text_input(
        "Search tasks",
        placeholder="Search by task title...",
        label_visibility="collapsed",
        key="task_search_input"
    )

    if search_keyword:
        displayed_tasks = search_tasks(
            supabase_client,
            user_id,
            search_keyword,
        )
    else:
        displayed_tasks = tasks.copy()

    # --------------------------------------------------
    # FILTERS
    # --------------------------------------------------

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:

        priority_filter = st.selectbox(
            "🎯 Priority",
            ["All", "High", "Medium", "Low"],
            key="task_priority_filter"
        )

    with filter_col2:

        status_filter = st.selectbox(
            "📌 Status",
            ["All", "Pending", "Completed", "Overdue"],
            key="task_status_filter"
        )

    # --------------------------------------------------
    # SORTING
    # --------------------------------------------------

    sort_option = st.selectbox(
        "↕️ Sort tasks",
        [
            "Default",
            "Deadline (Earliest)",
            "Priority (High to Low)"
        ],
        key="task_sort_option"
    )

    # --------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------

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
            and normalize_deadline(
                task.get("deadline")
            )
            and normalize_deadline(
                task.get("deadline")
            ) < today
        ]

    # --------------------------------------------------
    # SORT TASKS
    # --------------------------------------------------

    if sort_option == "Deadline (Earliest)":

        displayed_tasks.sort(
            key=lambda task: (
                normalize_deadline(
                    task.get("deadline")
                ) or date.max
            )
        )

    elif sort_option == "Priority (High to Low)":

        priority_order = {
            "High": 1,
            "Medium": 2,
            "Low": 3
        }

        displayed_tasks.sort(
            key=lambda task: priority_order.get(
                task["priority"],
                4
            )
        )

    # --------------------------------------------------
    # TASK SUMMARY
    # --------------------------------------------------

    total_tasks = len(tasks)

    completed_tasks = sum(
        1 for task in tasks
        if task["completed"]
    )

    pending_tasks = total_tasks - completed_tasks

    metric1, metric2, metric3 = st.columns(3)

    with metric1:
        st.metric("Total Tasks", total_tasks)

    with metric2:
        st.metric("Completed", completed_tasks)

    with metric3:
        st.metric("Pending", pending_tasks)

    st.divider()

    st.caption(
        f"Showing {len(displayed_tasks)} task(s)"
    )

    # --------------------------------------------------
    # TASK CARDS
    # --------------------------------------------------

    for task in displayed_tasks:

        task_id = task["id"]

        deadline = normalize_deadline(
            task.get("deadline")
        )

        deadline_text = (
            deadline.strftime("%d %b %Y")
            if deadline
            else "Not set"
        )

        estimated_duration = task.get(
            "estimated_duration"
        )

        duration_text = format_duration(
            estimated_duration
        )

        is_overdue = (
            not task["completed"]
            and deadline is not None
            and deadline < today
        )

        priority_styles = {
            "High": ("🔴", "HIGH"),
            "Medium": ("🟠", "MEDIUM"),
            "Low": ("🟢", "LOW")
        }

        priority_icon, priority_label = (
            priority_styles.get(
                task["priority"],
                ("⚪", task["priority"].upper())
            )
        )

        with st.container(
            border=True,
            key=f"task_card_{task_id}"
        ):

            # --------------------------------------------------
            # CARD HEADER
            # --------------------------------------------------

            title_col, priority_col = st.columns(
                [4, 1]
            )

            with title_col:

                st.markdown(
                    f"### {task['title']}"
                )

            with priority_col:

                st.markdown(
                    f"**{priority_icon} {priority_label}**"
                )

            # --------------------------------------------------
            # TASK INFORMATION
            # --------------------------------------------------

            info_col1, info_col2 = st.columns(2)

            with info_col1:

                st.caption(
                    f"📅 Deadline: {deadline_text}"
                )

            with info_col2:

                st.caption(
                    f"⏱️ Duration: {duration_text}"
                )

            # --------------------------------------------------
            # TASK STATUS
            # --------------------------------------------------

            if task["completed"]:

                status_class = "completed"
                status_label = "✓ Completed"

            elif is_overdue:

                status_class = "overdue"
                status_label = "⚠ Overdue"

            else:

                status_class = "pending"
                status_label = "● Pending"

            st.markdown(
                f'<span class="task-status {status_class}">'
                f'{status_label}'
                '</span>',
                unsafe_allow_html=True
            )

            # --------------------------------------------------
            # EDIT TASK
            # --------------------------------------------------

            with st.expander("✏️ Edit Task"):

                with st.form(
                    key=f"edit_task_{task_id}"
                ):

                    new_title = st.text_input(
                        "Task title",
                        value=task["title"]
                    )

                    priority_options = [
                        "High",
                        "Medium",
                        "Low"
                    ]

                    new_priority = st.selectbox(
                        "Priority",
                        priority_options,
                        index=priority_options.index(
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

                    # Preserve custom duration options.

                    duration_options = list(
                        DURATION_OPTIONS
                    )

                    current_duration = task.get(
                        "estimated_duration"
                    )

                    if (
                        current_duration is not None
                        and current_duration not in duration_options
                    ):

                        duration_options.append(
                            current_duration
                        )

                        duration_options = [
                            None
                        ] + sorted(
                            value for value in duration_options
                            if value is not None
                        )

                    new_estimated_duration = st.selectbox(
                        "Estimated duration",
                        options=duration_options,
                        index=duration_options.index(
                            current_duration
                        ),
                        format_func=duration_label,
                        help=(
                            "Expected time required "
                            "to complete this task."
                        )
                    )

                    new_completed = st.checkbox(
                        "Completed",
                        value=task["completed"]
                    )

                    submitted = st.form_submit_button(
                        "💾 Save Changes",
                        use_container_width=True
                    )

                    if submitted:

                        if not new_title.strip():

                            st.error(
                                "Task title cannot be empty."
                            )

                        else :
                            success = update_task(
                                client=supabase_client,
                                user_id=user_id,
                                task_id=task_id,
                                title=new_title.strip(),
                                priority=new_priority,
                                deadline=new_deadline,
                                completed=new_completed,
                                category=task.get("category", "Other"),
                                estimated_duration=new_estimated_duration,
                            )

                            if success:

                                st.session_state.tasks = (
                                    load_tasks()
                                )

                                st.success(
                                    "Task updated successfully!"
                                )

                                st.rerun()

                            else:

                                st.error(
                                    "Task could not be updated."
                                )

            # --------------------------------------------------
            # DELETE TASK
            # --------------------------------------------------

            with st.container(
                key=f"delete_action_{task_id}"
            ):

                if st.button(
                    "🗑️ Delete Task",
                    key=f"delete_task_{task_id}",
                    use_container_width=True
                ):

                    success = delete_task(
                        supabase_client,
                        user_id,
                        task_id,
                    )

                    if success:

                        st.session_state.tasks = load_tasks(
                            supabase_client,
                            user_id,
                        )

                        st.success(
                            "Task deleted successfully!"
                        )

                        st.rerun()

                    else:

                        st.error(
                            "Task could not be deleted."
                        )

    # --------------------------------------------------
    # NO MATCHING TASKS
    # --------------------------------------------------

    if not displayed_tasks:

        st.info(
            "No tasks match your search or filters."
        )

    # --------------------------------------------------
    # CLEAR COMPLETED TASKS
    # --------------------------------------------------

    completed_ids = [
        task["id"]
        for task in tasks
        if task["completed"]
    ]

    if completed_ids:

        st.divider()

        if st.button(
            "🧹 Clear Completed Tasks",
            use_container_width=True
        ):

            failed_deletions = []

            for completed_id in completed_ids:
                deleted = delete_task(
                    supabase_client,
                    user_id,
                    completed_id,
                )

                if not deleted:
                    failed_deletions.append(completed_id)

            st.session_state.tasks = load_tasks(
                supabase_client,
                user_id,
            )

            if failed_deletions:
                st.warning(
                    f"{len(failed_deletions)} task(s) could not be deleted."
                )
            else:
                st.success("Completed tasks cleared!")

            st.rerun()
            st.success(
                "Completed tasks cleared!"
            )

            st.rerun()



# --------------------------------------------------
# PHASE 9.2:
# AI-POWERED DETERMINISTIC SMART PLANNER
# --------------------------------------------------

st.header("🧠 AI Smart Planner")

st.write(
    "TaskPilot AI estimates missing task durations and "
    "uses your saved availability to generate a validated schedule."
)

user_tasks = st.text_area(
    "Additional instructions (optional):",
    placeholder=(
        "Example:\n"
        "I have an electronics exam tomorrow.\n"
        "Help me organize my study time."
    ),
    height=120,
    key="planner_additional_instructions",
)


if st.button(
    "✨ Generate AI Schedule",
    type="primary"
):

    saved_tasks = load_tasks(
        supabase_client,
        user_id,
    )

    pending_tasks = [
        task for task in saved_tasks
        if not task["completed"]
    ]

    if not pending_tasks and not user_tasks.strip():

        st.warning(
            "Add a task or enter additional instructions "
            "before generating your plan."
        )

    elif client is None:

        st.error(
            "Sarvam API key not found. "
            "Please check your .env file."
        )

    else:

        try:

            with st.spinner(
                "TaskPilot AI is analyzing tasks and generating your schedule..."
            ):

                today = date.today()

                # ------------------------------------------
                # STEP 1: LOAD SCHEDULING PREFERENCES
                # ------------------------------------------

                scheduling_preferences = get_scheduling_preferences(
                    supabase_client,
                    user_id,
                ) 

                if not scheduling_preferences:

                    raise ValueError(
                        "No scheduling preferences found. "
                        "Please configure your working days first."
                    )

                # ------------------------------------------
                # STEP 2: IDENTIFY MISSING DURATIONS
                # ------------------------------------------

                tasks_needing_estimates = [
                    {
                        "id": task["id"],
                        "title": task["title"],
                        "priority": task["priority"],
                        "deadline": str(task.get("deadline") or "Not set"),
                        "category": task.get("category", "Other"),
                    }
                    for task in pending_tasks
                    if task.get("estimated_duration") is None
                ]

                duration_estimates = {}

                # ------------------------------------------
                # STEP 3: ASK SARVAM AI FOR MISSING DURATIONS
                # ------------------------------------------

                if tasks_needing_estimates:

                    estimation_prompt = f"""
You are TaskPilot AI's task duration estimation engine.

Estimate realistic completion durations for the following tasks.

TODAY:
{today.isoformat()}

TASKS:
{json.dumps(tasks_needing_estimates, indent=2)}

RULES:

1. Estimate duration in whole minutes.
2. Return one estimate for every supplied task ID.
3. Never modify task IDs.
4. Never invent additional tasks.
5. Estimates must be greater than zero.
6. Consider task title, category and priority.
7. Use realistic estimates rather than unnecessarily long durations.
8. These are estimates, not actual completion guarantees.
9. Return JSON only.

REQUIRED JSON FORMAT:

{{
    "duration_estimates": {{
        "1": 30,
        "2": 60
    }}
}}
"""

                    estimation_response = client.chat.completions_v2(
                        model="sarvam-105b",
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are a precise task duration "
                                    "estimation engine. Return valid JSON only."
                                ),
                            },
                            {
                                "role": "user",
                                "content": estimation_prompt,
                            },
                        ],
                    )

                    raw_response = (
                        estimation_response.choices[0]
                        .message.content
                    )

                    # Extract JSON safely if the model
                    # includes surrounding formatting.

                    json_start = raw_response.find("{")
                    json_end = raw_response.rfind("}") + 1

                    if json_start < 0 or json_end <= json_start:

                        raise ValueError(
                            "Sarvam AI did not return valid JSON "
                            "for duration estimation."
                        )

                    estimation_data = json.loads(
                        raw_response[json_start:json_end]
                    )

                    returned_estimates = estimation_data.get(
                        "duration_estimates",
                        {}
                    )

                    allowed_ids = {
                        task["id"]
                        for task in pending_tasks
                        if task.get("estimated_duration") is None
                    }

                    for task_id, duration in returned_estimates.items():

                        try:
                            numeric_id = int(task_id)
                            numeric_duration = int(duration)
                        except (ValueError, TypeError):

                            continue

                        if (
                            numeric_id in allowed_ids
                            and numeric_duration > 0
                        ):

                            duration_estimates[numeric_id] = (
                                numeric_duration
                            )
                
                # ------------------------------------------
                # STEP 3.1: PERSIST AI DURATION ESTIMATES
                # ------------------------------------------

                if duration_estimates:

                    updated_tasks = {
                        task["id"]: task
                        for task in pending_tasks
                    }

                    for task_id, duration in duration_estimates.items():

                        task = updated_tasks.get(task_id)

                        if task is None:
                            continue

                        saved = update_task(
                            client=supabase_client,
                            user_id=user_id,
                            task_id=task_id,
                            title=task["title"],
                            priority=task["priority"],
                            deadline=task.get("deadline"),
                            completed=task["completed"],
                            category=task.get("category", "Other"),
                            estimated_duration=duration,
                        )

                        if not saved:
                            raise RuntimeError(
                                f"Could not persist duration "
                                f"for task {task_id}."
                            )

                    # Reload tasks from Supabase so the scheduler
                    # receives the newly persisted estimates.

                    reloaded_tasks = load_tasks(
                        supabase_client,
                        user_id,
                    )

                    st.session_state.tasks = reloaded_tasks

                    pending_tasks = [
                        task
                        for task in reloaded_tasks
                        if not task["completed"]
                    ]
            

                # ------------------------------------------
                # STEP 4: GENERATE DETERMINISTIC SCHEDULE
                # ------------------------------------------

                schedule_result = generate_schedule(
                    tasks=pending_tasks,
                    preferences=scheduling_preferences,
                    start_date=today,
                    max_days=60,
                    duration_estimates=duration_estimates,
                )

                # ------------------------------------------
                # STEP 5: FORMAT SCHEDULE
                # ------------------------------------------

                formatted_schedule = format_schedule(
                    schedule_result
                )

                # ------------------------------------------
                # STEP 6: SAVE RESULTS IN SESSION STATE
                # ------------------------------------------

                st.session_state.schedule_result = schedule_result

                st.session_state.plan = formatted_schedule

                st.session_state.ai_duration_estimates = (
                    duration_estimates
                )

                st.session_state.ai_plan_date = today.isoformat()

        except Exception as error:

            st.error(
                f"TaskPilot AI Planner error: {error}"
            )


# --------------------------------------------------
# DISPLAY GENERATED SCHEDULE
# --------------------------------------------------

if st.session_state.schedule_result:

    result = st.session_state.schedule_result

    st.divider()

    st.subheader("📅 Your Deterministic AI Schedule")

    summary = result["summary"]

    # ----------------------------------------------
    # SCHEDULE SUMMARY
    # ----------------------------------------------

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Pending Tasks",
        summary["total_pending"]
    )

    col2.metric(
        "Scheduled Tasks",
        summary["scheduled_count"]
    )

    col3.metric(
        "Unscheduled Tasks",
        summary["unscheduled_count"]
    )

    total_minutes = summary["total_scheduled_minutes"]

    st.metric(
        "Total Scheduled Work",
        format_duration(total_minutes)
    )

    # ----------------------------------------------
    # AI DURATION ESTIMATES
    # ----------------------------------------------

    estimates = st.session_state.get(
        "ai_duration_estimates",
        {}
    )

    if estimates:

        st.subheader("🤖 AI Duration Estimates")

        for task in st.session_state.tasks:
            if task["completed"]:
                continue

            task_id = task["id"]

            if task_id in estimates:
                st.write(
                    f"**{task['title']}** — "
                    f"{format_duration(estimates[task_id])} "
                    "(AI estimate)"
                )   


    # ----------------------------------------------
    # ACTUAL SCHEDULE
    # ----------------------------------------------

    st.subheader("🗓️ Scheduled Tasks")

    if result["schedule"]:

        for item in result["schedule"]:

            with st.container(border=True):

                st.write(f"**{item['title']}**")

                st.write(
                    f"📅 Date: {item['date']}"
                )

                st.write(
                    f"⏰ Time: {item['start']} - {item['end']}"
                )

                st.write(
                    f"⌛ Duration: {item['duration']} minutes"
                )

                st.write(
                    f"🎯 Priority: {item['priority']}"
                )

                st.caption(
                    f"Duration source: {item['duration_source']}"
                )

    else:

        st.info(
            "No tasks could be scheduled with the current "
            "durations, deadlines and availability."
        )

    # ----------------------------------------------
    # BREAKS
    # ----------------------------------------------

    st.subheader("☕ Scheduled Breaks")

    if result["breaks"]:

        for break_item in result["breaks"]:

            st.write(
                f"📅 {break_item['date']} | "
                f"{break_item['start']} - {break_item['end']} | "
                f"{break_item['duration']} minutes"
            )

    else:

        st.info(
            "No breaks are configured in the working schedule."
        )

    # ----------------------------------------------
    # UNSCHEDULED TASKS
    # ----------------------------------------------

    st.subheader("⚠️ Unscheduled Tasks")

    if result["unscheduled"]:

        for item in result["unscheduled"]:

            st.warning(
                f"**{item['title']}**: {item['reason']}"
            )

    else:

        st.success(
            "All pending tasks with valid durations "
            "were successfully scheduled."
        )

    # ----------------------------------------------
    # VALIDATION
    # ----------------------------------------------

    st.subheader("🔍 Schedule Validation")

    if result["validation_errors"]:

        st.error(
            "Schedule validation failed. "
            "Please review the following issues:"
        )

        for error in result["validation_errors"]:

            st.write(f"- {error}")

    else:

        st.success(
            "Schedule validation passed! "
            "No working-hour, break or overlapping-task "
            "conflicts were detected."
        )

    # ----------------------------------------------
    # DOWNLOAD SCHEDULE
    # ----------------------------------------------

    st.download_button(
        label="⬇️ Download My Schedule",
        data=st.session_state.plan,
        file_name="taskpilot_schedule.txt",
        mime="text/plain",
    )

# --------------------------------------------------
# END OF PHASE 9.2
# --------------------------------------------------

st.divider()


# --------------------------------------------------
# AI TASK EXECUTION ASSISTANT
# --------------------------------------------------

st.header("⚡ AI Task Execution Assistant")

st.write(
    "Don't just plan your work. Let TaskPilot help you "
    "create the actual output."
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

        st.error(
            "Sarvam API key not found. "
            "Please check your .env file."
        )

    else:

        try:

            with st.spinner(
                "TaskPilot is working on your task..."
            ):

                system_prompt = """
You are TaskPilot AI, an intelligent task execution assistant.

Your goal is to help users produce useful work,
not simply give generic advice.

Follow these rules:

1. Understand the user's requested output.
2. Create a complete and useful first draft.
3. Organize the output with clear headings.
4. Use simple language where appropriate.
5. Avoid unnecessary explanations.
6. Do not invent facts, references or sources.
7. If important information is missing, clearly
   identify assumptions.

Task-specific instructions:

ASSIGNMENT ASSISTANT:
Create a structured assignment with an introduction,
main sections, explanations and conclusion.

PRESENTATION MAKER:
Create a slide-by-slide presentation.
Include slide titles, bullet points and speaker notes.

STUDY ASSISTANT:
Explain the topic from the basics.
Include examples, key concepts and a short revision summary.

EMAIL WRITER:
Create a clear, professional email with a subject
and complete email body.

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
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": user_message
                        },
                    ],
                )

                st.session_state.execution_output = (
                    response.choices[0].message.content
                )

        except Exception as error:

            st.error(
                f"Task execution error: {error}"
            )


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

    st.success(
        "Task execution completed successfully!"
    )


# --------------------------------------------------
# PHASE 4: VOICE INPUT
# --------------------------------------------------

st.divider()

st.header("🎙️ Voice Input Assistant")

st.write(
    "Speak in your preferred language and convert your voice into text."
)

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

            st.error(
                "Sarvam API key not found. "
                "Please check your .env file."
            )

        else:

            try:

                with st.spinner(
                    "Sarvam Saaras is transcribing your voice..."
                ):

                    transcription_response = (
                        client.speech_to_text.transcribe(
                            file=audio_file,
                            model="saaras:v4",
                            mode="codemix",
                            language_code=language_options[selected_language],
                        )
                    )

                    st.session_state.voice_transcript = (
                        transcription_response.transcript
                    )

                st.success(
                    "Voice successfully converted into text!"
                )

            except Exception as error:

                st.error(
                    f"Voice transcription failed: {error}"
                )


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

st.write(
    "Listen to your AI-generated answers using Sarvam Bulbul."
)

generated_text = st.session_state.execution_output

if generated_text:

    st.write(
        "Your generated answer is ready to be converted into speech."
    )

    if len(generated_text) > 2500:

        st.warning(
            "Your answer is longer than 2,500 characters. "
            "Only the first 2,500 characters will be spoken."
        )

    if st.button("🔊 Speak My AI Answer"):

        if client is None:

            st.error(
                "Sarvam API key not found. "
                "Please check your .env file."
            )

        else:

            try:

                with st.spinner(
                    "Bulbul is generating your voice..."
                ):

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

                st.audio(
                    audio_bytes,
                    format="audio/wav"
                )

                st.download_button(
                    label="⬇️ Download Voice Output",
                    data=audio_bytes,
                    file_name="taskpilot_voice.wav",
                    mime="audio/wav",
                )

            except Exception as error:

                st.error(
                    f"Voice generation failed: {error}"
                )

else:

    st.info(
        "First generate an answer in the AI Task Execution Assistant. "
        "Then return here to listen to it."
    )


# --------------------------------------------------
# PHASE 8.3.5: SCHEDULING PREFERENCES
# --------------------------------------------------

st.divider()

st.header("⚙️ Scheduling Preferences")

st.write(
    "Configure your working days, daily working hours "
    "and break duration."
)

try:

    scheduling_preferences = get_scheduling_preferences(
        supabase_client,
        user_id
    )

    with st.form("scheduling_preferences_form"):

        updated_preferences = {}

        for preference in scheduling_preferences:

            day = preference["day_of_week"]

            st.subheader(day)

            is_working_day = st.checkbox(
                f"{day} is a working day",
                value=bool(preference["is_working_day"]),
                key=f"schedule_working_{day}"
            )

            col1, col2, col3 = st.columns(3)

            with col1:

                start_time = st.time_input(
                    "Start time",
                    value=(
                        datetime.strptime(
                            preference["start_time"],
                            "%H:%M"
                        ).time()
                        if preference["start_time"]
                        else datetime.strptime(
                            "09:00",
                            "%H:%M"
                        ).time()
                    ),
                    key=f"schedule_start_{day}",
                )

            with col2:

                end_time = st.time_input(
                    "End time",
                    value=(
                        datetime.strptime(
                            preference["end_time"],
                            "%H:%M"
                        ).time()
                        if preference["end_time"]
                        else datetime.strptime(
                            "18:00",
                            "%H:%M"
                        ).time()
                    ),
                    key=f"schedule_end_{day}",
                )

            with col3:

                break_duration = st.number_input(
                    "Break duration (minutes)",
                    min_value=0,
                    max_value=1440,
                    value=int(preference["break_duration"]),
                    step=5,
                    key=f"schedule_break_{day}"
                )

            updated_preferences[day] = {
                "is_working_day": is_working_day,
                "start_time": start_time.strftime("%H:%M"),
                "end_time": end_time.strftime("%H:%M"),
                "break_duration": int(break_duration)
            }

            st.divider()

        save_preferences = st.form_submit_button(
            "💾 Save All Preferences",
            use_container_width=True
        )

    if save_preferences:

        try:

            update_all_scheduling_preferences(
                supabase_client,
                user_id,
                updated_preferences,
            )


            st.success(
                "Scheduling preferences saved successfully!"
            )

            st.rerun()

        except Exception as error:

            st.error(
                f"Unable to save preferences: {error}"
            )

    if st.button(
        "🔄 Reset to Default Preferences",
        use_container_width=True
    ):

        try:

            reset_scheduling_preferences(
                supabase_client,
                user_id,
            )

            st.success(
                "Scheduling preferences restored to defaults."
            )

            st.rerun()

        except Exception as error:

            st.error(
                f"Unable to reset preferences: {error}"
            )

except Exception as error:

    st.error(
        f"Unable to load scheduling preferences: {error}"
    )


# --------------------------------------------------
# PHASE 6: FOCUS MODE
# --------------------------------------------------

st.divider()

st.header("⏳ Focus Mode")

st.write(
    "Choose one task and concentrate on it without distractions."
)

focus_minutes = st.selectbox(
    "Choose your focus duration",
    [5, 15, 25, 30, 45, 60],
    index=2,
)

if st.button("▶️ Start Focus Session"):

    st.session_state.focus_duration_seconds = (
        focus_minutes * 60
    )

    st.session_state.focus_end_time = (
        time.time()
        + st.session_state.focus_duration_seconds
    )

if st.button("⏹️ Stop Focus Session"):

    st.session_state.focus_end_time = None


@st.fragment(run_every="1s")
def focus_timer():

    end_time = st.session_state.focus_end_time

    if end_time is None:

        st.info(
            "Your focus session has not started."
        )

        return

    duration = st.session_state.focus_duration_seconds

    remaining = max(
        0,
        int(end_time - time.time())
    )

    minutes, seconds = divmod(remaining, 60)

    st.subheader("Your Focus Timer")

    st.metric(
        "Time Remaining",
        f"{minutes:02d}:{seconds:02d}"
    )

    if remaining > 0:

        st.progress(
            remaining / duration
            if duration
            else 0
        )

    else:

        st.success(
            "🎉 Focus session completed!"
        )

        st.balloons()

        st.session_state.focus_end_time = None


focus_timer()


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "TaskPilot AI v0.2 | Powered by Sarvam AI"
)
