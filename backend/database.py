from sqlalchemy import JSON, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

engine = create_engine("sqlite:///deutschbuddy.db")

class Base(DeclarativeBase):
    pass

class Word(Base):
    __tablename__ = "words"
    german: Mapped[str] = mapped_column(primary_key=True)
    english: Mapped[str]
class ChatMessage(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    sender: Mapped[str]
    text: Mapped[str]
    card: Mapped[dict | None] = mapped_column(JSON)
    
Base.metadata.create_all(engine)