# 🚀 TaskPilot-AI

### An AI-Powered Intelligent Task Management and Scheduling Assistant

TaskPilot-AI is an intelligent productivity application designed to help users manage tasks, prioritize work, and organize their daily schedules using AI.

Built with Streamlit and powered by Sarvam AI, TaskPilot-AI combines intelligent planning, task execution assistance, and voice-based interaction in one application.

## ✨ Key Features

### 📋 Smart Task Management
- Create, update, and delete tasks.
- Set task priorities and deadlines.
- Search, filter, and sort tasks.
- Track task completion.

### 🧠 AI-Powered Productivity
- Sarvam AI-powered Smart Planner.
- AI-assisted task planning and execution.
- Task duration estimation.
- Intelligent task prioritization.

### 📅 Intelligent Scheduling
- Automatic task scheduling.
- Scheduling preferences.
- Working-day and working-hour preferences.
- Deadline-aware task organization.

### 🎙️ Voice Interaction
- Voice input using Sarvam Saaras speech recognition.
- Voice responses using Sarvam Bulbul text-to-speech.

### ⏱️ Focus Mode
- Dedicated focus timer.
- Support for focused work sessions.

### 📊 Productivity Dashboard
- Overview of tasks and progress.
- Task completion tracking.
- Dark-themed interface.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming |
| Streamlit | User interface |
| Sarvam AI | AI and voice capabilities |
| SQLite | Database |
| Saaras | Speech-to-text |
| Bulbul | Text-to-speech |
| python-dotenv | Environment configuration |

## 📁 Project Structure

```text
TaskPilot-AI/
│
├── app.py
├── database.py
├── scheduler.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

*Other supporting project files may also be present.*

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/harshalj3107/TaskPilot-AI
```

### 2. Navigate to the project folder

```bash
cd TaskPilot-AI
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure your API key

Create a `.env` file in the project root directory.

```env
SARVAM_API_KEY=your_sarvam_api_key
```

Replace the placeholder with your own Sarvam AI API key.

**Important:** Never upload your `.env` file or API key to GitHub.

### 7. Run the application

```bash
python -m streamlit run app.py
```

The application will open in your browser.

## 🤖 AI Integration

TaskPilot-AI uses Sarvam AI for intelligent productivity features.

- **Sarvam AI 105B:** Smart planning and task execution assistance.
- **Saaras:** Voice-to-text functionality.
- **Bulbul:** Text-to-speech functionality.

## 💾 Database

TaskPilot-AI uses SQLite for persistent storage of task information and application data.

## 🎯 Project Objective

The main objective of TaskPilot-AI is to reduce the effort required for everyday task management by combining AI assistance, intelligent scheduling, and voice interaction.

Instead of simply maintaining a to-do list, TaskPilot-AI aims to help users organize their work more effectively.

## 👨‍💻 Project Status

**Status:** Active Development

More improvements and enhancements are planned.

---

**Built with Python, Streamlit and Sarvam AI.**