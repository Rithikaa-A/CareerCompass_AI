# CareerCompass AI

CareerCompass AI is a lightweight career, learning, and productivity assistant for college students. It features a consolidation of backend logic in a single FastAPI Python monolith backed by SQLite, paired with an interactive, responsive frontend single-page dashboard using React and Tailwind CSS.

## Features

1. **Profiler & Analyzer**: Processes candidate resume text, maps competencies, and identifies specific skill gaps for a selected target role.
2. **Roadmap Architect**: Generates a 4-week structured curriculum targeting identified gaps, populated with course recommendations from external learning resources.
3. **Smart Task & App Coach**: Prioritizes daily learning tasks dynamically based on the student's energy level (1–5 mood slider) and crafts customized cover letter templates.
4. **Mock Opportunity Feed**: Consolidated feed showing matched jobs across Coursera, LinkedIn, GitHub, and Devfolio.
5. **Application Tracker**: Interactively manages internship submissions and generates tailored cover letters.

---

## Getting Started

### 1. Set Up Environment (Optional)

If you have a Gemini API key and want to run live LLM requests, create a `.env` file in the `backend/` directory:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

*Note: If no API key is specified, the application will run using its built-in offline programmatic fallbacks. This ensures the app is fully functional out-of-the-box.*

### 2. Seed Demo Data

Run the seeding utility to initialize the SQLite database with the template student profile (Alex Rivera, Aspiring Full-Stack Developer), roadmap tasks, and tracked applications:

```bash
python backend/seed_data.py
```

### 3. Launch Backend API Server

Start the FastAPI application server:

```bash
python backend/app.py
```
The server runs on `http://127.0.0.1:8000`.

### 4. Open Frontend Dashboard

To view the dashboard, simply open `frontend/index.html` in your web browser. 

---

## System Architecture

```
careercompass-ai/
├── careercompass.db    # SQLite Local Database File
├── backend/
│   ├── app.py          # FastAPI Monolith + SQLite Logic + Tri-Agent Functions
│   └── seed_data.py    # Database Population Seeder Script
└── frontend/
    └── index.html      # Responsive Single-Page Dashboard (React + Tailwind CDN)
```
