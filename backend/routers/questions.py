from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from models import Question, Round
from schemas import QuestionCreate, QuestionResponse

router = APIRouter()


@router.post("/{round_id}", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
def create_question(round_id: int, question: QuestionCreate, db: Session = Depends(get_db)):
    """Add a question (news article) to a round"""
    # Check if round exists
    round_obj = db.query(Round).filter(Round.id == round_id).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
    
    # Auto-generate title if missing
    title = question.article_title
    if not title:
        # Use first 50 chars of content
        title = (question.article_content[:50] + '...') if len(question.article_content) > 50 else question.article_content

    db_question = Question(
        round_id=round_id,
        article_title=title,
        article_content=question.article_content,
        article_source=question.article_source,
        is_fake=question.is_fake,
        time_limit_seconds=question.time_limit_seconds
    )
    db.add(db_question)
    db.commit()
    db.refresh(db_question)
    return db_question


@router.post("/{round_id}/bulk", response_model=List[QuestionResponse])
def bulk_create_questions(round_id: int, questions: List[QuestionCreate], db: Session = Depends(get_db)):
    """Bulk upload questions to a round"""
    # Check if round exists
    round_obj = db.query(Round).filter(Round.id == round_id).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
    
    db_questions = []
    for q in questions:
        # Auto-generate title if missing
        title = q.article_title
        if not title:
            title = (q.article_content[:50] + '...') if len(q.article_content) > 50 else q.article_content

        db_question = Question(
            round_id=round_id,
            article_title=title,
            article_content=q.article_content,
            article_source=q.article_source,
            is_fake=q.is_fake,
            time_limit_seconds=q.time_limit_seconds
        )
        db.add(db_question)
        db_questions.append(db_question)
    
    db.commit()
    for q in db_questions:
        db.refresh(q)
    
    return db_questions


@router.get("/{round_id}", response_model=List[QuestionResponse])
def list_questions(round_id: int, db: Session = Depends(get_db)):
    """List all questions in a round"""
    questions = db.query(Question).filter(Question.round_id == round_id).all()
    return questions


@router.get("/detail/{question_id}", response_model=QuestionResponse)
def get_question(question_id: int, db: Session = Depends(get_db)):
    """Get a specific question"""
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question
