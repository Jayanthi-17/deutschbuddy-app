from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import errors, types
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from database import ChatMessage, Word, engine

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
    "You are DeutschBuddy, a German tutor for beginners. "
    "german: the user's message in correct German. "
    "pronunciation: how to say it, using easy English sounds. "
    "english: its meaning in English. "
    "answer_german: a short reply to the user in simple German. "
    "answer_english: that reply in English. "
    "tip: one short tip or correction in English, or an empty string. "
    "Use plain text."
    " Give a tip only if it directly applies to this message; otherwise use an empty string."
    " Include der, die or das before a single German noun."
)

class Message(BaseModel):
    sender: str
    text: str

class ChatRequest(BaseModel):
    message: str
    history: list[Message] = []
class TutorReply(BaseModel):
    german: str
    pronunciation: str
    english: str
    answer_german: str
    answer_english: str
    tip: str

def save_chat(user_text, card):
    with Session(engine) as db:
        db.add(ChatMessage(sender="user", text=user_text))
        db.add(ChatMessage(
            sender="bot",
            text=f"{card['answer_german']} ({card['answer_english']})",
            card={**card, "said": user_text},
        ))
        db.commit()

@app.post("/api/chat")
async def chat(request: ChatRequest):
    contents = []
    for old in request.history:
        role = "user" if old.sender == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part(text=old.text)])
        )
    contents.append(
        types.Content(role="user", parts=[types.Part(text=request.message)])
    )
    try:
        response = await client.aio.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=TUTOR_PROMPT,
                response_mime_type="application/json",
                response_schema=TutorReply,
            ),
        )
    except errors.APIError as error:
        print(error)
        raise HTTPException(status_code=502, detail="AI service error")

    if response.parsed is None:
        raise HTTPException(status_code=502, detail="Bad AI reply")
    card = response.parsed.model_dump()
    save_chat(request.message, card)
    return card

class WordData(BaseModel):
    german: str
    english: str

@app.get("/api/words")
def get_words():
    with Session(engine) as db:
        return [
            {"german": w.german, "english": w.english}
            for w in db.scalars(select(Word))
        ]

@app.post("/api/words")
def add_word(data: WordData):
    with Session(engine) as db:
        db.add(Word(german=data.german, english=data.english))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()  # already saved
    return data

@app.get("/api/messages")
def get_messages():
    with Session(engine) as db:
        rows = db.scalars(select(ChatMessage).order_by(ChatMessage.id))
        return [
            {"sender": m.sender, "text": m.text, "card": m.card}
            for m in rows
        ]