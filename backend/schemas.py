from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


# Enums
class BotMode(str, Enum):
    SANDBOX = "sandbox"   # Legacy: inline code
    WEBHOOK = "webhook"   # External webhook
    GITHUB = "github"     # GitHub repository


class CompetitionStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class RoundStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"


# Team Schemas
class TeamCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr


class TeamResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# Bot Schemas
class BotCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    mode: BotMode = BotMode.GITHUB
    github_url: Optional[str] = None      # GitHub repo URL
    github_branch: Optional[str] = "main" # Branch to use
    sandbox_code: Optional[str] = None    # Legacy
    webhook_url: Optional[str] = None


class BotUpdate(BaseModel):
    name: Optional[str] = None
    github_url: Optional[str] = None
    github_branch: Optional[str] = None
    sandbox_code: Optional[str] = None
    webhook_url: Optional[str] = None
    is_active: Optional[bool] = None


class BotResponse(BaseModel):
    id: int
    team_id: int
    name: str
    mode: str
    github_url: Optional[str] = None
    github_branch: Optional[str] = None
    sandbox_code: Optional[str] = None
    webhook_url: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_pulled_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# Competition Schemas
class CompetitionCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None


class CompetitionResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    status: str
    current_round: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# Round Schemas
class RoundCreate(BaseModel):
    round_number: int
    name: Optional[str] = None
    time_limit_seconds: int = 30


class RoundResponse(BaseModel):
    id: int
    competition_id: int
    round_number: int
    name: Optional[str]
    status: str
    time_limit_seconds: int
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    
    class Config:
        from_attributes = True


# Question Schemas
class QuestionCreate(BaseModel):
    article_title: Optional[str] = None
    article_content: str
    article_source: Optional[str] = None
    is_fake: bool
    time_limit_seconds: int = 30


class QuestionResponse(BaseModel):
    id: int
    round_id: int
    article_title: str
    article_content: str
    article_source: Optional[str]
    is_fake: bool
    time_limit_seconds: int
    
    class Config:
        from_attributes = True


# Question sent to bots (without ground truth)
class QuestionForBot(BaseModel):
    question_id: int
    round: int
    article_title: str
    article_content: str
    time_limit_seconds: int


# Response from bot
class BotAnswerSubmit(BaseModel):
    question_id: int
    answer: bool  # True = fake, False = real
    confidence: Optional[float] = Field(None, ge=0, le=1)


# Leaderboard
class LeaderboardEntry(BaseModel):
    rank: int
    team_id: int
    team_name: str
    bot_name: str
    total_score: float
    correct_answers: int
    total_answers: int
    avg_response_time_ms: float


class LeaderboardResponse(BaseModel):
    entries: List[LeaderboardEntry]
    round_id: Optional[int] = None
    updated_at: datetime


class QuestionResponseDetail(BaseModel):
    question_id: int
    article_title: str
    is_fake_ground_truth: bool
    bot_answer: Optional[bool]
    confidence: Optional[float]
    is_correct: Optional[bool]
    score: float
    response_time_ms: Optional[int]
    error_message: Optional[str]


class BotRoundResult(BaseModel):
    bot_id: int
    bot_name: str
    team_name: str
    total_score: float
    responses: List[QuestionResponseDetail]


class RoundResultResponse(BaseModel):
    round_id: int
    round_name: str
    results: List[BotRoundResult]
