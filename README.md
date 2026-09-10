# ClassroomAgent

I got tired of manually checking Google Classroom, figuring out what's due soon, and planning out how to actually tackle each assignment — so I built agents to do it for me.

ClassroomAgent syncs your assignments from Google Classroom and Calendar, then runs each one through a small pipeline of LLM agents (powered by Gemini + LangGraph) that figure out how urgent it is, research what you'd need to know, and lay out a concrete plan to get it done. Everything shows up in a Streamlit dashboard so you can see what's coming up and how at-risk each assignment is.

There's also a separate "solver" flow — feed it an assignment document and it'll parse out the questions, research the theory behind them, and generate a solution as a `.docx`.

## How it works

Each pending assignment goes through this graph:

```
risk_agent → research_agent → planner_agent → execution_agent
```

- **risk_agent** — looks at the deadline and scores how urgent/high-risk the assignment is
- **research_agent** — digs into what topics and resources are relevant (it's told explicitly *not* to solve the assignment, just scope it out)
- **planner_agent** — turns that research into an actual task list with time estimates and priorities
- **execution_agent** — saves the report + plan to the database and marks the assignment's status

A scheduler (`main.py`) runs this cycle on a loop, syncing new assignments and processing whatever's pending each time.

## Project layout

```
backend/
├── agents/          # the LangGraph pipeline above
├── llms/             # Gemini client setup
├── models/           # pydantic schemas + agent state
├── services/          # Google Classroom & Calendar API wrappers
├── init_db.py         # sets up the SQLite schema
├── run_sync.py         # one-off sync, no agent run
└── main.py              # the scheduler loop

database/            # sqlite read/write helpers (reports, plans, solutions, docs)

frontend/
├── app.py            # Streamlit entrypoint
├── pages/             # Dashboard, Courses, Assignment Details
└── solver/             # document parser → research → coder → docx export
```

## Stack

LangGraph + LangChain for orchestration, Gemini (`gemini-2.5-flash-lite`) as the LLM, Google Classroom/Calendar APIs for the data, SQLite for storage, and Streamlit for the UI. `python-docx` and PyMuPDF handle the document side of the solver.

## Getting it running

**You'll need:**
- Python 3.10+
- A Google Cloud project with the Classroom and Calendar APIs turned on, plus OAuth credentials (`token.json`) for these scopes:
  - `https://www.googleapis.com/auth/classroom.courses.readonly`
  - `https://www.googleapis.com/auth/calendar.readonly`
- A Gemini API key

**Steps:**

```bash
git clone https://github.com/31110K/ClassroomAgent.git
cd ClassroomAgent
```

Install what it needs (there's no `requirements.txt` yet — this is everything the code actually imports):

```bash
pip install langgraph langchain-google-genai google-auth google-auth-oauthlib \
            google-api-python-client apscheduler streamlit pandas python-docx PyMuPDF pydantic
```

Set your Gemini key:

```
GOOGLE_API_KEY=your_gemini_api_key
```

Drop your Google OAuth `token.json` wherever `backend/services/classroom_service.py` and `calender_service.py` expect it, then set up the database:

```bash
cd backend
python init_db.py
```

## Running it

Sync assignments once, without kicking off the agent pipeline:
```bash
python backend/run_sync.py
```

Run the full thing — sync + risk/research/plan/execute for every pending assignment, on a schedule:
```bash
python backend/main.py
```

Open the dashboard:
```bash
cd frontend
streamlit run app.py
```

## Where it's at

Still early / actively evolving — no `requirements.txt` or tests yet, and no license file, so add one if you want others building on this. Issues and PRs welcome.
