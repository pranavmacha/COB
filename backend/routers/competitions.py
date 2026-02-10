from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from database import get_db
from models import Competition, Round, Question, Bot, Response, CompetitionStatus, RoundStatus
from schemas import CompetitionCreate, CompetitionResponse, RoundCreate, RoundResponse
from services.bot_runner import run_round

router = APIRouter()


@router.post("/", response_model=CompetitionResponse, status_code=status.HTTP_201_CREATED)
def create_competition(competition: CompetitionCreate, db: Session = Depends(get_db)):
    """Create a new competition"""
    db_competition = Competition(
        name=competition.name,
        description=competition.description
    )
    db.add(db_competition)
    db.commit()
    db.refresh(db_competition)
    return db_competition


@router.get("/", response_model=List[CompetitionResponse])
def list_competitions(db: Session = Depends(get_db)):
    """List all competitions"""
    return db.query(Competition).all()


@router.get("/{competition_id}", response_model=CompetitionResponse)
def get_competition(competition_id: int, db: Session = Depends(get_db)):
    """Get a specific competition"""
    competition = db.query(Competition).filter(Competition.id == competition_id).first()
    if not competition:
        raise HTTPException(status_code=404, detail="Competition not found")
    return competition


@router.post("/{competition_id}/rounds", response_model=RoundResponse)
def add_round(competition_id: int, round_data: RoundCreate, db: Session = Depends(get_db)):
    """Add a round to a competition"""
    competition = db.query(Competition).filter(Competition.id == competition_id).first()
    if not competition:
        raise HTTPException(status_code=404, detail="Competition not found")
    
    db_round = Round(
        competition_id=competition_id,
        round_number=round_data.round_number,
        name=round_data.name,
        time_limit_seconds=round_data.time_limit_seconds
    )
    db.add(db_round)
    db.commit()
    db.refresh(db_round)
    return db_round


@router.get("/{competition_id}/rounds", response_model=List[RoundResponse])
def list_rounds(competition_id: int, db: Session = Depends(get_db)):
    """List all rounds in a competition"""
    rounds = db.query(Round).filter(Round.competition_id == competition_id).all()
    return rounds


@router.post("/{competition_id}/start")
def start_competition(competition_id: int, db: Session = Depends(get_db)):
    """Start a competition"""
    competition = db.query(Competition).filter(Competition.id == competition_id).first()
    if not competition:
        raise HTTPException(status_code=404, detail="Competition not found")
    
    competition.status = CompetitionStatus.ACTIVE
    competition.current_round = 1
    db.commit()
    
    return {"message": "Competition started", "status": competition.status}


@router.post("/rounds/{round_id}/start")
async def start_round(
    round_id: int, 
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Start a round - this broadcasts questions to all active bots
    and collects their responses
    """
    round_obj = db.query(Round).filter(Round.id == round_id).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
    
    # Get all questions for this round
    questions = db.query(Question).filter(Question.round_id == round_id).all()
    if not questions:
        raise HTTPException(status_code=400, detail="No questions in this round")
    
    # Get all active bots
    bots = db.query(Bot).filter(Bot.is_active == True).all()
    if not bots:
        raise HTTPException(status_code=400, detail="No active bots registered")
    
    # Extract data as dicts BEFORE session closes (to avoid detached instance error)
    question_data = [{
        'id': q.id,
        'article_title': q.article_title,
        'article_content': q.article_content,
        'is_fake': q.is_fake,
        'time_limit_seconds': q.time_limit_seconds
    } for q in questions]
    
    bot_data = [{
        'id': b.id,
        'team_id': b.team_id,
        'name': b.name,
        'mode': b.mode,
        'github_url': b.github_url,
        'github_branch': b.github_branch,
        'sandbox_code': b.sandbox_code,
        'webhook_url': b.webhook_url
    } for b in bots]
    
    # Update round status
    round_obj.status = RoundStatus.ACTIVE
    round_obj.start_time = datetime.utcnow()
    db.commit()
    
    # Run the round in background (broadcasts questions to bots)
    background_tasks.add_task(
        run_round,
        round_id=round_id,
        questions=question_data,
        bots=bot_data,
        redis_client=request.app.state.redis
    )
    
    return {
        "message": f"Round {round_obj.round_number} started",
        "questions_count": len(questions),
        "bots_count": len(bots)
    }


    return {
        "message": f"Round {round_obj.round_number} started",
        "questions_count": len(questions),
        "bots_count": len(bots)
    }


@router.get("/rounds/{round_id}/results")
def get_round_results(round_id: int, db: Session = Depends(get_db)):
    """Get detailed results for a round"""
    round_obj = db.query(Round).filter(Round.id == round_id).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
        
    
    responses = db.query(Response).join(Question).filter(Question.round_id == round_id).all()
    
    # Organize by bot
    bot_results = {}
    
    for resp in responses:
        if resp.bot_id not in bot_results:
            bot_results[resp.bot_id] = {
                "bot_id": resp.bot_id,
                "bot_name": resp.bot.name,
                "team_name": resp.bot.team.name,
                "total_score": 0,
                "responses": []
            }
            
        bot_results[resp.bot_id]["responses"].append({
            "question_id": resp.question_id,
            "article_title": resp.question.article_title,
            "is_fake_ground_truth": resp.question.is_fake,
            "bot_answer": resp.answer,
            "confidence": resp.confidence,
            "is_correct": resp.is_correct,
            "score": resp.score,
            "response_time_ms": resp.response_time_ms,
            "error_message": resp.error_message
        })
        bot_results[resp.bot_id]["total_score"] += resp.score
        
    # Convert dict to list
    results_list = list(bot_results.values())
    
    # Sort by total score descending
    results_list.sort(key=lambda x: x["total_score"], reverse=True)
        
    return {
        "round_id": round_obj.id,
        "round_name": round_obj.name,
        "results": results_list
    }


@router.post("/rounds/{round_id}/end")
def end_round(round_id: int, db: Session = Depends(get_db)):
    """End a round and calculate final scores"""
    round_obj = db.query(Round).filter(Round.id == round_id).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
    
    round_obj.status = RoundStatus.COMPLETED
    round_obj.end_time = datetime.utcnow()
    db.commit()
    
    return {"message": f"Round {round_obj.round_number} ended"}


@router.delete("/rounds/{round_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_round(round_id: int, db: Session = Depends(get_db)):
    """Delete a round and all its questions/responses"""
    round_obj = db.query(Round).filter(Round.id == round_id).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
    
    # Manually delete related questions (cascade should handle responses, but let's be safe)
    # Get questions
    questions = db.query(Question).filter(Question.round_id == round_id).all()
    for q in questions:
        # Delete responses for each question
        db.query(Response).filter(Response.question_id == q.id).delete()
        db.delete(q)
        
    db.delete(round_obj)
    db.commit()
    
    return None
