"""
Ollama-Powered Fake News Detection Bot
Uses local LLM via Ollama API to analyze news articles.
"""
import requests
import json
import re

# Configuration - Use Docker service name (ollama) instead of localhost
OLLAMA_URL = "http://ollama:11434"
OLLAMA_MODEL = "llama3.2"  # Change to your preferred model: mistral, gemma, etc.


def call_ollama(prompt: str) -> str:
    """Call the Ollama API and return the response text."""
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 150
                }
            },
            timeout=25
        )
        response.raise_for_status()
        return response.json().get("response", "")
    except Exception as e:
        print(f"Ollama error: {e}")
        return ""


def parse_response(response: str) -> dict:
    """Parse the LLM response to extract is_fake and confidence."""
    response_lower = response.lower()
    
    if "verdict: fake" in response_lower or "classification: fake" in response_lower:
        is_fake = True
    elif "verdict: real" in response_lower or "classification: real" in response_lower:
        is_fake = False
    elif "this is fake" in response_lower or "appears to be fake" in response_lower:
        is_fake = True
    elif "this is real" in response_lower or "appears to be real" in response_lower:
        is_fake = False
    else:
        fake_count = response_lower.count("fake") + response_lower.count("misinformation")
        real_count = response_lower.count("real") + response_lower.count("legitimate")
        is_fake = fake_count > real_count
    
    confidence = 0.75
    confidence_match = re.search(r'(\d{1,3})%?\s*(confident|confidence)', response_lower)
    if confidence_match:
        confidence = min(int(confidence_match.group(1)) / 100, 1.0)
    elif "highly likely" in response_lower:
        confidence = 0.9
    elif "likely" in response_lower:
        confidence = 0.75
    elif "possibly" in response_lower:
        confidence = 0.6
    
    return {"is_fake": is_fake, "confidence": confidence}


def analyze(article_title: str, article_content: str) -> dict:
    """Analyze a news article using Ollama LLM."""
    
    prompt = f"""You are a fake news detection expert. Analyze this news article.

TITLE: {article_title}

CONTENT: {article_content[:1500]}

Respond with:
- VERDICT: FAKE or REAL
- CONFIDENCE: percentage
- REASON: one sentence

Keep response brief."""

    response = call_ollama(prompt)
    
    if not response:
        return fallback_analyze(article_title, article_content)
    
    return parse_response(response)


def fallback_analyze(article_title: str, article_content: str) -> dict:
    """Fallback when Ollama is unavailable."""
    fake_keywords = ['shocking', 'unbelievable', 'miracle', 'secret', 'conspiracy']
    text = (article_title + ' ' + article_content).lower()
    
    score = sum(1 for k in fake_keywords if k in text)
    return {"is_fake": score >= 2, "confidence": min(0.5 + score * 0.1, 0.9)}
