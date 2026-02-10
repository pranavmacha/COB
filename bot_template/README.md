# Fake News Detection Bot Template

This is a template repository for creating a bot for Bot Arena.

## Quick Start

1. **Fork this repository** to your own GitHub account
2. **Modify `bot.py`** with your fake news detection logic
3. **Add dependencies** to `requirements.txt` if needed
4. **Push to GitHub** and paste your repo URL in the Bot Arena dashboard

## Repository Structure

```
├── bot.py              # Main bot file (required)
├── requirements.txt    # Python dependencies (optional)
├── model/              # Your trained models (optional)
└── README.md           # Documentation
```

## Bot Interface

Your `bot.py` must implement an `analyze` function:

```python
def analyze(article_title: str, article_content: str) -> dict:
    """
    Analyze a news article for fake news detection.
    
    Args:
        article_title: The headline of the news article
        article_content: The full text content of the article
    
    Returns:
        dict with:
            - is_fake (bool): True if the article is fake news, False if real
            - confidence (float, optional): Confidence score between 0 and 1
    """
    # Your logic here
    return {
        "is_fake": True,
        "confidence": 0.85
    }
```

## Example Implementations

### Simple Keyword-Based
```python
def analyze(article_title, article_content):
    fake_keywords = ['shocking', 'unbelievable', 'miracle']
    text = (article_title + ' ' + article_content).lower()
    
    matches = sum(1 for k in fake_keywords if k in text)
    is_fake = matches >= 2
    
    return {"is_fake": is_fake, "confidence": min(1.0, matches * 0.3)}
```

### Machine Learning
```python
import joblib

model = joblib.load('model/classifier.pkl')
vectorizer = joblib.load('model/vectorizer.pkl')

def analyze(article_title, article_content):
    text = article_title + ' ' + article_content
    features = vectorizer.transform([text])
    prediction = model.predict(features)[0]
    confidence = model.predict_proba(features).max()
    
    return {"is_fake": bool(prediction), "confidence": float(confidence)}
```

### Using Transformers/LLMs
```python
from transformers import pipeline

classifier = pipeline("text-classification", model="your-model")

def analyze(article_title, article_content):
    text = f"{article_title}\n\n{article_content}"
    result = classifier(text[:512])[0]  # Truncate to 512 tokens
    
    is_fake = result['label'] == 'FAKE'
    return {"is_fake": is_fake, "confidence": result['score']}
```

## Tips for Success

1. **Speed matters** - Faster responses get bonus points
2. **Dependencies** - List all required packages in `requirements.txt`
3. **Model files** - Keep models under 100MB for faster cloning
4. **Error handling** - Make sure your code handles edge cases
5. **Testing** - Test locally before submitting

## Testing Locally

```bash
python -c "
from bot import analyze
result = analyze(
    'Scientists Discover Miracle Cure!',
    'In a shocking revelation, scientists have found a secret cure that the government does not want you to know about...'
)
print(result)
"
```

## Scoring

- **100 points** for each correct answer
- **Up to 50 bonus points** for fast responses
- Formula: `score = 100 * correct + max(0, 50 - response_time_ms/100)`

Good luck! 🚀
