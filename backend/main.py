from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import errors, types
from pydantic import BaseModel

load_dotenv()
client = genai.Client()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TUTOR_PROMPT = (
    "You are DeutschBuddy, a friendly German tutor for beginners. "
    "Reply briefly in simple English and German. "
    "Gently correct mistakes and explain them."
)

class ChatRequest(BaseModel):
    message: str

@app.post("/api/chat")
async def chat(request: ChatRequest):
    try:
        response = await client.aio.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=request.message,
            config=types.GenerateContentConfig(
                system_instruction=TUTOR_PROMPT
            ),
        )
    except errors.APIError as error:
        print(error)
        raise HTTPException(status_code=502, detail="AI service error")

    return {"reply": response.text}