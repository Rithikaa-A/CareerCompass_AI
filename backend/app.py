from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import os
import sqlite3
import json
import logging
import re

# Load environment variables if dotenv is installed
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Try to import google.generativeai
try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

DATABASE_PATH = "careercompass.db"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CareerCompassBackend")

# Initialize FastAPI
app = FastAPI(
    title="CareerCompass AI API",
    description="Backend service for student career planning, roadmap design, and daily task coaching.",
    version="1.0.0"
)

# Enable CORS for frontend API calls
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------------------------------------
# SQLite Database Setup
# ----------------------------------------------------------------------
def init_db() -> None:
    """Initializes the SQLite database with the necessary tables."""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # 1. Student Profile Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_profile (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        resume_text TEXT,
        target_role TEXT,
        skills_gap TEXT,       -- JSON array of skill gap objects
        current_skills TEXT,   -- JSON array of strings
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    
    # 2. Roadmap Tasks Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS roadmap_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        week INTEGER,
        task_title TEXT,
        task_description TEXT,
        course_recommendation TEXT, -- JSON object
        is_completed INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
    );
    """)
    
    # 3. Applications Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        company TEXT,
        role TEXT,
        status TEXT,
        deadline TEXT,
        link TEXT,
        cover_letter TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
    );
    """)
    
    conn.commit()
    conn.close()
    logger.info("SQLite Database initialized successfully.")

@app.on_event("startup")
def startup_event() -> None:
    init_db()

# DB Connection Dependency
def get_db_conn():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# ----------------------------------------------------------------------
# Mock Datasets
# ----------------------------------------------------------------------
MOCK_OPPORTUNITIES: List[Dict[str, Any]] = [
    {
        "id": 1,
        "platform": "LinkedIn",
        "company": "Stripe",
        "role": "Software Engineering Intern (Backend)",
        "deadline": "2026-07-15",
        "link": "https://www.linkedin.com/jobs/view/stripe-swe-intern",
        "description": "Work on core payment APIs and infrastructure using Ruby and Go. Requires strong database fundamentals."
    },
    {
        "id": 2,
        "platform": "GitHub",
        "company": "Vercel",
        "role": "Frontend Engineering Intern (Next.js)",
        "deadline": "2026-07-20",
        "link": "https://github.com/vercel/jobs/swe-intern",
        "description": "Collaborate on next-generation rendering engines and frontend components. Experience with React and TypeScript required."
    },
    {
        "id": 3,
        "platform": "Coursera",
        "company": "Google",
        "role": "Cloud Architecture Program (Guided)",
        "deadline": "2026-08-01",
        "link": "https://www.coursera.org/professional-certificates/google-cloud-architecture",
        "description": "A structured program to master cloud deployment, scaling, and containerization with GCP."
    },
    {
        "id": 4,
        "platform": "Devfolio",
        "company": "Web3 Buildathon",
        "role": "Full-Stack Developer participant",
        "deadline": "2026-07-10",
        "link": "https://devfolio.co/web3-buildathon",
        "description": "Build an open-source decentralized application. Opportunity to win grants and network with top engineering teams."
    }
]

# ----------------------------------------------------------------------
# Gemini Client & Fallback Agents
# ----------------------------------------------------------------------
def call_gemini(prompt: str, expect_json: bool = True) -> str:
    """Executes a single-pass text completion request to Gemini."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")
    if not HAS_GENAI:
        raise ImportError("google-generativeai package is not installed.")
        
    genai.configure(api_key=api_key)
    # Using gemini-1.5-flash as the lightweight free-tier standard
    model = genai.GenerativeModel("gemini-1.5-flash")
    
    generation_config = {}
    if expect_json:
        generation_config["response_mime_type"] = "application/json"
        
    response = model.generate_content(prompt, generation_config=generation_config)
    return response.text

# --- Agent 1: Profiler & Analyzer ---
def fallback_agent_1(resume_text: str, target_role: str) -> Dict[str, Any]:
    """Generates skills gap analysis programmatically when Gemini API is unavailable."""
    name = "Alex Rivera"
    email = "alex.rivera@example.com"
    
    # Try parsing name/email from text
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', resume_text)
    if email_match:
        email = email_match.group(0)
    
    lines = [line.strip() for line in resume_text.split('\n') if line.strip()]
    if lines:
        # Assume first line could be a name if it's short
        if len(lines[0]) < 30 and not "@" in lines[0]:
            name = lines[0]

    # Pre-defined mapping of target roles to standard required skills
    role_skills_map = {
        "Full-Stack Developer": ["React", "FastAPI", "Python", "SQL Databases", "Tailwind CSS", "Docker", "Git"],
        "Data Scientist": ["Python", "Pandas", "Scikit-Learn", "Machine Learning", "SQL", "Tableau"],
        "Product Manager": ["Agile/Scrum", "User Research", "Wireframing", "Product Roadmaps", "Data Analytics"]
    }
    
    # Default matching
    target_role_matched = "Full-Stack Developer"
    for role in role_skills_map:
        if role.lower() in target_role.lower():
            target_role_matched = role
            break
            
    required_skills = role_skills_map[target_role_matched]
    
    # Identify matching skills inside resume text
    current_skills = []
    resume_lower = resume_text.lower()
    for skill in required_skills:
        if skill.lower() in resume_lower:
            current_skills.append(skill)
            
    # Fallback to general skills if none matched
    if not current_skills:
        current_skills = ["HTML", "CSS", "Python", "JavaScript"]
        
    # Identify Gaps
    gaps = [s for s in required_skills if s not in current_skills]
    if not gaps:
        # Force a couple of gaps for demonstration if resume matches everything
        gaps = [required_skills[-1]] if len(required_skills) > 0 else ["Advanced System Architecture"]
        
    gap_descriptions = {
        "React": "Familiarity with functional components, state management, and modern React hooks.",
        "FastAPI": "Backend API routing, schema validation with Pydantic, and asynchronous processing.",
        "Docker": "Creating containerized microservices to guarantee environment parity.",
        "SQL Databases": "Relational table design, writing complex JOINs, and database optimization.",
        "Tailwind CSS": "Utility-first CSS styling for rapidly constructing responsive UI components.",
        "Git": "Version control branching strategies, PR workflows, and conflict resolution.",
        "Python": "Advanced object-oriented programming, packaging, and testing.",
        "Pandas": "Data manipulation, cleaning, and preparation for ML model pipelines.",
        "Scikit-Learn": "Implementing supervised and unsupervised ML algorithms.",
        "Machine Learning": "Evaluation metrics, model training, and hyperparameter validation.",
        "Tableau": "Visualizing complex datasets and creating stakeholder-facing reports.",
        "SQL": "Writing queries to filter, aggregate, and update data.",
        "Agile/Scrum": "Navigating sprints, tracking tasks on kanban boards, and story sizing.",
        "User Research": "Conducting user interviews and mapping customer journeys.",
        "Wireframing": "Creating mockups using Figma or Balsamiq to map user flows.",
        "Product Roadmaps": "Defining MVP milestones and aligning product strategy.",
        "Data Analytics": "Tracking product analytics tools and calculating active user metrics."
    }
    
    identified_gaps = []
    for g in gaps:
        desc = gap_descriptions.get(g, f"Needs project-based hands-on experience and training in {g}.")
        identified_gaps.append({"skill": g, "gap_description": desc})
        
    return {
        "name": name,
        "email": email,
        "current_skills": current_skills,
        "identified_gaps": identified_gaps
    }

def run_agent_1_profiler(resume_text: str, target_role: str) -> Dict[str, Any]:
    """Agent 1: Parses resume, identifies skills gap for target role, and returns profile details."""
    prompt = f"""
    You are an AI Profiler & Analyzer. Compare the following student resume against the target role '{target_role}'.
    Extract the candidate's name, email, current skills, and identify specific skill gaps for the target role.
    
    Resume Content:
    {resume_text}
    
    Return a JSON response in this format:
    {{
      "name": "Candidate Name",
      "email": "candidate@example.com",
      "current_skills": ["SkillA", "SkillB"],
      "identified_gaps": [
         {{"skill": "React", "gap_description": "Lacks experience with functional components and modern web state management."}}
      ]
    }}
    """
    try:
        response_text = call_gemini(prompt, expect_json=True)
        return json.loads(response_text)
    except Exception as e:
        logger.warning(f"Agent 1 API call failed, running programmatic fallback. Error: {e}")
        return fallback_agent_1(resume_text, target_role)

# --- Agent 2: Roadmap Architect ---
def fallback_agent_2(gaps: List[Dict[str, str]], target_role: str) -> Dict[str, Any]:
    """Generates 4-week roadmap programmatically when Gemini API is unavailable."""
    skills_to_learn = [g.get("skill", "General Developer Skills") for g in gaps]
    if not skills_to_learn:
        skills_to_learn = ["FastAPI", "React", "SQL Databases"]
        
    weeks = []
    for w in range(1, 5):
        skill_to_focus = skills_to_learn[(w - 1) % len(skills_to_learn)]
        
        if w == 1:
            tasks = [
                {
                    "title": f"Master {skill_to_focus} Fundamentals",
                    "description": f"Learn the syntax, structure, and foundational principles of {skill_to_focus}.",
                    "recommendation": {
                        "title": f"Introduction to {skill_to_focus}",
                        "platform": "Coursera",
                        "url": f"https://www.coursera.org/learn/intro-{skill_to_focus.lower().replace(' ', '-')}"
                    }
                },
                {
                    "title": f"Build a Sandbox {skill_to_focus} Project",
                    "description": f"Construct a minimal application to test the concepts of {skill_to_focus} in a local repository.",
                    "recommendation": {
                        "title": f"{skill_to_focus} Crash Course",
                        "platform": "YouTube",
                        "url": f"https://www.youtube.com/results?search_query={skill_to_focus.lower().replace(' ', '+')}+crash+course"
                    }
                }
            ]
        elif w == 2:
            tasks = [
                {
                    "title": f"Intermediate {skill_to_focus} & APIs",
                    "description": f"Design more complex flows and routing using {skill_to_focus}.",
                    "recommendation": {
                        "title": f"Deep Dive into {skill_to_focus}",
                        "platform": "Udemy",
                        "url": f"https://www.udemy.com/topic/{skill_to_focus.lower().replace(' ', '-')}/"
                    }
                },
                {
                    "title": "Database Schema Modeling",
                    "description": "Design a relational schema with appropriate primary and foreign key constraints.",
                    "recommendation": {
                        "title": "SQL Bootcamp",
                        "platform": "Coursera",
                        "url": "https://www.coursera.org/learn/sql-bootcamp"
                    }
                }
            ]
        elif w == 3:
            tasks = [
                {
                    "title": f"Integrate Frontend & Backend",
                    "description": f"Link your user interface pages with your APIs using fetch/axios requests.",
                    "recommendation": {
                        "title": "Full-Stack Communication Patterns",
                        "platform": "Devfolio",
                        "url": "https://devfolio.co/blog/full-stack-integration"
                    }
                },
                {
                    "title": "Secure API Endpoints",
                    "description": "Implement basic token authentication or route guards to protect database endpoints.",
                    "recommendation": {
                        "title": "REST API Security",
                        "platform": "edX",
                        "url": "https://www.edx.org/course/rest-api-security"
                    }
                }
            ]
        else: # Week 4
            tasks = [
                {
                    "title": "Synthesize Project & Deploy",
                    "description": f"Assemble your portfolio application showing your skill in {skill_to_focus} and deploy it to a live staging host.",
                    "recommendation": {
                        "title": "Web Hosting and Staging Guides",
                        "platform": "Render Docs",
                        "url": "https://render.com/docs"
                    }
                },
                {
                    "title": "Write Readme & Demo Video",
                    "description": "Document setup steps in README.md and record a short demo walk-through of the application features.",
                    "recommendation": {
                        "title": "Creating Impressive Portfolio Repositories",
                        "platform": "GitHub Guides",
                        "url": "https://github.com/readme-guide"
                    }
                }
            ]
            
        weeks.append({
            "week_number": w,
            "tasks": tasks
        })
        
    return {"weeks": weeks}

def run_agent_2_roadmap(gaps: List[Dict[str, str]], target_role: str) -> Dict[str, Any]:
    """Agent 2: Generates a structured 4-week learning roadmap based on gaps."""
    gaps_str = json.dumps(gaps, indent=2)
    prompt = f"""
    You are a Roadmap Architect. Build a 4-week learning roadmap for a student transitioning into the '{target_role}' role.
    Target these skill gaps:
    {gaps_str}
    
    Generate exactly 2 tasks per week (for Week 1, 2, 3, and 4).
    Each task must have:
    - title
    - description
    - recommendation (containing: title, platform, url)
    
    Return a JSON response in this format:
    {{
      "weeks": [
        {{
          "week_number": 1,
          "tasks": [
            {{
              "title": "Learn FastAPI Syntax",
              "description": "Set up a local environment and declare your first FastAPI route.",
              "recommendation": {{
                "title": "FastAPI Crash Course",
                "platform": "Coursera",
                "url": "https://www.coursera.org/learn/fastapi"
              }}
            }}
          ]
        }}
      ]
    }}
    """
    try:
        response_text = call_gemini(prompt, expect_json=True)
        return json.loads(response_text)
    except Exception as e:
        logger.warning(f"Agent 2 API call failed, running programmatic fallback. Error: {e}")
        return fallback_agent_2(gaps, target_role)

# --- Agent 3: Smart Task & App Coach ---
def fallback_agent_3(mood_score: int, tasks: List[Dict[str, Any]], profile_name: str, target_role: str, email: str = "student@example.com") -> Dict[str, Any]:
    """Re-prioritizes tasks and generates cover letter based on mood programmatically."""
    if mood_score <= 2:
        coaching_tip = "You have low energy today, and that's okay. We have prioritized 'Quick Wins'—short, easy tasks—to build momentum without burning you out."
        mood_category = "Quick Win"
        letter_tone = "concise, direct, and straightforward"
        letter_body = (
            f"I am writing to express my interest in the {target_role} role. "
            f"As a developer focused on this space, I have built core capabilities that align with your requirements. "
            f"I am eager to apply my technical skill set and collaborate with your engineering team to build efficient, scalable software."
        )
    elif mood_score >= 4:
        coaching_tip = "You are feeling highly focused and energetic! This is a great time to tackle 'Deep Focus' tasks—the most complex coding or configuration items in your backlog."
        mood_category = "Deep Focus Task"
        letter_tone = "passionate, storytelling, and enthusiastic"
        letter_body = (
            f"I am writing with great enthusiasm to apply for the {target_role} position. "
            f"I don't just write code—I love solving complex problems, building applications from scratch, "
            f"and designing seamless user experiences. I am excited to bring this level of energy, dedication, and technical competence to your engineering team."
        )
    else:
        coaching_tip = "Your energy levels are balanced. Let's make steady progress on your intermediate roadmap tasks today."
        mood_category = "Steady Progress"
        letter_tone = "balanced and professional"
        letter_body = (
            f"I am writing to submit my application for the {target_role} vacancy. "
            f"With a dedicated focus on building robust applications, I have developed technical capabilities that match your goals. "
            f"I look forward to contributing my problem-solving skills and collaborating closely with your engineering group."
        )
        
    # Re-order tasks based on mood:
    # Stressed (1-2) -> Shorter task title first (easier to complete)
    # Energetic (4-5) -> Longer task description first (more comprehensive)
    # Balanced (3) -> Keep original order
    incomplete = [t for t in tasks if not t.get("is_completed", 0)]
    completed = [t for t in tasks if t.get("is_completed", 0)]
    
    if mood_score <= 2:
        incomplete.sort(key=lambda x: len(x.get("task_title", "")))
    elif mood_score >= 4:
        incomplete.sort(key=lambda x: -len(x.get("task_title", "")))
        
    prioritized_list = incomplete + completed
    
    prioritized_tasks = []
    for idx, t in enumerate(prioritized_list):
        prioritized_tasks.append({
            "id": t.get("id"),
            "priority_order": idx + 1,
            "mood_category": mood_category if not t.get("is_completed", 0) else "Completed"
        })
        
    cover_letter = (
        f"Dear Hiring Manager,\n\n"
        f"{letter_body}\n\n"
        f"Through my active projects and continuous training, I have demonstrated my capacity to pick up new skills quickly. I would appreciate the opportunity to discuss how my qualifications suit your engineering needs.\n\n"
        f"Thank you for your time and consideration.\n\n"
        f"Sincerely,\n"
        f"{profile_name}\n"
        f"[Contact: {email}]"
    )
    
    return {
        "coaching_tip": coaching_tip,
        "prioritized_tasks": prioritized_tasks,
        "cover_letter_template": cover_letter
    }

def run_agent_3_coach(mood_score: int, tasks: List[Dict[str, Any]], profile_name: str, target_role: str, email: str) -> Dict[str, Any]:
    """Agent 3: Re-prioritizes tasks and generates cover letter template according to mood slider (1-5)."""
    tasks_str = json.dumps(tasks, indent=2)
    prompt = f"""
    You are a Smart Task & App Coach. A student named '{profile_name}' (target role '{target_role}', email '{email}') has a mood score of {mood_score}/5 today.
    1. Provide a tailored coaching tip.
    2. Re-prioritize their tasks.
    3. Generate a cover letter template matching their current mood (stressed/low energy: concise & simple; energetic: creative & passionate).
    
    Tasks list:
    {tasks_str}
    
    Return a JSON response in this format:
    {{
      "coaching_tip": "Supporting coaching message...",
      "prioritized_tasks": [
         {{"id": 1, "priority_order": 1, "mood_category": "Quick Win"}}
      ],
      "cover_letter_template": "Dear Hiring Manager, ... \\n\\nSincerely,\\n[Name]"
    }}
    """
    try:
        response_text = call_gemini(prompt, expect_json=True)
        return json.loads(response_text)
    except Exception as e:
        logger.warning(f"Agent 3 API call failed, running programmatic fallback. Error: {e}")
        return fallback_agent_3(mood_score, tasks, profile_name, target_role, email)

# ----------------------------------------------------------------------
# Pydantic Schemas
# ----------------------------------------------------------------------
class ProfileCreate(BaseModel):
    resume_text: str = Field(..., description="Raw text extracted or pasted from the student's resume")
    target_role: str = Field(..., description="Selected job title target")

class TaskToggle(BaseModel):
    is_completed: bool = Field(..., description="Status of task completion (true or false)")

class PrioritizeRequest(BaseModel):
    student_id: int = Field(1, description="Database ID of the student profile")
    mood_score: int = Field(..., ge=1, le=5, description="Daily mood rating, 1 (stressed) to 5 (focused)")
    application_id: Optional[int] = Field(None, description="Optional application ID to target cover letter generation")

class ApplicationCreate(BaseModel):
    company: str
    role: str
    status: str
    deadline: str
    link: str

# ----------------------------------------------------------------------
# API Endpoints
# ----------------------------------------------------------------------

@app.get("/api/opportunities")
def get_opportunities() -> List[Dict[str, Any]]:
    """Returns the consolidated list of mocked jobs and learning opportunities."""
    return MOCK_OPPORTUNITIES

@app.get("/api/profile")
def get_profile(conn: sqlite3.Connection = Depends(get_db_conn)) -> Dict[str, Any]:
    """Retrieves the latest student profile from the database."""
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM student_profile ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No profile exists. Please submit your resume first."
        )
    profile = dict(row)
    # Parse JSON fields
    profile["skills_gap"] = json.loads(profile["skills_gap"]) if profile["skills_gap"] else []
    profile["current_skills"] = json.loads(profile["current_skills"]) if profile["current_skills"] else []
    return profile

@app.post("/api/profile")
def create_profile(payload: ProfileCreate, conn: sqlite3.Connection = Depends(get_db_conn)) -> Dict[str, Any]:
    """Agent 1: Processes the resume text, performs Skill Gap Analysis, and stores the profile."""
    analysis = run_agent_1_profiler(payload.resume_text, payload.target_role)
    
    name = analysis.get("name", "Alex Rivera")
    email = analysis.get("email", "alex.rivera@example.com")
    current_skills_json = json.dumps(analysis.get("current_skills", []))
    skills_gap_json = json.dumps(analysis.get("identified_gaps", []))
    
    cursor = conn.cursor()
    # Check if a profile already exists. For demo readiness, we update id=1 or create a single active profile.
    cursor.execute("SELECT id FROM student_profile ORDER BY id LIMIT 1")
    existing_row = cursor.fetchone()
    
    if existing_row:
        student_id = existing_row[0]
        cursor.execute("""
            UPDATE student_profile 
            SET name = ?, email = ?, resume_text = ?, target_role = ?, skills_gap = ?, current_skills = ?
            WHERE id = ?
        """, (name, email, payload.resume_text, payload.target_role, skills_gap_json, current_skills_json, student_id))
    else:
        cursor.execute("""
            INSERT INTO student_profile (name, email, resume_text, target_role, skills_gap, current_skills)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, payload.resume_text, payload.target_role, skills_gap_json, current_skills_json))
        student_id = cursor.lastrowid
        
    conn.commit()
    
    # Return processed details
    return {
        "student_id": student_id,
        "name": name,
        "email": email,
        "target_role": payload.target_role,
        "current_skills": analysis.get("current_skills", []),
        "skills_gap": analysis.get("identified_gaps", [])
    }

@app.post("/api/roadmap")
def create_roadmap(conn: sqlite3.Connection = Depends(get_db_conn)) -> List[Dict[str, Any]]:
    """Agent 2: Generates a 4-week structured roadmap from profile gaps and populates tasks in DB."""
    cursor = conn.cursor()
    cursor.execute("SELECT id, target_role, skills_gap FROM student_profile ORDER BY id DESC LIMIT 1")
    profile_row = cursor.fetchone()
    if not profile_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found. Run resume gap analysis first."
        )
        
    student_id = profile_row["id"]
    target_role = profile_row["target_role"]
    gaps = json.loads(profile_row["skills_gap"]) if profile_row["skills_gap"] else []
    
    # Run agent logic
    roadmap_data = run_agent_2_roadmap(gaps, target_role)
    
    # Truncate old tasks for this student
    cursor.execute("DELETE FROM roadmap_tasks WHERE student_id = ?", (student_id,))
    
    # Save newly generated weekly tasks
    inserted_tasks = []
    for week in roadmap_data.get("weeks", []):
        week_num = week.get("week_number")
        for task in week.get("tasks", []):
            title = task.get("title")
            desc = task.get("description")
            rec_json = json.dumps(task.get("recommendation", {}))
            
            cursor.execute("""
                INSERT INTO roadmap_tasks (student_id, week, task_title, task_description, course_recommendation)
                VALUES (?, ?, ?, ?, ?)
            """, (student_id, week_num, title, desc, rec_json))
            
            inserted_tasks.append({
                "id": cursor.lastrowid,
                "student_id": student_id,
                "week": week_num,
                "task_title": title,
                "task_description": desc,
                "course_recommendation": task.get("recommendation", {}),
                "is_completed": False
            })
            
    conn.commit()
    return inserted_tasks

@app.get("/api/roadmap")
def get_roadmap(conn: sqlite3.Connection = Depends(get_db_conn)) -> List[Dict[str, Any]]:
    """Fetches the current 4-week task roadmap list."""
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM roadmap_tasks ORDER BY week ASC, id ASC")
    rows = cursor.fetchall()
    
    tasks = []
    for row in rows:
        task_dict = dict(row)
        task_dict["is_completed"] = bool(task_dict["is_completed"])
        task_dict["course_recommendation"] = json.loads(task_dict["course_recommendation"]) if task_dict["course_recommendation"] else {}
        tasks.append(task_dict)
    return tasks

@app.put("/api/roadmap/tasks/{task_id}")
def toggle_task(task_id: int, payload: TaskToggle, conn: sqlite3.Connection = Depends(get_db_conn)) -> Dict[str, Any]:
    """Updates the completion status of a roadmap task."""
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM roadmap_tasks WHERE id = ?", (task_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
        
    cursor.execute("UPDATE roadmap_tasks SET is_completed = ? WHERE id = ?", (int(payload.is_completed), task_id))
    conn.commit()
    return {"task_id": task_id, "is_completed": payload.is_completed}

@app.post("/api/tasks/prioritize")
def prioritize_tasks(payload: PrioritizeRequest, conn: sqlite3.Connection = Depends(get_db_conn)) -> Dict[str, Any]:
    """Agent 3: Smart coaching route. Reads mood slider and re-orders/filters active tasks."""
    cursor = conn.cursor()
    # 1. Fetch profile
    cursor.execute("SELECT name, email, target_role FROM student_profile WHERE id = ?", (payload.student_id,))
    profile_row = cursor.fetchone()
    if not profile_row:
        # Check if any profile exists, fallback to latest
        cursor.execute("SELECT id, name, email, target_role FROM student_profile ORDER BY id DESC LIMIT 1")
        profile_row = cursor.fetchone()
        if not profile_row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")
            
    student_name = profile_row["name"]
    student_email = profile_row["email"]
    target_role = profile_row["target_role"]
    
    # 2. Fetch all roadmap tasks
    cursor.execute("SELECT id, task_title, task_description, is_completed FROM roadmap_tasks WHERE student_id = ?", (profile_row[0],))
    task_rows = cursor.fetchall()
    tasks_list = [dict(row) for row in task_rows]
    
    # Run Agent 3
    coaching_result = run_agent_3_coach(
        mood_score=payload.mood_score,
        tasks=tasks_list,
        profile_name=student_name,
        target_role=target_role,
        email=student_email
    )
    
    # Optionally link to specific application cover letter
    if payload.application_id:
        cursor.execute("SELECT company, role FROM applications WHERE id = ?", (payload.application_id,))
        app_row = cursor.fetchone()
        if app_row:
            # Re-generate or custom tailor fallback letter to company name
            company = app_row["company"]
            role = app_row["role"]
            custom_letter = coaching_result["cover_letter_template"].replace("Hiring Manager", f"Hiring Manager at {company}").replace(target_role, role)
            coaching_result["cover_letter_template"] = custom_letter
            
            # Save it back to the database application
            cursor.execute("UPDATE applications SET cover_letter = ? WHERE id = ?", (custom_letter, payload.application_id))
            conn.commit()
            
    return coaching_result

@app.get("/api/applications")
def get_applications(conn: sqlite3.Connection = Depends(get_db_conn)) -> List[Dict[str, Any]]:
    """Retrieves list of student applications."""
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM applications ORDER BY deadline ASC")
    rows = cursor.fetchall()
    return [dict(row) for row in rows]

@app.post("/api/applications")
def add_application(payload: ApplicationCreate, conn: sqlite3.Connection = Depends(get_db_conn)) -> Dict[str, Any]:
    """Adds a new internship or job application to the tracker."""
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM student_profile ORDER BY id DESC LIMIT 1")
    profile_row = cursor.fetchone()
    student_id = profile_row[0] if profile_row else 1
    
    cursor.execute("""
        INSERT INTO applications (student_id, company, role, status, deadline, link, cover_letter)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (student_id, payload.company, payload.role, payload.status, payload.deadline, payload.link, ""))
    
    inserted_id = cursor.lastrowid
    conn.commit()
    
    return {
        "id": inserted_id,
        "student_id": student_id,
        "company": payload.company,
        "role": payload.role,
        "status": payload.status,
        "deadline": payload.deadline,
        "link": payload.link,
        "cover_letter": ""
    }

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    # Initial DB setup
    init_db()
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
