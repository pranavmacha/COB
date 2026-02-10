"""
Bot Runner Service
Coordinates running a competition round - sends questions to all bots and collects responses.
"""
import asyncio
import time
from typing import List, Dict, Any
from datetime import datetime
import json

from database import SessionLocal
from models import Response, BotMode
from services.github_runner import run_github_bot, prepare_bot
from routers.leaderboard import broadcast_leaderboard_update


def calculate_score(is_correct: bool, response_time_ms: int) -> float:
    """
    Calculate score for a response.
    - Correct answer: 100 points
    - Speed bonus: max 50 points, decreases with time
    """
    if not is_correct:
        return 0.0
    
    base_score = 100.0
    speed_bonus = max(0, 50 - (response_time_ms / 100))
    
    return base_score + speed_bonus


async def run_bot_on_question(bot: Dict[str, Any], question: Dict[str, Any]) -> dict:
    """Run a single bot on a single question. Bot and question are dicts."""
    
    mode = bot.get('mode', '')
    
    # GitHub mode - the primary mode
    if mode == BotMode.GITHUB or mode == "github":
        if not bot.get('github_url'):
            return {
                "success": False,
                "error": "No GitHub URL provided",
                "answer": None,
                "confidence": None,
                "execution_time_ms": 0
            }
        
        result = await run_github_bot(
            github_url=bot['github_url'],
            team_id=bot['team_id'],
            bot_id=bot['id'],
            article_title=question['article_title'],
            article_content=question['article_content'],
            branch=bot.get('github_branch') or "main",
            pull_latest=False,  # Don't pull on every question
            timeout=question.get('time_limit_seconds', 30)
        )
        return result
    
    # Sandbox mode (legacy)
    elif mode == BotMode.SANDBOX or mode == "sandbox":
        if not bot.get('sandbox_code'):
            return {
                "success": False,
                "error": "No sandbox code provided",
                "answer": None,
                "confidence": None,
                "execution_time_ms": 0
            }
        
        from services.sandbox import run_sandbox_code
        result = await run_sandbox_code(
            code=bot['sandbox_code'],
            article_title=question['article_title'],
            article_content=question['article_content'],
            timeout=question.get('time_limit_seconds', 30)
        )
        return result
    
    # Webhook mode
    elif mode == BotMode.WEBHOOK or mode == "webhook":
        if not bot.get('webhook_url'):
            return {
                "success": False,
                "error": "No webhook URL provided",
                "answer": None,
                "confidence": None,
                "execution_time_ms": 0
            }
        
        return await run_webhook_bot(
            webhook_url=bot['webhook_url'],
            question=question,
            timeout=question.get('time_limit_seconds', 30)
        )
    
    else:
        return {
            "success": False,
            "error": f"Unknown bot mode: {mode}",
            "answer": None,
            "confidence": None,
            "execution_time_ms": 0
        }


async def run_webhook_bot(webhook_url: str, question: Dict[str, Any], timeout: int = 30) -> Dict[str, Any]:
    """
    Send question to a bot's webhook and get response.
    Expected response: {"answer": boolean, "confidence": float}
    """
    import aiohttp
    
    start_time = time.time()
    
    payload = {
        "question_id": question['id'],
        "article_title": question['article_title'],
        "article_content": question['article_content'],
        "time_limit_seconds": timeout
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=payload, timeout=timeout) as response:
                if response.status != 200:
                    execution_time = int((time.time() - start_time) * 1000)
                    return {
                        "success": False,
                        "error": f"Webhook returned status {response.status}",
                        "answer": None,
                        "confidence": None,
                        "execution_time_ms": execution_time
                    }
                
                data = await response.json()
                execution_time = int((time.time() - start_time) * 1000)
                
                # validation
                if 'answer' not in data:
                    return {
                        "success": False,
                        "error": "Invalid response format: missing 'answer'",
                        "answer": None,
                        "confidence": None,
                        "execution_time_ms": execution_time
                    }
                
                return {
                    "success": True,
                    "answer": bool(data['answer']),
                    "confidence": float(data.get('confidence', 0.5)),
                    "execution_time_ms": execution_time
                }
                
    except asyncio.TimeoutError:
        execution_time = int((time.time() - start_time) * 1000)
        return {
            "success": False,
            "error": "Webhook request timed out",
            "answer": None,
            "confidence": None,
            "execution_time_ms": execution_time,
            "timed_out": True
        }
    except Exception as e:
        execution_time = int((time.time() - start_time) * 1000)
        return {
            "success": False,
            "error": f"Webhook error: {str(e)}",
            "answer": None,
            "confidence": None,
            "execution_time_ms": execution_time
        }


async def prepare_bots_for_round(bots: List[Dict[str, Any]]):
    """Pull latest code for all GitHub bots before the round starts"""
    
    tasks = []
    github_bots = []
    for bot in bots:
        mode = bot.get('mode', '')
        if (mode == BotMode.GITHUB or mode == "github") and bot.get('github_url'):
            tasks.append(prepare_bot(
                bot['github_url'],
                bot['team_id'],
                bot['id'],
                bot.get('github_branch') or "main"
            ))
            github_bots.append(bot)
    
    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for bot, result in zip(github_bots, results):
            if isinstance(result, Exception):
                print(f"Error preparing bot {bot['id']}: {result}")
            else:
                print(f"Bot {bot['id']} prepared: {result.get('message', 'OK')}")


async def run_round(round_id: int, questions: List[Dict[str, Any]], bots: List[Dict[str, Any]], redis_client):
    """
    Run a complete round - execute all bots on all questions and record responses.
    This runs in the background when a round is started.
    Questions and bots are passed as dicts (not ORM objects).
    """
    db = SessionLocal()
    
    try:
        # First, prepare all GitHub bots (pull latest code)
        print(f"Preparing {len(bots)} bots for round {round_id}...")
        await prepare_bots_for_round(bots)
        print("All bots prepared. Starting round...")
        
        for question in questions:
            print(f"Running question {question['id']}: {question['article_title'][:50]}...")
            
            # Run all bots on this question concurrently
            tasks = []
            for bot in bots:
                tasks.append(run_bot_on_question(bot, question))
            
            # Execute all bots in parallel
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Record responses
            for bot, result in zip(bots, results):
                if isinstance(result, Exception):
                    # Handle exception from asyncio.gather
                    response = Response(
                        bot_id=bot['id'],
                        question_id=question['id'],
                        answer=None,
                        confidence=None,
                        response_time_ms=0,
                        is_correct=False,
                        score=0.0,
                        error_message=str(result),
                        timed_out=False
                    )
                else:
                    # Normal result
                    is_correct = None
                    if result.get('answer') is not None:
                        is_correct = result['answer'] == question['is_fake']
                    
                    score = 0.0
                    if is_correct:
                        score = calculate_score(True, result.get('execution_time_ms', 0))
                    
                    response = Response(
                        bot_id=bot['id'],
                        question_id=question['id'],
                        answer=result.get('answer'),
                        confidence=result.get('confidence'),
                        response_time_ms=result.get('execution_time_ms', 0),
                        is_correct=is_correct,
                        score=score,
                        error_message=result.get('error'),
                        timed_out=result.get('timed_out', False)
                    )
                
                db.add(response)
            
            db.commit()
            
            # Broadcast leaderboard update after each question
            await broadcast_leaderboard_update(round_id)
            
            # Publish update to Redis for any other listeners
            if redis_client:
                try:
                    await redis_client.publish(
                        'leaderboard_updates',
                        json.dumps({
                            'round_id': round_id,
                            'question_id': question['id'],
                            'completed': True
                        })
                    )
                except:
                    pass
        
        # Round complete - final update
        print(f"Round {round_id} complete!")
        await broadcast_leaderboard_update(round_id)
        
    except Exception as e:
        print(f"Error running round: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        db.close()
