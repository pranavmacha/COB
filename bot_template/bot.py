"""
Fake News Detection Bot
This is your bot's entry point. Modify this file with your detection logic.
"""


def analyze(article_title: str, article_content: str) -> dict:
    """
    Analyze a news article and determine if it's fake or real.
    
    Args:
        article_title: The headline of the news article
        article_content: The full text content of the article
    
    Returns:
        dict containing:
            - is_fake (bool): True if fake news, False if real news
            - confidence (float, optional): Your confidence score (0.0 to 1.0)
    
    Example return:
        {"is_fake": True, "confidence": 0.85}
    """
    
    # === Your detection logic goes here! ===
    
    # Example: Simple keyword-based detection
    fake_keywords = [
        'shocking', 'unbelievable', 'you won\'t believe',
        'miracle', 'secret', 'conspiracy', 'exposed',
        'breaking', 'they don\'t want you to know'
    ]
    
    # Combine title and content for analysis
    text = (article_title + ' ' + article_content).lower()
    
    # Count fake news indicators
    fake_score = 0
    for keyword in fake_keywords:
        if keyword in text:
            fake_score += 1
    
    # All caps in title is suspicious
    if sum(1 for c in article_title if c.isupper()) > len(article_title) * 0.5:
        fake_score += 1
    
    # Multiple exclamation marks
    if article_title.count('!') >= 2:
        fake_score += 1
    
    # Very short content is suspicious
    if len(article_content) < 200:
        fake_score += 0.5
    
    # Make prediction
    is_fake = fake_score >= 2
    confidence = min(1.0, fake_score * 0.2)
    
    return {
        "is_fake": is_fake,
        "confidence": confidence
    }


# For local testing
if __name__ == "__main__":
    # Test with a sample fake news article
    test_title = "SHOCKING: Scientists Discover Miracle Cure They Don't Want You To Know!"
    test_content = """
    In an unbelievable revelation that has shocked the medical community, 
    a secret group of researchers has allegedly discovered a miracle cure 
    for all diseases. The conspiracy to hide this from the public has been 
    exposed by anonymous sources. You won't believe what happens next!
    """
    
    result = analyze(test_title, test_content)
    print(f"Title: {test_title}")
    print(f"Result: {result}")
    print(f"Prediction: {'FAKE' if result['is_fake'] else 'REAL'} (confidence: {result['confidence']:.2f})")
