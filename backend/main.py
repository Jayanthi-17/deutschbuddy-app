import random
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import errors, types
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from database import Chat, ChatMessage, Word, engine,QuizQuestion,User
import os
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from pydantic import Field
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

load_dotenv()
client = genai.Client()
app = FastAPI()
SECRET_KEY = os.environ["SECRET_KEY"]
bearer = HTTPBearer()

def current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        data = jwt.decode(creds.credentials, SECRET_KEY, algorithms=["HS256"])
        return int(data["sub"])
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Please log in again")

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
    "tip: a short tip only if it directly applies, else an empty string. "
    "Include der, die or das before a single German noun. "
    "Use plain text."
)

class ChatRequest(BaseModel):
    message: str
    chat_id: int | None = None

class TutorReply(BaseModel):
    german: str
    pronunciation: str
    english: str
    answer_german: str
    answer_english: str
    tip: str

class WordData(BaseModel):
    german: str
    english: str

def load_messages(chat_id):
    with Session(engine) as db:
        query = (select(ChatMessage)
                 .where(ChatMessage.chat_id == chat_id)
                 .order_by(ChatMessage.id))
        return [
            {"sender": m.sender, "text": m.text, "card": m.card}
            for m in db.scalars(query)
        ]

def save_chat(chat_id, user_text, card):
    with Session(engine) as db:
        if chat_id is None:  # first message creates the chat
            chat = Chat(title=user_text[:30])
            db.add(chat)
            db.flush()  # gives the chat its id
            chat_id = chat.id
        db.add(ChatMessage(chat_id=chat_id, sender="user", text=user_text))
        db.add(ChatMessage(
            chat_id=chat_id,
            sender="bot",
            text=f"{card['answer_german']} ({card['answer_english']})",
            card={**card, "said": user_text},
        ))
        db.commit()
    return chat_id

@app.post("/api/chat", dependencies=[Depends(current_user)])
async def chat(request: ChatRequest):
    history = []
    if request.chat_id is not None:
        history = load_messages(request.chat_id)[-10:]

    contents = []
    for old in history:
        role = "user" if old["sender"] == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part(text=old["text"])])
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
    chat_id = save_chat(request.chat_id, request.message, card)
    return {**card, "chat_id": chat_id}

@app.get("/api/chats", dependencies=[Depends(current_user)])
def get_chats():
    with Session(engine) as db:
        rows = db.scalars(select(Chat).order_by(Chat.id.desc()))
        return [{"id": c.id, "title": c.title} for c in rows]

@app.get("/api/chats/{chat_id}/messages", dependencies=[Depends(current_user)])
def get_messages(chat_id: int):
    return load_messages(chat_id)

@app.get("/api/words", dependencies=[Depends(current_user)])
def get_words():
    with Session(engine) as db:
        return [
            {"german": w.german, "english": w.english}
            for w in db.scalars(select(Word))
        ]

@app.post("/api/words", dependencies=[Depends(current_user)])
def add_word(data: WordData):
    with Session(engine) as db:
        db.add(Word(german=data.german, english=data.english))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return data

LEVELS = {
    "easy": "A1: basic words, greetings, numbers, colours",
    "medium": "A2: articles, verb forms, short sentences",
    "hard": "B1: cases, word order, past tense, subclauses",
}
TOPICS = ["food", "travel", "family", "work", "shopping", "time", "home"]

class QuizItem(BaseModel):
    question: str
    options: list[str]
    answer: str
    explanation: str

class QuizCheck(BaseModel):
    answer: str

@app.get("/api/quiz", dependencies=[Depends(current_user)])
async def new_question(level: str = "easy"):
    if level not in LEVELS:
        raise HTTPException(status_code=400, detail="Unknown level")

    with Session(engine) as db:
        asked = list(db.scalars(select(QuizQuestion.question)))
    seen = {q.lower().strip() for q in asked}

    for attempt in range(3):
        prompt = (
            f"Create one German quiz question. Level {LEVELS[level]}. "
            f"Topic: {random.choice(TOPICS)}. Give 4 different options, "
            "exactly one correct. answer must copy that option exactly. "
            "Explain briefly in English. Plain text. "
            f"Do not repeat these questions: {asked[-40:]}"
        )
        try:
            response = await client.aio.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=QuizItem,
                ),
            )
        except errors.APIError as error:
            print(error)
            raise HTTPException(status_code=502, detail="AI service error")

        item = response.parsed
        if (item is None or item.question.lower().strip() in seen
                or len(set(item.options)) != 4
                or item.answer not in item.options):
            continue  # bad or repeated, so try again
        
        try:
            check = await client.aio.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=(f"Solve carefully: {item.question} Options: {item.options}. "
                          "Copy the one correct option exactly. If none or "
                          "several are correct, answer NONE."),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=QuizCheck,
                ),
            )
        except errors.APIError as error:
            print(error)
            raise HTTPException(status_code=502, detail="AI service error")

        if check.parsed is None or check.parsed.answer != item.answer:
            continue  # the two answers disagree
        
        with Session(engine) as db:
            db.add(QuizQuestion(question=item.question))
            db.commit()
        random.shuffle(item.options)
        return item.model_dump()

    raise HTTPException(status_code=502, detail="No new question, try again")

hasher = PasswordHash.recommended()

class Account(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=100)

@app.post("/api/register", status_code=201)
def register(data: Account):
    with Session(engine) as db:
        db.add(User(username=data.username.lower(),
                    password_hash=hasher.hash(data.password)))
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(status_code=409, detail="Username taken")
    return {"message": "Account created"}

@app.post("/api/login")
def login(data: Account):
    with Session(engine) as db:
        user = db.scalar(
            select(User).where(User.username == data.username.lower())
        )
    if user is None or not hasher.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    expires = datetime.now(timezone.utc) + timedelta(hours=12)
    token = jwt.encode({"sub": str(user.id), "exp": expires},
                       SECRET_KEY, algorithm="HS256")
    return {"token": token}