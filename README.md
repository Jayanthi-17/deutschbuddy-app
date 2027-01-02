# DeutschBuddy

An AI-powered German-learning web app for beginners. Type or speak in English or German, and get the German sentence, its pronunciation, its meaning and a reply from your AI tutor.

**Live demo:** https://deutschbuddy-app-6mj9.vercel.app

> The backend runs on a free plan and sleeps when idle, so the first request may take about a minute.

## Screenshots

| Chat | Quiz |
|---|---|
| ![Chat screen](docs/screenshots/chat.png) | ![Quiz screen](docs/screenshots/quiz.png) |

| Practice | Mobile view |
|---|---|
| ![Practice screen](docs/screenshots/practice.png) | ![Mobile view](docs/screenshots/mobile.png) |

## Features

- AI tutor chat with translation, pronunciation and tips
- Multiple saved chats with conversation context
- German audio playback, plus German and English voice input (in supported browsers)
- Beginner, Elementary and Intermediate levels
- "My Words" vocabulary list
- AI-generated quizzes with three difficulty levels
- Fill-in-the-blank and translation exercises with feedback
- User accounts with private chats and words
- Responsive layout with a slide-in chat history on mobile

## Tech stack

| Area | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS, Web Speech API |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| AI | Google Gemini API |
| Database | PostgreSQL (Neon), SQLite for local development |
| Security | Argon2 password hashing, JWT authentication |
| Hosting | Vercel (frontend), Render (backend) |

## How it works

```text
React (Vercel) -> FastAPI (Render) -> Gemini API
                                   -> PostgreSQL (Neon)
```

API keys stay on the backend and are never sent to the browser.

## Run locally

You need Node.js, Python 3.10 or newer, and a Gemini API key. The commands below are for Windows PowerShell.

**Backend**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `backend/.env`:

```text
GEMINI_API_KEY=your-key
SECRET_KEY=a-long-random-string
```

```powershell
fastapi dev main.py
```

**Frontend** (in a second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Limitations and planned work

- AI replies can contain mistakes.
- Request rate limiting is not yet added.
- Quiz scores and learning progress are not yet saved.
- Automated tests are not yet added.
