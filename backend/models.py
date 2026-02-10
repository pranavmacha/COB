from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import enum


class BotMode(str, enum.Enum):
    SANDBOX = "sandbox"       # Legacy: inline code (deprecated)
    WEBHOOK = "webhook"       # External webhook URL
    GITHUB = "github"         # GitHub repository


class CompetitionStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class RoundStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"


class Team(Base):
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=True)  # For future auth
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    bots = relationship("Bot", back_populates="team")


class Bot(Base):
    __tablename__ = "bots"
    
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    name = Column(String(100), nullable=False)
    mode = Column(String(20), default=BotMode.GITHUB)
    
    # For GitHub mode - the repo URL
    github_url = Column(String(500), nullable=True)
    github_branch = Column(String(100), default="main")
    last_pulled_at = Column(DateTime(timezone=True), nullable=True)
    
    # For sandbox mode - the Python code (legacy)
    sandbox_code = Column(Text, nullable=True)
    
    # For webhook mode
    webhook_url = Column(String(500), nullable=True)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    team = relationship("Team", back_populates="bots")
    responses = relationship("Response", back_populates="bot")


class Competition(Base):
    __tablename__ = "competitions"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), default=CompetitionStatus.DRAFT)
    current_round = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    rounds = relationship("Round", back_populates="competition")


class Round(Base):
    __tablename__ = "rounds"
    
    id = Column(Integer, primary_key=True, index=True)
    competition_id = Column(Integer, ForeignKey("competitions.id"), nullable=False)
    round_number = Column(Integer, nullable=False)
    name = Column(String(100), nullable=True)
    status = Column(String(20), default=RoundStatus.PENDING)
    time_limit_seconds = Column(Integer, default=30)
    start_time = Column(DateTime(timezone=True), nullable=True)
    end_time = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    competition = relationship("Competition", back_populates="rounds")
    questions = relationship("Question", back_populates="round")


class Question(Base):
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    round_id = Column(Integer, ForeignKey("rounds.id"), nullable=False)
    
    # The news article
    article_title = Column(String(500), nullable=False)
    article_content = Column(Text, nullable=False)
    article_source = Column(String(200), nullable=True)
    
    # Ground truth
    is_fake = Column(Boolean, nullable=False)  # True = fake news, False = real news
    
    # Timing
    time_limit_seconds = Column(Integer, default=30)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    round = relationship("Round", back_populates="questions")
    responses = relationship("Response", back_populates="question")


class Response(Base):
    __tablename__ = "responses"
    
    id = Column(Integer, primary_key=True, index=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    
    # Bot's answer
    answer = Column(Boolean, nullable=True)  # True = bot says fake, False = bot says real
    confidence = Column(Float, nullable=True)  # Optional confidence score 0-1
    
    # Timing & scoring
    response_time_ms = Column(Integer, nullable=True)
    is_correct = Column(Boolean, nullable=True)
    score = Column(Float, default=0.0)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    timed_out = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    bot = relationship("Bot", back_populates="responses")
    question = relationship("Question", back_populates="responses")
