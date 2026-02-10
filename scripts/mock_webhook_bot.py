import uvicorn
from fastapi import FastAPI, Request
import random
import time

app = FastAPI()

@app.post("/webhook")
async def analyze_news(request: Request):
    data = await request.json()
    print(f"Received question: {data.get('article_title')}")
    
    # Simulate processing time
    time.sleep(0.5)
    
    # Random response
    is_fake = random.choice([True, False])
    confidence = random.uniform(0.7, 0.99)
    
    return {
        "answer": is_fake,
        "confidence": confidence
    }

if __name__ == "__main__":
    print("Starting Mock Webhook Bot on http://localhost:8001")
    uvicorn.run(app, host="0.0.0.0", port=8001)
