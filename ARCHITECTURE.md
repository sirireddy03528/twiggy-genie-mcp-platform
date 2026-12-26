# Architecture - Twiggy Genie

## 1. Overview

Twiggy Genie is a food-ordering application that uses the Model Context Protocol (MCP) to connect a React frontend with food-ordering tools implemented in Python.

## 2. Technology Stack

- Frontend: React, Vite, JavaScript, CSS
- Backend: Python, FastAPI
- MCP server: FastMCP
- Database: PostgreSQL on Render, SQLite for local development
- ORM: SQLAlchemy
- Data processing: Pandas
- Deployment: Render
- Version control: Git and GitHub

## 3. Architecture Diagram

```mermaid
flowchart TD
    A[User] --> B[React Frontend - Render]
    B --> C[FastAPI Backend - Render]
    C --> D[FastMCP Server]
    D --> E[Business Logic]
    E --> F[SQLAlchemy]
    F --> G[PostgreSQL Database]
    H[CSV Dataset] --> G
```

## 4. Project Structure

```text
twiggy-fixed/
|-- backend/
|-- frontend/
|-- data/
|-- .env.example
|-- README.md
|-- ARCHITECTURE.md
```

## 5. Application Flow

1. The user interacts with the React frontend.
2. The frontend sends requests to the FastAPI backend.
3. The backend communicates with the MCP server.
4. MCP tools execute the food-ordering operations.
5. Data is retrieved or updated through the application database.
6. The response is returned to the frontend.

## 6. Data Model

The application uses restaurant and dish datasets containing 120 restaurants and 3,000 dishes. The database is initialized from the CSV dataset. The ordering workflow supports restaurant discovery, menu browsing, cart management, order placement, tracking, and cancellation.

## 7. Security

- Credentials are configured using environment variables.
- MCP operations use bearer-token authentication.
- Actual credentials must not be committed to GitHub.
- The MCP server runs locally alongside the backend service.

## 8. Deployment

- Frontend: Render Static Site
- Backend and MCP server: Render Web Service
- Production database: Render PostgreSQL
- Backend root directory: backend
- Frontend root directory: frontend

## 9. Design Trade-offs

- PostgreSQL provides persistent storage in production.
- SQLite offers a simpler local development setup.
- MCP separates tool execution from the user interface.
- Render free-tier services may experience startup delays.
- Delivery tracking is simulated rather than connected to a real delivery provider.
