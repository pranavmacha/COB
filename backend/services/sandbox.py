"""
Sandbox Runner Service (Simplified)
Executes participant's Python code in a restricted environment.
For production, this should be replaced with Docker-based isolation.
"""
import time
import asyncio
from typing import Dict, Any
from concurrent.futures import ThreadPoolExecutor
import traceback


# Maximum execution time in seconds
SANDBOX_TIMEOUT = 10

# Thread pool for running sandbox code
executor = ThreadPoolExecutor(max_workers=20)


# Restricted builtins - safe functions only
SAFE_BUILTINS = {
    'len': len,
    'str': str,
    'int': int,
    'float': float,
    'bool': bool,
    'list': list,
    'dict': dict,
    'set': set,
    'tuple': tuple,
    'range': range,
    'enumerate': enumerate,
    'zip': zip,
    'map': map,
    'filter': filter,
    'sorted': sorted,
    'reversed': reversed,
    'min': min,
    'max': max,
    'sum': sum,
    'abs': abs,
    'round': round,
    'any': any,
    'all': all,
    'True': True,
    'False': False,
    'None': None,
    'print': lambda *args: None,  # Disable print
}


def run_sandbox_code_sync(code: str, article_title: str, article_content: str) -> Dict[str, Any]:
    """
    Synchronously execute sandbox code.
    
    The participant's code must define a function called `analyze`:
    
    def analyze(article_title: str, article_content: str) -> dict:
        # Your logic here
        return {
            "is_fake": True,  # or False
            "confidence": 0.85  # optional, 0-1
        }
    """
    try:
        # Create a restricted global namespace
        safe_globals = {'__builtins__': SAFE_BUILTINS}
        
        # Execute the code to define the analyze function
        exec(code, safe_globals)
        
        # Check if analyze function was defined
        if 'analyze' not in safe_globals:
            return {
                "success": False,
                "error": "Code must define an 'analyze(article_title, article_content)' function",
                "answer": None,
                "confidence": None
            }
        
        # Call the analyze function
        analyze_func = safe_globals['analyze']
        result = analyze_func(article_title, article_content)
        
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
            "error": f"Execution error: {str(e)}",
            "answer": None,
            "confidence": None
        }


async def run_sandbox_code(
    code: str, 
    article_title: str, 
    article_content: str,
    timeout: float = SANDBOX_TIMEOUT
) -> Dict[str, Any]:
    """
    Async wrapper to run sandbox code with timeout.
    Returns dict with: success, answer, confidence, error, execution_time_ms
    """
    loop = asyncio.get_event_loop()
    start_time = time.perf_counter()
    
    try:
        # Run in thread pool with timeout
        result = await asyncio.wait_for(
            loop.run_in_executor(
                executor,
                run_sandbox_code_sync,
                code,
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
            "error": f"Execution timed out after {timeout} seconds",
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


# Example bot code template for participants
BOT_TEMPLATE = '''
def analyze(article_title, article_content):
    """
    Analyze a news article and determine if it's fake or real.
    
    Args:
        article_title (str): The title of the article
        article_content (str): The full content of the article
    
    Returns:
        dict: Must contain 'is_fake' (bool), optionally 'confidence' (float 0-1)
    """
    # Your logic here!
    # Example: Simple keyword-based detection
    
    fake_keywords = ['miracle', 'shocking', 'you won\\'t believe', 'secret', 'conspiracy']
    
    text = (article_title + ' ' + article_content).lower()
    
    fake_score = 0
    for keyword in fake_keywords:
        if keyword in text:
            fake_score = fake_score + 1
    
    is_fake = fake_score >= 2
    confidence = min(1.0, fake_score * 0.25)
    
    return {
        "is_fake": is_fake,
        "confidence": confidence
    }
'''
