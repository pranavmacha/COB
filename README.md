# Bot Arena - Fake News Detection Competition Portal

A competition platform where college participants create AI bots to detect fake news.

## Quick Start

### 1. Start Database & Redis
```bash
docker-compose up -d
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn main:app --reload
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## Project Structure
```
COB/
├── docker-compose.yml     # PostgreSQL + Redis
├── backend/               # FastAPI backend
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── routers/
│   └── services/
└── frontend/              # React frontend
    └── src/
```
