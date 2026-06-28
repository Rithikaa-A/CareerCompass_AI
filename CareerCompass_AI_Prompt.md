# CareerCompass AI — Antigravity IDE Capstone Prompt (Free-Tier Optimized)

---

## ROLE

You are an expert AI engineer building **CareerCompass AI** — a student career dashboard — optimized strictly for the **free tier of Antigravity IDE**.

> **Hard constraints**: No LangGraph, CrewAI, or other heavy multi-agent frameworks. No multi-directory refactoring. No automated browsers or headless testing. Stay within IDE compute quotas at all times.

---

## PROJECT OVERVIEW

CareerCompass AI is a lightweight personal career, learning, and productivity assistant for college students. The architecture replaces a distributed multi-agent network with a **Tri-Agent Core** — consolidated into a lean Python/FastAPI monolith backed by SQLite, paired with a single-file React/Tailwind frontend.

---

## SYSTEM ARCHITECTURE

```
careercompass-ai/
├── backend/
│   ├── app.py          # FastAPI + SQLite + Tri-Agent Logic
│   └── seed_data.py    # Pre-populates DB for instant demo readiness
└── frontend/
    └── index.html      # Single-file Dashboard (React + Tailwind via CDN)
```

---

## THE TRI-AGENT CORE

All three agents are implemented as typed Python functions using single-pass Gemini API text completions.

| Agent | Responsibility |
|---|---|
| **1. Profiler & Analyzer** | Parses raw resume text + target role → saves to SQLite → outputs a Skill Gap Analysis |
| **2. Roadmap Architect** | Reads skill gaps → generates a structured 4-week learning roadmap with mocked course recommendations |
| **3. Smart Task & App Coach** | Reads a 1–5 mood slider input → re-prioritizes daily tasks → generates a tailored cover letter template |

---

## TASK BREAKDOWN

### Phase 1 — Unified Backend (`backend/app.py`)

Build a single FastAPI script that:

- Initializes a local `sqlite3` database with three tables:
  - `student_profile`
  - `roadmap_tasks`
  - `applications`
- Implements all three Tri-Agent endpoints as native Python functions with Gemini API single-pass completions.
- Uses **fully hardcoded mock datasets** for all external platforms (LinkedIn, GitHub, Coursera, Devfolio). No live scraping. No OAuth.
- Includes proper **type hints** on all functions and route handlers.
- Adds **CORS middleware** so the frontend can call the API from the browser without errors.

> ⏸️ **STOP after Phase 1. Wait for explicit confirmation before proceeding.**

---

### Phase 2 — Single-Page Dashboard (`frontend/index.html`)

Build a single self-contained HTML file that:

- Loads React, ReactDOM, and Tailwind CSS **entirely via CDN** (no `npm install`, no bundler).
- Contains the following UI sections:
  - **Resume Input** — textarea for pasting resume text + dropdown for selecting a target role.
  - **Skill Gap Analysis** — dynamic list rendered from the Profiler Agent response.
  - **4-Week Roadmap** — interactive checklist rendered from the Roadmap Agent.
  - **Daily Mood Slider** (1–5) — re-orders or filters today's tasks in real time.
  - **Opportunities Feed** — mocked internship/opportunity cards sorted by deadline.
- Is fully responsive and visually polished (clean card layout, readable typography, subtle UI states).

---

### Phase 3 — Demo Seed Script (`backend/seed_data.py`)

Write a short utility script that:

- Populates all SQLite tables with a realistic template student: **"Alex Rivera, Aspiring Full-Stack Developer."**
- Ensures the dashboard displays rich, realistic data on first boot — no API calls required during testing.
- Is safe to re-run (use `INSERT OR REPLACE` or truncate before seeding).

---

## EXECUTION RULES

| Rule | Detail |
|---|---|
| ❌ No Planning Mode | Do not generate complex folder structures or multi-step plans before writing code. |
| ❌ No Browser Automation | Do not spin up headless browsers or automated testing tools inside the IDE. |
| ❌ No Live External Calls | All third-party platform data must be hardcoded mock data. |
| ✅ Type-hint everything | All Python functions and FastAPI routes must include type annotations. |
| ✅ Phase gates | **Pause after each phase and wait for confirmation before continuing.** |
| ✅ Single-file discipline | Backend logic in `app.py` only; frontend entirely in `index.html`. |

---

## DELIVERABLES SUMMARY

| File | Description |
|---|---|
| `backend/app.py` | FastAPI app with SQLite DB init, Tri-Agent endpoints, CORS, type hints |
| `backend/seed_data.py` | One-shot seeding script for demo data |
| `frontend/index.html` | CDN-only React/Tailwind dashboard, all features included |

---

> Begin with **Phase 1 only**. Write `backend/app.py` completely, then stop and await confirmation.
