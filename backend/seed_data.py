import sqlite3
import json
import os

DATABASE_PATH = "careercompass.db"

ALEX_RESUME = """ALEX RIVERA
alex.rivera@example.com | San Francisco, CA | linkedin.com/in/alex-rivera

OBJECTIVE
Highly motivated Computer Science student seeking a Full-Stack Developer internship where I can apply my programming skills, work on real-world projects, and bridge my gaps in modern frameworks and deployments.

EDUCATION
University of California, Berkeley
B.S. in Computer Science (Expected Graduation: May 2027)
Relevant Coursework: Data Structures, Algorithms, Web Development, Object-Oriented Programming.

TECHNICAL SKILLS
- Languages: Python, JavaScript, HTML, CSS, SQL, Java
- Frameworks & Tools: Git, GitHub, Tailwind CSS, Bootstrap, Jinja2
- Databases: SQLite, MySQL

PROJECTS
1. Personal Portfolio Website
- Designed and built a responsive portfolio website using HTML, CSS, and vanilla JavaScript.
- Styled components with Tailwind CSS utility classes and hosted it on GitHub Pages.
- Integrated a custom contact form using a mock serverless API backend.

2. Student Task Tracker
- Developed a command-line tool in Python to manage academic deadlines.
- Implemented file storage using JSON schemas to save, retrieve, and filter daily tasks.
"""

ALEX_GAPS = [
    {
        "skill": "React",
        "gap_description": "Familiarity with functional components, state management, and modern React hooks like useState and useEffect."
    },
    {
        "skill": "FastAPI",
        "gap_description": "Backend API routing, request validation with Pydantic, and asynchronous processing patterns."
    },
    {
        "skill": "SQL Databases",
        "gap_description": "Relational database schema design, writing complex SQL queries, and utilizing ORM concepts."
    },
    {
        "skill": "Docker",
        "gap_description": "Creating containerized microservices to guarantee environment parity across development and cloud environments."
    }
]

ALEX_SKILLS = ["HTML", "CSS", "JavaScript", "Python", "Git", "Tailwind CSS", "SQL"]

ALEX_ROADMAP_TASKS = [
    # Week 1: FastAPI Fundamentals
    {
        "week": 1,
        "title": "FastAPI Core Basics",
        "description": "Learn FastAPI routing, path/query parameters, and schema request validation using Pydantic.",
        "course": {
            "title": "FastAPI - The Complete Course",
            "platform": "Udemy",
            "url": "https://www.udemy.com/topic/fastapi/"
        }
    },
    {
        "week": 1,
        "title": "Build a Simple FastAPI API",
        "description": "Set up a local development environment, build 3 REST endpoints (GET, POST), and check interactive docs at /docs.",
        "course": {
            "title": "FastAPI Crash Course for Beginners",
            "platform": "YouTube",
            "url": "https://www.youtube.com/results?search_query=fastapi+crash+course"
        }
    },
    
    # Week 2: React Functional Components
    {
        "week": 2,
        "title": "React Components & Props",
        "description": "Understand JSX template syntax, functional components, props, and passing states down to child elements.",
        "course": {
            "title": "React Basics",
            "platform": "Coursera",
            "url": "https://www.coursera.org/learn/react-basics"
        }
    },
    {
        "week": 2,
        "title": "React State & Hooks",
        "description": "Implement useState and useEffect hooks to fetch tasks data from a backend server dynamically.",
        "course": {
            "title": "Modern React with Redux",
            "platform": "Udemy",
            "url": "https://www.udemy.com/topic/react/"
        }
    },
    
    # Week 3: Database & Integration
    {
        "week": 3,
        "title": "SQLite Schema Integration",
        "description": "Connect your FastAPI application to SQLite database using python's sqlite3 module. Write CRUD database queries.",
        "course": {
            "title": "SQL Bootcamp",
            "platform": "Coursera",
            "url": "https://www.coursera.org/learn/sql-bootcamp"
        }
    },
    {
        "week": 3,
        "title": "Fetch API & CORS",
        "description": "Configure CORS middleware in FastAPI to allow requests from browser domains, then wire up React fetch requests.",
        "course": {
            "title": "Fullstack Communication Patterns",
            "platform": "Devfolio",
            "url": "https://devfolio.co/blog/full-stack-integration"
        }
    },
    
    # Week 4: Dockerization & Deployment
    {
        "week": 4,
        "title": "Dockerize the Application",
        "description": "Write a multi-stage Dockerfile for the FastAPI backend and test containerization parameters locally.",
        "course": {
            "title": "Docker for Beginners",
            "platform": "edX",
            "url": "https://www.edx.org/course/docker-for-beginners"
        }
    },
    {
        "week": 4,
        "title": "Staging Deployment",
        "description": "Deploy the backend service to Render and host the frontend client. Document setup guides in the repository README.",
        "course": {
            "title": "Modern Cloud Deployment Strategies",
            "platform": "Render Docs",
            "url": "https://render.com/docs"
        }
    }
]

ALEX_APPLICATIONS = [
    {
        "company": "Stripe",
        "role": "Software Engineering Intern (Backend)",
        "status": "Applied",
        "deadline": "2026-07-15",
        "link": "https://www.linkedin.com/jobs/view/stripe-swe-intern",
        "cover_letter": """Dear Hiring Manager at Stripe,

I am writing to express my strong interest in the Software Engineering Intern (Backend) position at Stripe. As a computer science student, I have built a solid foundation in Python, Git, and SQL, and I am actively expanding my skillset in database schema design and building production REST APIs using frameworks like FastAPI.

Stripe's developers-first core infrastructure is something I admire greatly. I am excited to apply my problem-solving capabilities and my growing full-stack experience to contribute to your engineering team. Thank you for your time and consideration.

Sincerely,
Alex Rivera"""
    },
    {
        "company": "Vercel",
        "role": "Frontend Engineering Intern (Next.js)",
        "status": "Interviewing",
        "deadline": "2026-07-20",
        "link": "https://github.com/vercel/jobs/swe-intern",
        "cover_letter": ""
    }
]

def seed_database() -> None:
    """Seeds the SQLite database with the template student profile, roadmap tasks, and applications."""
    print(f"Connecting to database: {DATABASE_PATH}")
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Create tables if they do not exist
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_profile (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        resume_text TEXT,
        target_role TEXT,
        skills_gap TEXT,
        current_skills TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS roadmap_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        week INTEGER,
        task_title TEXT,
        task_description TEXT,
        course_recommendation TEXT,
        is_completed INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
    );
    """)
    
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
    
    # Clear existing data to ensure repeatability
    cursor.execute("DELETE FROM student_profile")
    cursor.execute("DELETE FROM roadmap_tasks")
    cursor.execute("DELETE FROM applications")
    
    # Reset SQLite autoincrement sequences
    cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('student_profile', 'roadmap_tasks', 'applications')")
    
    # 1. Seed Student Profile
    cursor.execute("""
        INSERT INTO student_profile (id, name, email, resume_text, target_role, skills_gap, current_skills)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        1, 
        "Alex Rivera", 
        "alex.rivera@example.com", 
        ALEX_RESUME, 
        "Full-Stack Developer", 
        json.dumps(ALEX_GAPS), 
        json.dumps(ALEX_SKILLS)
    ))
    student_id = 1
    print("Seeded student profile for 'Alex Rivera'.")
    
    # 2. Seed Roadmap Tasks
    for task in ALEX_ROADMAP_TASKS:
        cursor.execute("""
            INSERT INTO roadmap_tasks (student_id, week, task_title, task_description, course_recommendation, is_completed)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            student_id,
            task["week"],
            task["title"],
            task["description"],
            json.dumps(task["course"]),
            0 # not completed
        ))
    print(f"Seeded {len(ALEX_ROADMAP_TASKS)} learning roadmap tasks.")
    
    # 3. Seed Applications
    for app in ALEX_APPLICATIONS:
        cursor.execute("""
            INSERT INTO applications (student_id, company, role, status, deadline, link, cover_letter)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            student_id,
            app["company"],
            app["role"],
            app["status"],
            app["deadline"],
            app["link"],
            app["cover_letter"]
        ))
    print(f"Seeded {len(ALEX_APPLICATIONS)} tracked job applications.")
    
    conn.commit()
    conn.close()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed_database()
