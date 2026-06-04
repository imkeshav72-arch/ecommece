# 🛒 ShopAI — E-Commerce with Recommendation System

Full-stack e-commerce platform with AI-powered product recommendations, Python Flask backend, and HTML/CSS/JS frontend.

## Features
- 🛍️ Product catalog with categories & sorting
- 🤖 AI Recommendation Engine (tag + category + price similarity scoring)
- 🔥 Trending products (view-tracking based)
- 🛒 Cart with quantity controls
- 📦 Order placement & confirmation
- 📱 Fully responsive

## Structure
```
ecommerce/
├── backend/   app.py, requirements.txt
├── frontend/  index.html
└── README.md
```

## Quick Start
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py   # http://localhost:5000

cd frontend
python -m http.server 8080   # http://localhost:8080
```

## API Endpoints
| Method | Route | Description |
|--------|-------|-------------|
| GET | /api/products | List products |
| GET | /api/products/:id | Product detail + recommendations |
| GET | /api/recommend/trending | Trending products |
| GET | /api/recommend/similar/:id | Similar products |
| POST | /api/orders | Place order |

## Recommendation Algorithm
Scores products based on:
- Same category (+40 pts)
- Same brand (+20 pts)
- Tag overlap (+10 pts each)
- Similar price range (+15 pts)
- High rating boost (+rating × 3)
- Popularity (+review count)

## Tech Stack
Python 3.9+, Flask, SQLite, HTML5, CSS3, Vanilla JS
