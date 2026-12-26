# Twiggy Genie

AI-Powered Food Ordering Platform Using Model Context Protocol (MCP).

## Project Overview

Twiggy Genie is an AI-powered food ordering platform that helps users discover restaurants, explore menus, manage carts, place orders, and track delivery status.

## Technology Stack

- Frontend: React, Vite, JavaScript, CSS
- Backend: Python, FastAPI
- MCP Integration: FastMCP
- Database: PostgreSQL on Render, SQLite for local development, SQLAlchemy
- Data Processing: Pandas

## Main Features

- Restaurant search by city and cuisine.
- Restaurant menu browsing.
- Vegetarian, Jain, and eggetarian preferences.
- Allergen filtering.
- Cart management.
- Order preview and confirmation.
- Order placement and tracking.
- Order cancellation.
- Order status simulation.
- Bearer-token authentication.
- Budget validation.
- Additional confirmation for orders above Rs. 2000.

## MCP Tools

1. search_restaurants
2. get_menu
3. add_to_cart
4. view_cart
5. preview_order
6. place_order
7. track_order
8. cancel_order

## Installation and Setup

### 1. Clone the repository

    git clone YOUR_REPOSITORY_URL
    cd twiggy-genie

### 2. Create virtual environment

    python -m venv venv
    venv\Scripts\activate

### 3. Install dependencies

    pip install -r requirements.txt

### 4. Initialize database

    cd backend
    python seed.py
    python migrate_db.py
    python migrate_cart.py

### 5. Start REST API

    uvicorn main:app --reload --host 127.0.0.1 --port 8000

API documentation: http://127.0.0.1:8000/docs

### 6. Start MCP server

Open another terminal:

    cd backend
    ..\venv\Scripts\activate
    python mcp_server.py

### 7. Start frontend

Open a third terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173

## Evaluation Results

- Customer intents executed: 25
- Customer intents fully passed: 18
- Customer intents partially tested: 7
- Additional security tests passed: 1
- MCP tool calls: 511
- Average latency: 725.7 ms
- Backend check failures: 0
- Execution errors: 0

Partial results indicate that some expected behaviors were not fully tested.

## Security

- Bearer-token authentication.
- User-specific cart and order access.
- Dietary preference validation.
- Allergen validation.
- Budget enforcement.
- Explicit order confirmation.
- Additional confirmation for high-value orders.
- Private credentials and local databases excluded using .gitignore.

## Current Limitations

- Frontend currently uses keyword-based conversational routing rather than a connected LLM.
- More evaluation coverage is needed for clarification handling and edge cases.
- Live payment and delivery integrations are future enhancements.

## Future Enhancements

- LLM-powered conversational ordering.
- Live restaurant integrations.
- Payment gateway integration.
- Personalized recommendations.
- Production deployment.

