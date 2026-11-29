from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
from pathlib import Path
import sqlite3, json, os
from dotenv import load_dotenv

try:
    from google import genai
except Exception:
    genai = None

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
DB = BASE / "proofpath.db"

app = FastAPI(title="ProofPath AI API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

CAREERS = {
    "AI/ML Engineer": {
        "description": "Build intelligent systems, predictive models and AI-powered products.",
        "skills": {"Python": 90, "Mathematics": 85, "Statistics": 80, "Machine Learning": 90, "Data Analysis": 75, "SQL": 65},
        "projects": ["Student Performance Predictor", "Spam Message Classifier", "Movie Recommendation Engine"]
    },
    "Data Scientist": {
        "description": "Turn data into insights using statistics, programming and visualisation.",
        "skills": {"Python": 85, "Mathematics": 80, "Statistics": 90, "Data Analysis": 95, "SQL": 80, "Machine Learning": 75},
        "projects": ["Retail Sales Analysis", "Customer Churn Predictor", "Public Dataset Storytelling Dashboard"]
    },
    "Full Stack Developer": {
        "description": "Build complete web applications across frontend, backend and databases.",
        "skills": {"HTML": 80, "CSS": 80, "JavaScript": 90, "React": 85, "Python": 65, "SQL": 75, "Git": 70, "APIs": 80},
        "projects": ["Personal Portfolio", "Task Management App", "Student Event Booking Platform"]
    },
    "Cybersecurity Analyst": {
        "description": "Protect systems by understanding networks, vulnerabilities and security operations.",
        "skills": {"Networking": 85, "Linux": 80, "Python": 65, "Cybersecurity Fundamentals": 90, "Operating Systems": 75, "SQL": 55},
        "projects": ["Password Strength Auditor", "Log Anomaly Detector", "Secure File Sharing Demo"]
    },
    "Cloud Engineer": {
        "description": "Design, deploy and maintain scalable cloud infrastructure.",
        "skills": {"Linux": 80, "Networking": 80, "Python": 70, "Cloud Fundamentals": 90, "Git": 70, "APIs": 65},
        "projects": ["Static Website Deployment", "Automated Backup Tool", "Cloud Cost Dashboard"]
    }
}
SKILLS = sorted({s for c in CAREERS.values() for s in c["skills"]})

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY CHECK(id=1), name TEXT, education TEXT, year TEXT,
            interests TEXT, goal TEXT, hours INTEGER, skills TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT, skill TEXT, score REAL, source TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, week INTEGER, category TEXT,
            completed INTEGER DEFAULT 0)""")
        con.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, content TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)""")
        row = con.execute("SELECT id FROM profile WHERE id=1").fetchone()
        if not row:
            con.execute("INSERT INTO profile VALUES (1,?,?,?,?,?,?,?)",
                ("Student", "B.Tech", "1st Year", "AI, problem solving", "AI/ML Engineer", 10,
                 json.dumps({"Python":25,"Mathematics":35,"Statistics":10,"Machine Learning":5,"Data Analysis":15})))
        count = con.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if count == 0:
            seed = [
                ("Revise Python variables, conditions and loops",1,"Python"),
                ("Solve 10 beginner Python problems",1,"Practice"),
                ("Study algebra, functions and basic probability",2,"Mathematics"),
                ("Learn descriptive statistics",3,"Statistics"),
                ("Explore NumPy and Pandas basics",4,"Data Analysis"),
                ("Clean and analyse a small CSV dataset",5,"Data Analysis"),
                ("Understand supervised vs unsupervised learning",6,"Machine Learning"),
                ("Train a simple regression model",7,"Machine Learning"),
                ("Evaluate a model using test data",8,"Machine Learning"),
                ("Build a student performance predictor",9,"Project"),
                ("Document your project and findings",10,"Portfolio"),
                ("Practise explaining your model in an interview",11,"Interview"),
                ("Review skill gaps and plan your next project",12,"Career")
            ]
            con.executemany("INSERT INTO tasks(title,week,category) VALUES(?,?,?)", seed)

init_db()

class ProfileIn(BaseModel):
    name: str = "Student"
    education: str = "B.Tech"
    year: str = "1st Year"
    interests: str = "AI, problem solving"
    goal: str = "AI/ML Engineer"
    hours: int = Field(default=10, ge=1, le=60)
    skills: dict = {}

class AssessmentIn(BaseModel):
    answers: dict

class ChatIn(BaseModel):
    message: str

class InterviewIn(BaseModel):
    role: str
    question: str
    answer: str

def get_profile():
    with db() as con:
        r = con.execute("SELECT * FROM profile WHERE id=1").fetchone()
    return {**dict(r), "interests": r["interests"], "skills": json.loads(r["skills"] or "{}")}

@app.get("/")
def home():
    return {"message":"ProofPath AI API is running", "docs":"/docs"}

@app.get("/api/profile")
def profile():
    return get_profile()

@app.put("/api/profile")
def update_profile(p: ProfileIn):
    with db() as con:
        con.execute("""UPDATE profile SET name=?,education=?,year=?,interests=?,goal=?,hours=?,skills=? WHERE id=1""",
            (p.name,p.education,p.year,p.interests,p.goal,p.hours,json.dumps(p.skills)))
    return get_profile()

@app.get("/api/careers")
def careers():
    return [{"title":k,"description":v["description"],"skills":v["skills"]} for k,v in CAREERS.items()]

@app.post("/api/career/recommend")
def recommend():
    p=get_profile()
    interests=(p["interests"] or "").lower()
    current=p["skills"]
    scored=[]
    for title, data in CAREERS.items():
        overlap=sum(1 for s in data["skills"] if s.lower() in interests)
        scored.append({"title":title,"description":data["description"],"match":min(98,55+overlap*7),"skills":data["skills"]})
    scored.sort(key=lambda x:x["match"],reverse=True)
    if p["goal"] in CAREERS:
        for x in scored:
            if x["title"]==p["goal"]: x["match"]=max(x["match"],88)
    return {"recommendations":scored[:3],"selected_goal":p["goal"]}

@app.get("/api/assessment/questions")
def questions():
    return {"questions":[
        {"id":"q1","skill":"Python","question":"Which Python data type stores key-value pairs?","options":["List","Tuple","Dictionary","Set"],"answer":2,"explanation":"A dictionary stores key-value pairs."},
        {"id":"q2","skill":"Python","question":"What does len([4, 8, 9]) return?","options":["2","3","4","Error"],"answer":1,"explanation":"There are three elements."},
        {"id":"q3","skill":"Mathematics","question":"If f(x)=2x+3, what is f(4)?","options":["8","10","11","14"],"answer":2,"explanation":"2 × 4 + 3 = 11."},
        {"id":"q4","skill":"Statistics","question":"Which measure is most affected by extreme outliers?","options":["Median","Mode","Mean","Quartile"],"answer":2,"explanation":"The mean uses every value and is sensitive to outliers."},
        {"id":"q5","skill":"Machine Learning","question":"Which task is supervised learning?","options":["Grouping customers without labels","Predicting house prices from labelled examples","Compressing data","Randomly sampling rows"],"answer":1,"explanation":"Supervised learning uses labelled examples."},
        {"id":"q6","skill":"Data Analysis","question":"What is the main purpose of data cleaning?","options":["Add random values","Fix missing or inconsistent data","Increase file size","Hide results"],"answer":1,"explanation":"Cleaning improves data quality and consistency."},
        {"id":"q7","skill":"SQL","question":"Which SQL clause filters rows?","options":["ORDER BY","WHERE","GROUP BY","JOIN"],"answer":1,"explanation":"WHERE filters rows based on a condition."},
        {"id":"q8","skill":"Git","question":"Which command records staged changes?","options":["git push","git pull","git commit","git clone"],"answer":2,"explanation":"git commit creates a commit from staged changes."}
    ]}

@app.post("/api/assessment/submit")
def submit_assessment(a: AssessmentIn):
    qs=questions()["questions"]
    correct=0; per={}
    for q in qs:
        ok=a.answers.get(q["id"]) == q["answer"]
        if ok: correct+=1
        per[q["skill"]]=100 if ok else 25
    score=round(correct/len(qs)*100)
    p=get_profile()
    skills=p["skills"]
    for skill,val in per.items():
        skills[skill]=round((float(skills.get(skill,0))+val)/2)
    with db() as con:
        con.execute("UPDATE profile SET skills=? WHERE id=1",(json.dumps(skills),))
        for skill,val in per.items():
            con.execute("INSERT INTO evidence(skill,score,source) VALUES(?,?,?)",(skill,val,"Skill assessment"))
    return {"score":score,"correct":correct,"total":len(qs),"skill_scores":per,"explanation":"Assessment results have been saved to your Career Readiness Twin."}

@app.get("/api/gaps")
def gaps():
    p=get_profile(); goal=p["goal"] if p["goal"] in CAREERS else "AI/ML Engineer"
    required=CAREERS[goal]["skills"]; current=p["skills"]
    items=[]
    for skill,target in required.items():
        value=float(current.get(skill,0))
        items.append({"skill":skill,"current":round(value),"target":target,"gap":max(0,target-round(value))})
    items.sort(key=lambda x:x["gap"],reverse=True)
    return {"career":goal,"gaps":items,"strengths":[x for x in items if x["current"]>=x["target"]*.75]}

def readiness_data():
    g=gaps()
    total=sum(x["target"] for x in g["gaps"])
    score=round(sum(min(x["current"],x["target"]) for x in g["gaps"])/total*100) if total else 0
    return {"score":score,"career":g["career"],"skills":g["gaps"]}

@app.get("/api/readiness")
def readiness():
    return readiness_data()

@app.get("/api/readiness/history")
def history():
    with db() as con:
        rows=con.execute("SELECT score,created_at FROM evidence ORDER BY id").fetchall()
    return {"history":[dict(x) for x in rows]}

@app.get("/api/roadmap")
def roadmap():
    with db() as con:
        tasks=con.execute("SELECT * FROM tasks ORDER BY week,id").fetchall()
    return {"tasks":[dict(x) for x in tasks]}

@app.post("/api/roadmap/generate")
def generate_roadmap():
    p=get_profile()
    prompt=f"""Create a practical 12-week beginner-to-intermediate learning roadmap for a student.
Career: {p['goal']}; education: {p['education']} {p['year']}; current skills: {p['skills']}; interests: {p['interests']}; hours per week: {p['hours']}.
Return 12 concise weekly tasks as JSON array of objects with week,title,category. Avoid unrealistic workload."""
    result=None
    key=os.getenv("GEMINI_API_KEY")
    if key and genai:
        try:
            client=genai.Client(api_key=key)
            response=client.models.generate_content(model=os.getenv("GEMINI_MODEL","gemini-2.0-flash"),contents=prompt)
            raw=response.text.strip().replace("```json","").replace("```","")
            result=json.loads(raw)
        except Exception:
            result=None
    if not isinstance(result,list) or not result:
        result=[
          {"week":1,"title":"Strengthen Python fundamentals with daily coding practice","category":"Python"},
          {"week":2,"title":"Practise functions, lists, dictionaries and problem solving","category":"Python"},
          {"week":3,"title":"Revise algebra, probability and mathematical foundations","category":"Mathematics"},
          {"week":4,"title":"Learn descriptive statistics and data interpretation","category":"Statistics"},
          {"week":5,"title":"Explore NumPy and Pandas with small datasets","category":"Data Analysis"},
          {"week":6,"title":"Clean, analyse and visualise a CSV dataset","category":"Data Analysis"},
          {"week":7,"title":"Understand supervised and unsupervised learning","category":"Machine Learning"},
          {"week":8,"title":"Train a basic regression or classification model","category":"Machine Learning"},
          {"week":9,"title":"Evaluate model performance and avoid data leakage","category":"Machine Learning"},
          {"week":10,"title":"Build a student performance prediction project","category":"Project"},
          {"week":11,"title":"Write a README and explain your project decisions","category":"Portfolio"},
          {"week":12,"title":"Review progress and practise role-specific interview questions","category":"Career"}
        ]
    with db() as con:
        con.execute("DELETE FROM tasks")
        for item in result[:12]:
            con.execute("INSERT INTO tasks(title,week,category) VALUES(?,?,?)",(str(item.get("title","Learning task")),int(item.get("week",1)),str(item.get("category","Learning"))))
    return roadmap()

@app.patch("/api/tasks/{task_id}")
def update_task(task_id:int):
    with db() as con:
        cur=con.execute("UPDATE tasks SET completed=CASE completed WHEN 0 THEN 1 ELSE 0 END WHERE id=?",(task_id,))
        if cur.rowcount==0: raise HTTPException(404,"Task not found")
    return roadmap()

@app.get("/api/projects")
def projects():
    p=get_profile(); goal=p["goal"] if p["goal"] in CAREERS else "AI/ML Engineer"
    return {"career":goal,"projects":[{"title":x,"level":"Beginner" if i==0 else "Intermediate","description":f"Build {x.lower()} and document your approach, dataset, results and limitations."} for i,x in enumerate(CAREERS[goal]["projects"])]}

def ask_gemini(prompt):
    key=os.getenv("GEMINI_API_KEY")
    if key and genai:
        try:
            client=genai.Client(api_key=key)
            return client.models.generate_content(model=os.getenv("GEMINI_MODEL","gemini-2.0-flash"),contents=prompt).text
        except Exception:
            pass
    return None

@app.post("/api/mentor/chat")
def mentor(c:ChatIn):
    p=get_profile()
    prompt=f"You are ProofPath AI, a supportive and practical career mentor. Student profile: {p}. Answer clearly with actionable steps. User: {c.message}"
    answer=ask_gemini(prompt) or f"For your goal of {p['goal']}, start by turning your question into a small action. Based on your profile, focus on your biggest skill gaps, practise consistently for {p['hours']} hours each week, and build evidence through projects. For your question — “{c.message}” — I recommend choosing one specific next step, completing it, and recording what you learned. This is a built-in demo response; add a Gemini API key only if you want live generative answers."
    with db() as con:
        con.execute("INSERT INTO messages(role,content) VALUES('user',?)",(c.message,))
        con.execute("INSERT INTO messages(role,content) VALUES('assistant',?)",(answer,))
    return {"answer":answer,"mode":"gemini" if os.getenv("GEMINI_API_KEY") else "fallback"}

@app.post("/api/interview/evaluate")
def interview(i:InterviewIn):
    prompt=f"Act as a constructive interviewer for {i.role}. Question: {i.question}. Candidate answer: {i.answer}. Give concise feedback, strengths, improvement and a score out of 10."
    feedback=ask_gemini(prompt)
    if not feedback:
        length=len(i.answer.split())
        score=min(8,max(3,round(length/12)+3))
        feedback=f"Practice feedback: Your answer contains {length} words. Score: {score}/10 (rough practice estimate). Improve it using the STAR structure: Situation, Task, Action and Result. Include one concrete example, explain your individual contribution and finish with the outcome. This is a built-in practice estimate; add a Gemini API key only if you want live AI evaluation."
    return {"feedback":feedback}

@app.get("/api/health")
def health():
    return {"status":"ok","ai_configured":bool(os.getenv("GEMINI_API_KEY"))}
