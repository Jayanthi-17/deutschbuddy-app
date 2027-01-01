from sqlalchemy import JSON, ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

import os
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("DATABASE_URL", "sqlite:///deutschbuddy.db")
url = url.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(url, pool_pre_ping=True)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]

class Word(Base):
    __tablename__ = "user_words"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    german: Mapped[str] = mapped_column(primary_key=True)
    english: Mapped[str]

class Chat(Base):
    __tablename__ = "user_chats"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str]

class ChatMessage(Base):
    __tablename__ = "user_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(ForeignKey("user_chats.id"))
    sender: Mapped[str]
    text: Mapped[str]
    card: Mapped[dict | None] = mapped_column(JSON)

class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    question: Mapped[str] = mapped_column(unique=True)

Base.metadata.create_all(engine)