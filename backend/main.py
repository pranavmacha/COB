from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import redis.asyncio as redis
from dotenv import load_dotenv
import os

from database import engine, Base
from routers import teams, bots, competitions, questions, leaderboard

load_dotenv()

# Create database tables
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    Base.metadata.create_all(bind=engine)
    
    # Initialize Redis connection
    app.state.redis = redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379"),
        decode_responses=True
    )
    
    yield
    
    # Shutdown
    await app.state.redis.close()


app = FastAPI(
    title="Bot Arena",
    description="Fake News Detection Competition Portal",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(teams.router, prefix="/api/teams", tags=["Teams"])
app.include_router(bots.router, prefix="/api/bots", tags=["Bots"])
app.include_router(competitions.router, prefix="/api/competitions", tags=["Competitions"])
app.include_router(questions.router, prefix="/api/questions", tags=["Questions"])
app.include_router(leaderboard.router, prefix="/api/leaderboard", tags=["Leaderboard"])


@app.get("/")
def root():
    return {
        "name": "Bot Arena API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
