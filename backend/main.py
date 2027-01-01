import os
import random
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google import genai
from google.genai import errors, types
from pwdlib import PasswordHash
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import Chat, ChatMessage, QuizQuestion, User, Word, engine

load_dotenv()
client = genai.Client()
app = FastAPI()
SECRET_KEY = os.environ["SECRET_KEY"]
bearer = HTTPBearer()
hasher = PasswordHash.recommended()
MODEL = "gemini-3.5-flash-lite"

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(","),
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

LEVELS = {
    "easy": "A1: basic words, greetings, numbers, colours",
    "medium": "A2: articles, verb forms, short sentences",
    "hard": "B1: cases, word order, past tense, subclauses",
}
TOPICS = ["food", "travel", "family", "work", "shopping", "time", "home"]

REPLY_STYLES = {
    "easy": "answer_german: at most 5 very simple words, present tense only.",
    "medium": "answer_german: one or two sentences of 8 to 12 words, "
              "and you may use the past tense (Perfekt).",
    "hard": "answer_german: two or three sentences with a subordinate clause "
            "using weil, dass or wenn, then a follow-up question.",
}

class ChatRequest(BaseModel):
    message: str
    chat_id: int | None = None
    level: str = "easy"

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

class Account(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=100)

class QuizItem(BaseModel):
    question: str
    options: list[str]
    answer: str
    explanation: str
    question_english: str

class QuizCheck(BaseModel):
    answer: str

def current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        data = jwt.decode(creds.credentials, SECRET_KEY, algorithms=["HS256"])
        return int(data["sub"])
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Please log in again")

def check_owner(chat_id, user_id):
    with Session(engine) as db:
        chat = db.get(Chat, chat_id)
        if chat is None or chat.user_id != user_id:
            raise HTTPException(status_code=404, detail="Chat not found")

async def ask_gemini(contents, schema, system=None):
    try:
        response = await client.aio.models.generate_content(
            model=MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
    except errors.APIError as error:
        print(error)
        raise HTTPException(status_code=502, detail="AI service error")
    return response.parsed

def load_messages(chat_id):
    with Session(engine) as db:
        query = (select(ChatMessage)
                 .where(ChatMessage.chat_id == chat_id)
                 .order_by(ChatMessage.id))
        return [
            {"sender": m.sender, "text": m.text, "card": m.card}
            for m in db.scalars(query)
        ]

def save_chat(user_id, chat_id, user_text, card):
    with Session(engine) as db:
        if chat_id is None:
            chat = Chat(user_id=user_id, title=user_text[:30])
            db.add(chat)
            db.flush()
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

@app.post("/api/chat")
async def chat(request: ChatRequest, user_id: int = Depends(current_user)):
    history = []
    if request.chat_id is not None:
        check_owner(request.chat_id, user_id)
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

    style = REPLY_STYLES.get(request.level, REPLY_STYLES["easy"])
    prompt = f"{TUTOR_PROMPT} {style}"
    reply = await ask_gemini(contents, TutorReply, prompt)
    if reply is None:
        raise HTTPException(status_code=502, detail="Bad AI reply")
    card = reply.model_dump()
    chat_id = save_chat(user_id, request.chat_id, request.message, card)
    return {**card, "chat_id": chat_id}

@app.get("/api/chats")
def get_chats(user_id: int = Depends(current_user)):
    with Session(engine) as db:
        query = select(Chat).where(Chat.user_id == user_id).order_by(Chat.id.desc())
        return [{"id": c.id, "title": c.title} for c in db.scalars(query)]

@app.get("/api/chats/{chat_id}/messages")
def get_messages(chat_id: int, user_id: int = Depends(current_user)):
    check_owner(chat_id, user_id)
    return load_messages(chat_id)

@app.get("/api/words")
def get_words(user_id: int = Depends(current_user)):
    with Session(engine) as db:
        query = select(Word).where(Word.user_id == user_id)
        return [{"german": w.german, "english": w.english}
                for w in db.scalars(query)]

@app.post("/api/words")
def add_word(data: WordData, user_id: int = Depends(current_user)):
    with Session(engine) as db:
        db.add(Word(user_id=user_id, german=data.german, english=data.english))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return data

@app.get("/api/quiz", dependencies=[Depends(current_user)])
async def new_question(level: str = "easy"):
    if level not in LEVELS:
        raise HTTPException(status_code=400, detail="Unknown level")

    with Session(engine) as db:
        asked = list(db.scalars(select(QuizQuestion.question)))
    seen = {q.lower().strip() for q in asked}

    for attempt in range(3):
        item = await ask_gemini(
            f"Create one German quiz question. Level {LEVELS[level]}. "
            f"Topic: {random.choice(TOPICS)}. Give 4 different options, "
            "exactly one correct. answer must copy that option exactly. "
            "Explain briefly in English. Plain text. "
            "Write question in German and question_english as its English "
            "translation, without revealing the answer. "
            f"Do not repeat these questions: {asked[-40:]}",
            QuizItem,
        )
        if (item is None or item.question.lower().strip() in seen
                or len(set(item.options)) != 4
                or item.answer not in item.options):
            continue

        check = await ask_gemini(
            f"Solve carefully: {item.question} Options: {item.options}. "
            "Copy the one correct option exactly. If none or several "
            "are correct, answer NONE.",
            QuizCheck,
        )
        if check is None or check.answer != item.answer:
            continue

        with Session(engine) as db:
            db.add(QuizQuestion(question=item.question))
            db.commit()
        random.shuffle(item.options)
        return item.model_dump()

    raise HTTPException(status_code=502, detail="No new question, try again")

EXERCISES = {
    "blank": "a German sentence with exactly one word replaced by ____",
    "translate": "a short English sentence to translate into German",
}

class Exercise(BaseModel):
    instruction: str
    instruction_german: str
    question: str
    english: str

class Answer(BaseModel):
    question: str = Field(max_length=500)
    answer: str = Field(min_length=1, max_length=200)

class Feedback(BaseModel):
    correct: bool
    correct_answer: str
    explanation: str

@app.get("/api/exercise", dependencies=[Depends(current_user)])
async def new_exercise(kind: str = "blank", level: str = "easy"):
    if kind not in EXERCISES or level not in LEVELS:
        raise HTTPException(status_code=400, detail="Unknown choice")
    item = await ask_gemini(
        f"Create {EXERCISES[kind]}. Level {LEVELS[level]}. "
        f"Topic: {random.choice(TOPICS)}. Give a short instruction in English. "
        "Also give that instruction in German as instruction_german. "
        "For a blank exercise, english is the full sentence meaning in English. "
        "For translation, english is an empty string. "
        "Do not reveal the German answer. Plain text.",
        Exercise,
    )
    if item is None:
        raise HTTPException(status_code=502, detail="Bad AI reply")
    return item.model_dump()

@app.post("/api/exercise/check", dependencies=[Depends(current_user)])
async def check_exercise(data: Answer):
    result = await ask_gemini(
        f"Exercise: {data.question}\nStudent answer: {data.answer}\n"
        "Judge it. Accept any valid answer, and accept ae, oe, ue, ss for "
        "German special letters. Explain briefly in English.",
        Feedback,
    )
    if result is None:
        raise HTTPException(status_code=502, detail="Bad AI reply")
    return result.model_dump()