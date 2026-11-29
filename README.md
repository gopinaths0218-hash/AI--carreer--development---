# ProofPath AI

An AI-powered career development web application MVP.

## Features
- Student onboarding and profile editing
- Career discovery with explainable recommendations
- Skill assessment with objective quiz scoring
- Skill-gap analysis against career requirements
- Personalised 12-week learning roadmap
- Project mission recommendations
- Career Readiness Twin with evidence-based skill tracking
- AI Career Mentor (Gemini API when configured; useful rule-based fallback otherwise)
- Interview practice and feedback
- Persistent data using SQLite

## Stack
- Frontend: React + Vite
- Backend: Python + FastAPI
- Database: SQLite (easy local setup; can be migrated to PostgreSQL)
- AI: Google Gemini API (optional)

## Run locally

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
Backend: http://127.0.0.1:8000  
API docs: http://127.0.0.1:8000/docs

### 2. Frontend
Open another terminal:
```bash
cd frontend
npm install
npm run dev
```
Frontend: http://localhost:5173

## Enable Gemini
Add your key to `backend/.env`:
```
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.0-flash
```
Without a key, the app still displays results: the skill quiz is scored automatically, the roadmap and project suggestions use built-in demo data, the mentor returns a guided response, and the interview simulator returns a practice score with STAR feedback. You do not need a Gemini API key to demonstrate the website. Keep both the FastAPI backend and Vite frontend running; opening the frontend alone will not connect to the result engine.

## Notes
- This is a hackathon MVP, not a professional certification or validated employability test.
- Readiness scores are indicative and based on skill evidence and career-role weights.
- Change the default secret and add stronger production security before public deployment.
