# ClassroomAgent

An AI-powered course and assignment management workspace built with **React**, **TypeScript**, **Tailwind CSS**, **FastAPI**, **LangGraph**, **Google Gemini**, **Google Classroom & Calendar APIs**, and **SQLite**.

---

## 1. Overview & Architecture

```mermaid
flowchart LR
    UI["React + Vite + Tailwind + shadcn/ui (frontend/)"] --> API["FastAPI REST API (backend/api/)"]
    API --> Repo["SQLite Repositories (backend/repositories/ & database/)"]
    API --> Sync["Google Classroom & Calendar Sync (backend/agents/)"]
    API --> Planner["LangGraph Planner: Risk -> Research -> Planner -> Execution"]
    API --> Solver["LangGraph Solver: Parser -> Extractor -> Theory/Coder -> DOCX"]
    Repo --> DB[("SQLite (database/assignments.db)")]
```

---

## 2. Features

- **Overview Dashboard**: Live SQLite metrics, Recharts course-wise assignment distribution and status charts, upcoming deadlines, high-risk alerts, and recent AI reports.
- **Assignments & Detail Workspace**: Search, filter by course/status/priority, sort by deadline/risk, table & card views, overdue highlighting, status updates, and direct AI workflow triggers.
- **AI Study Planner**: Interactive LangGraph study plans with persisted task completion checkboxes and effort estimates.
- **Research & Resources**: Curated study topics, verified references (no fabricated URLs), and implementation steps.
- **Assignment Solver**: Drag-and-drop PDF/DOCX upload, 5-stage progress tracking (`uploading` -> `extracting_text` -> `identifying_questions` -> `generating_answers` -> `preparing_document`), theory & code previews, and formatted `.docx` download.
- **Courses & Sync**: Course-wise progress cards and manual Google Classroom + Calendar synchronization.
- **Reports & Settings**: Historical AI reports, environment/API readiness checks, and isolated Demo Mode.

---

## 3. Installation

### Backend Setup
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
python backend/init_db.py
```

### Frontend Setup
```bash
cd frontend
npm install
cd ..
```

---

## 4. Environment & Google OAuth Setup

Edit `.env` at the project root:
- `GOOGLE_API_KEY`: Your Google Gemini API key.
- `GEMINI_MODEL`: Default `gemini-2.5-flash-lite`.
- `CLASSROOM_AGENT_DEMO_MODE`: Set to `true` to use the isolated demo database (`database/demo_assignments.db`).
- For Google Classroom/Calendar sync, place your OAuth Desktop client JSON at `backend/credentials.json` and run:
  ```bash
  python backend/auth_google.py
  ```
  to authorize with `classroom.courses.readonly`, `classroom.coursework.me.readonly`, and `calendar.readonly` scopes.

---

## 5. Running Locally

### One-Command Startup
- **Windows PowerShell**:
  ```powershell
  .\start.ps1
  ```
- **macOS / Linux**:
  ```bash
  ./start.sh
  ```

### Manual Startup
1. **Backend (FastAPI on port 8000)**:
   ```bash
   python -m uvicorn backend.api.app:app --reload --port 8000
   ```
2. **Frontend (React Vite on port 5173)**:
   ```bash
   cd frontend
   npm run dev
   ```

Open **http://localhost:5173** in your browser.

### Production Build (Frontend)
```bash
cd frontend
npm run build
```

---

## 6. Demo Mode

To explore the application without Google OAuth credentials:
```powershell
python demo_mode.py
$env:CLASSROOM_AGENT_DEMO_MODE="true"
.\start.ps1
```

---

## 7. Running Tests

```bash
python -m pytest -v
```
All 21 tests mock Google APIs and Gemini calls and run offline against temporary SQLite databases.
