from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from database import get_db
from models import Bot, Team
from schemas import BotCreate, BotUpdate, BotResponse, BotMode

router = APIRouter()


@router.post("/", response_model=BotResponse, status_code=status.HTTP_201_CREATED)
async def create_bot(
    team_id: int, 
    bot: BotCreate, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Register a new bot for a team"""
    # Check if team exists
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    # Check if team already has a bot (one bot per team for now)
    existing_bot = db.query(Bot).filter(Bot.team_id == team_id).first()
    if existing_bot:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team already has a bot registered. Update existing bot instead."
        )
    
    # Validate bot configuration based on mode
    if bot.mode == BotMode.GITHUB and not bot.github_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub mode requires github_url"
        )
    
    if bot.mode == BotMode.SANDBOX and not bot.sandbox_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sandbox mode requires sandbox_code"
        )
    
    if bot.mode == BotMode.WEBHOOK and not bot.webhook_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook mode requires webhook_url"
        )
    
    db_bot = Bot(
        team_id=team_id,
        name=bot.name,
        mode=bot.mode,
        github_url=bot.github_url,
        github_branch=bot.github_branch or "main",
        sandbox_code=bot.sandbox_code,
        webhook_url=bot.webhook_url
    )
    db.add(db_bot)
    db.commit()
    db.refresh(db_bot)
    
    # If GitHub mode, trigger background clone
    if bot.mode == BotMode.GITHUB and bot.github_url:
        background_tasks.add_task(
            clone_repo_background,
            bot.github_url,
            team_id,
            db_bot.id,
            bot.github_branch or "main"
        )
    
    return db_bot


async def clone_repo_background(github_url: str, team_id: int, bot_id: int, branch: str):
    """Background task to clone a GitHub repository"""
    try:
        from services.github_runner import prepare_bot
        result = await prepare_bot(github_url, team_id, bot_id, branch)
        print(f"Bot {bot_id} repo cloned: {result}")
    except Exception as e:
        print(f"Error cloning bot {bot_id} repo: {e}")


@router.get("/", response_model=List[BotResponse])
def list_bots(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all registered bots"""
    bots = db.query(Bot).offset(skip).limit(limit).all()
    return bots


@router.get("/{bot_id}", response_model=BotResponse)
def get_bot(bot_id: int, db: Session = Depends(get_db)):
    """Get a specific bot by ID"""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found"
        )
    return bot


@router.get("/team/{team_id}", response_model=BotResponse)
def get_team_bot(team_id: int, db: Session = Depends(get_db)):
    """Get the bot for a specific team"""
    bot = db.query(Bot).filter(Bot.team_id == team_id).first()
    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found for this team"
        )
    return bot


@router.put("/{bot_id}", response_model=BotResponse)
async def update_bot(
    bot_id: int, 
    bot_update: BotUpdate, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Update a bot's configuration"""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found"
        )
    
    if bot_update.name is not None:
        bot.name = bot_update.name
    if bot_update.github_url is not None:
        bot.github_url = bot_update.github_url
        bot.last_pulled_at = None  # Reset to trigger re-clone
    if bot_update.github_branch is not None:
        bot.github_branch = bot_update.github_branch
    if bot_update.sandbox_code is not None:
        bot.sandbox_code = bot_update.sandbox_code
    if bot_update.webhook_url is not None:
        bot.webhook_url = bot_update.webhook_url
    if bot_update.is_active is not None:
        bot.is_active = bot_update.is_active
    
    db.commit()
    db.refresh(bot)
    
    # If GitHub URL was updated, trigger re-clone
    if bot_update.github_url and bot.mode == BotMode.GITHUB.value:
        background_tasks.add_task(
            clone_repo_background,
            bot.github_url,
            bot.team_id,
            bot.id,
            bot.github_branch or "main"
        )
    
    return bot


@router.delete("/{bot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bot(bot_id: int, db: Session = Depends(get_db)):
    """Delete a bot"""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found"
        )
    
    # Delete responses first
    from models import Response
    db.query(Response).filter(Response.bot_id == bot_id).delete()
    
    # Delete the bot
    db.delete(bot)
    db.commit()
    
    # Optionally clean up the bot_repos folder
    import os
    import shutil
    bot_dir = os.path.join(os.path.dirname(__file__), '..', 'bot_repos', f'team_{bot.team_id}_bot_{bot.id}')
    if os.path.exists(bot_dir):
        shutil.rmtree(bot_dir)
    
    return None

@router.post("/{bot_id}/pull")
async def pull_bot_repo(bot_id: int, db: Session = Depends(get_db)):
    """Force pull latest code from GitHub for a bot and return file contents"""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found"
        )
    
    if bot.mode != BotMode.GITHUB.value or not bot.github_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bot is not in GitHub mode"
        )
    
    # Synchronous pull so we can return the code
    try:
        from services.github_runner import prepare_bot
        result = await prepare_bot(bot.github_url, bot.team_id, bot.id, bot.github_branch or "main")
        print(f"Bot {bot_id} repo cloned: {result}")
    except Exception as e:
        print(f"Error cloning bot {bot_id} repo: {e}")
        result = {"success": False, "message": str(e)}
    
    # Update last pulled timestamp
    bot.last_pulled_at = datetime.utcnow()
    db.commit()
    
    # Get file contents
    files = get_bot_files(bot.team_id, bot.id)
    
    return {
        "message": "Repository pulled",
        "bot_id": bot_id,
        "pull_result": result,
        "files": files
    }


@router.get("/{bot_id}/code")
def get_bot_code(bot_id: int, db: Session = Depends(get_db)):
    """Get the code files from a cloned bot repository"""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found"
        )
    
    files = get_bot_files(bot.team_id, bot.id)
    
    return {
        "bot_id": bot_id,
        "bot_name": bot.name,
        "files": files
    }


def get_bot_files(team_id: int, bot_id: int) -> list:
    """Read bot files from the cloned repository"""
    import os
    
    bot_dir = os.path.join(os.path.dirname(__file__), '..', 'bot_repos', f'team_{team_id}_bot_{bot_id}')
    files = []
    
    if not os.path.exists(bot_dir):
        return []
    
    # Files to read (prioritize important ones)
    priority_files = ['bot.py', 'requirements.txt', 'README.md', 'config.py', 'main.py']
    
    for filename in priority_files:
        filepath = os.path.join(bot_dir, filename)
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                files.append({
                    "name": filename,
                    "content": content[:5000],  # Limit content size
                    "size": len(content),
                    "truncated": len(content) > 5000
                })
            except:
                pass
    
    return files

