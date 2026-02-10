from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime
import json
import asyncio

from database import get_db, SessionLocal
from models import Response, Bot, Team, Question
from schemas import LeaderboardEntry, LeaderboardResponse

router = APIRouter()


def calculate_leaderboard(db: Session, round_id: int = None) -> List[LeaderboardEntry]:
    """Calculate leaderboard from responses"""
    
    # Check if there are any responses first
    response_count = db.query(Response).count()
    if response_count == 0:
        return []
    
    query = db.query(
        Bot.id.label('bot_id'),
        Bot.name.label('bot_name'),
        Team.id.label('team_id'),
        Team.name.label('team_name'),
        func.coalesce(func.sum(Response.score), 0).label('total_score'),
        func.count(Response.id).filter(Response.is_correct == True).label('correct_answers'),
        func.count(Response.id).label('total_answers'),
        func.coalesce(func.avg(Response.response_time_ms), 0).label('avg_response_time')
    ).join(
        Team, Bot.team_id == Team.id
    ).join(
        Response, Response.bot_id == Bot.id
    )
    
    if round_id:
        query = query.join(
            Question, Response.question_id == Question.id
        ).filter(Question.round_id == round_id)
    
    results = query.group_by(
        Bot.id, Bot.name, Team.id, Team.name
    ).order_by(
        func.sum(Response.score).desc()
    ).all()
    
    entries = []
    for rank, row in enumerate(results, 1):
        entries.append(LeaderboardEntry(
            rank=rank,
            team_id=row.team_id,
            team_name=row.team_name,
            bot_name=row.bot_name,
            total_score=float(row.total_score or 0),
            correct_answers=int(row.correct_answers or 0),
            total_answers=int(row.total_answers or 0),
            avg_response_time_ms=float(row.avg_response_time or 0)
        ))
    
    return entries


@router.get("/", response_model=LeaderboardResponse)
def get_leaderboard(round_id: int = None, db: Session = Depends(get_db)):
    """Get the current leaderboard"""
    entries = calculate_leaderboard(db, round_id)
    return LeaderboardResponse(
        entries=entries,
        round_id=round_id,
        updated_at=datetime.utcnow()
    )


@router.get("/round/{round_id}", response_model=LeaderboardResponse)
def get_round_leaderboard(round_id: int, db: Session = Depends(get_db)):
    """Get leaderboard for a specific round"""
    entries = calculate_leaderboard(db, round_id)
    return LeaderboardResponse(
        entries=entries,
        round_id=round_id,
        updated_at=datetime.utcnow()
    )


# WebSocket connections for real-time updates
active_connections: List[WebSocket] = []


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time leaderboard updates"""
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        while True:
            # Keep connection alive and listen for client messages
            data = await websocket.receive_text()
            
            # Client can request immediate update
            if data == "refresh":
                db = SessionLocal()
                try:
                    entries = calculate_leaderboard(db)
                    response = LeaderboardResponse(
                        entries=entries,
                        round_id=None,
                        updated_at=datetime.utcnow()
                    )
                    await websocket.send_text(response.model_dump_json())
                finally:
                    db.close()
                    
    except WebSocketDisconnect:
        active_connections.remove(websocket)


async def broadcast_leaderboard_update(round_id: int = None):
    """Broadcast leaderboard update to all connected clients"""
    if not active_connections:
        return
    
    db = SessionLocal()
    try:
        entries = calculate_leaderboard(db, round_id)
        response = LeaderboardResponse(
            entries=entries,
            round_id=round_id,
            updated_at=datetime.utcnow()
        )
        message = response.model_dump_json()
        
        for connection in active_connections:
            try:
                await connection.send_text(message)
            except:
                # Connection might be closed
                pass
    finally:
        db.close()
