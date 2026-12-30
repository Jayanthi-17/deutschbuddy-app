from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

engine = create_engine("sqlite:///deutschbuddy.db")

class Base(DeclarativeBase):
    pass

class Word(Base):
    __tablename__ = "words"
    german: Mapped[str] = mapped_column(primary_key=True)
    english: Mapped[str]

Base.metadata.create_all(engine)