"""
GitHub Bot Cloner Service
Clones participant GitHub repositories and runs their bot code.
"""
import os
import shutil
import subprocess
import asyncio
import importlib.util
import sys
import time
from typing import Dict, Any, Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import traceback

# Directory to store cloned repos
BOTS_DIR = os.path.join(os.path.dirname(__file__), "..", "bot_repos")
os.makedirs(BOTS_DIR, exist_ok=True)

# Thread pool for running bot code
executor = ThreadPoolExecutor(max_workers=10)

# Timeout for bot execution
BOT_TIMEOUT = 30


def get_bot_dir(team_id: int, bot_id: int) -> str:
    """Get the directory path for a bot's cloned repo"""
    return os.path.join(BOTS_DIR, f"team_{team_id}_bot_{bot_id}")


def clone_or_pull_repo(github_url: str, team_id: int, bot_id: int, branch: str = "main") -> Dict[str, Any]:
    """
    Clone a GitHub repository or pull latest changes if already cloned.
    
    Args:
        github_url: GitHub repository URL (https://github.com/user/repo)
        team_id: Team ID for directory naming
        bot_id: Bot ID for directory naming
        branch: Git branch to checkout
    
    Returns:
        dict with success, message, and path
    """
    bot_dir = get_bot_dir(team_id, bot_id)
    
    try:
        if os.path.exists(bot_dir):
            # Pull latest changes
            result = subprocess.run(
                ["git", "pull", "origin", branch],
                cwd=bot_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            if result.returncode != 0:
                # If pull fails, try fresh clone
                shutil.rmtree(bot_dir)
                return clone_or_pull_repo(github_url, team_id, bot_id, branch)
            
            return {
                "success": True,
                "message": "Repository updated",
                "path": bot_dir
            }
        else:
            # Clone the repository
            result = subprocess.run(
                ["git", "clone", "--depth", "1", "-b", branch, github_url, bot_dir],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode != 0:
                return {
                    "success": False,
                    "message": f"Clone failed: {result.stderr}",
                    "path": None
                }
            
            return {
                "success": True,
                "message": "Repository cloned",
                "path": bot_dir
            }
            
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "message": "Git operation timed out",
            "path": None
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Error: {str(e)}",
            "path": None
        }


def install_requirements(bot_dir: str) -> Dict[str, Any]:
    """
    Install requirements.txt if it exists in the bot directory.
    """
    req_file = os.path.join(bot_dir, "requirements.txt")
    
    if not os.path.exists(req_file):
        return {"success": True, "message": "No requirements.txt found"}
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", req_file, "--quiet"],
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes max for installing deps
        )
        
        if result.returncode != 0:
            return {
                "success": False,
                "message": f"Failed to install requirements: {result.stderr}"
            }
        
        return {"success": True, "message": "Requirements installed"}
        
    except subprocess.TimeoutExpired:
        return {"success": False, "message": "Requirements installation timed out"}
    except Exception as e:
        return {"success": False, "message": f"Error: {str(e)}"}


def run_bot_sync(bot_dir: str, article_title: str, article_content: str) -> Dict[str, Any]:
    """
    Run the bot's analyze function synchronously.
    
    The bot must have a bot.py file with an analyze(article_title, article_content) function.
    """
    bot_file = os.path.join(bot_dir, "bot.py")
    
    if not os.path.exists(bot_file):
        return {
            "success": False,
            "error": "bot.py not found in repository",
            "answer": None,
            "confidence": None
        }
    
    try:
        # Load the bot module dynamically
        spec = importlib.util.spec_from_file_location("bot", bot_file)
        bot_module = importlib.util.module_from_spec(spec)
        
        # Add bot directory to path for local imports
        sys.path.insert(0, bot_dir)
        
        try:
            spec.loader.exec_module(bot_module)
        finally:
            sys.path.remove(bot_dir)
        
        # Check for analyze function
        if not hasattr(bot_module, 'analyze'):
            return {
                "success": False,
                "error": "bot.py must define an 'analyze(article_title, article_content)' function",
                "answer": None,
                "confidence": None
            }
        
        # Call the analyze function
        result = bot_module.analyze(article_title, article_content)
        
        # Validate result
        if not isinstance(result, dict):
            return {
                "success": False,
                "error": "analyze() must return a dictionary",
                "answer": None,
                "confidence": None
            }
        
        is_fake = result.get('is_fake')
        if is_fake is None:
            return {
                "success": False,
                "error": "Result must contain 'is_fake' key (True or False)",
                "answer": None,
                "confidence": None
            }
        
        return {
            "success": True,
            "error": None,
            "answer": bool(is_fake),
            "confidence": result.get('confidence')
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Bot execution error: {str(e)}\n{traceback.format_exc()}",
            "answer": None,
            "confidence": None
        }


async def run_github_bot(
    github_url: str,
    team_id: int,
    bot_id: int,
    article_title: str,
    article_content: str,
    branch: str = "main",
    pull_latest: bool = True,
    timeout: float = BOT_TIMEOUT
) -> Dict[str, Any]:
    """
    Full pipeline to run a GitHub-based bot:
    1. Clone/pull the repository
    2. Install requirements (if needed)
    3. Run the bot's analyze function
    
    Returns dict with: success, answer, confidence, error, execution_time_ms
    """
    loop = asyncio.get_event_loop()
    start_time = time.perf_counter()
    bot_dir = get_bot_dir(team_id, bot_id)
    
    try:
        # Step 1: Clone or pull repo (if needed)
        if pull_latest or not os.path.exists(bot_dir):
            clone_result = await loop.run_in_executor(
                executor,
                clone_or_pull_repo,
                github_url,
                team_id,
                bot_id,
                branch
            )
            
            if not clone_result["success"]:
                return {
                    "success": False,
                    "error": clone_result["message"],
                    "answer": None,
                    "confidence": None,
                    "execution_time_ms": int((time.perf_counter() - start_time) * 1000)
                }
        
        # Step 2: Run the bot with timeout
        result = await asyncio.wait_for(
            loop.run_in_executor(
                executor,
                run_bot_sync,
                bot_dir,
                article_title,
                article_content
            ),
            timeout=timeout
        )
        
        end_time = time.perf_counter()
        result['execution_time_ms'] = int((end_time - start_time) * 1000)
        return result
        
    except asyncio.TimeoutError:
        end_time = time.perf_counter()
        return {
            "success": False,
            "error": f"Bot execution timed out after {timeout} seconds",
            "answer": None,
            "confidence": None,
            "execution_time_ms": int((end_time - start_time) * 1000),
            "timed_out": True
        }
    except Exception as e:
        end_time = time.perf_counter()
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "answer": None,
            "confidence": None,
            "execution_time_ms": int((end_time - start_time) * 1000)
        }


async def prepare_bot(github_url: str, team_id: int, bot_id: int, branch: str = "main") -> Dict[str, Any]:
    """
    Pre-clone a bot repository and install its requirements.
    Call this when a bot is registered/updated.
    """
    loop = asyncio.get_event_loop()
    
    # Clone the repo
    clone_result = await loop.run_in_executor(
        executor,
        clone_or_pull_repo,
        github_url,
        team_id,
        bot_id,
        branch
    )
    
    if not clone_result["success"]:
        return clone_result
    
    # Install requirements
    install_result = await loop.run_in_executor(
        executor,
        install_requirements,
        clone_result["path"]
    )
    
    return {
        "success": install_result["success"],
        "message": f"{clone_result['message']}. {install_result['message']}",
        "path": clone_result["path"]
    }
