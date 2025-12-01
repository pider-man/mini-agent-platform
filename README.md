# Mini Agent Platform API

A **multi-tenant**, **async** REST API for managing AI Agents and Tools.  
Built with **FastAPI**, **SQLAlchemy 2.0**, and **SQLite**.

## Features

### **Multi-Tenancy**
- Strict data isolation via `tenant_id`
- Enforced through request header validation (`x-tenant-id`)
- Supports filtering Agents by Tool name and vice-versa

### **AI Simulation**
- Service Layer includes a mock LLM engine with deterministic responses

### **Rate Limiting**
- In-memory rate limiter (Token Bucket algorithm)  
- Tenants limited to **5 requests per minute**
- The current implementation uses an in-memory Sliding Window. In a production environment with multiple worker processes, this should be replaced with a distributed store such as Redis to enforce global limits.

### **Robust Data Layer**
- SQLAlchemy 2.0 **Mapped** syntax for type safety
- SQLite migrations via **Alembic Batch Mode**
- Optimized relationships with `lazy="selectin"` to eliminate N+1 issues

### **Security**
- Pydantic v2 for schema validation
- `extra="forbid"` prevents undeclared fields
- Safe error handling with no internal ID exposure

## Tech Stack

| Component     | Technology |
|---------------|------------|
| Language      | Python **3.12+** |
| Framework     | FastAPI (Uvicorn) |
| Database      | SQLite + SQLAlchemy ORM |
| Migrations    | Alembic |
| Validation    | Pydantic v2 |
| Testing       | Pytest, HTTPX |

## Setup & Installation

### 1. **Prerequisites**
Make sure you have **Python 3.12+** installed.

### 2. **Install Dependencies**

```bash
# Create virtual environment
python -m venv .venv

# Activate environment
# Windows:
.venv\Scripts\Activate.ps1
# Mac/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. **Database Setup**

```bash
alembic upgrade head
```

### 4. **Run the Server**

```bash
uvicorn app.main:app --reload
```

API will be available at:  
http://127.0.0.1:8000

## API Documentation

- Swagger UI: http://127.0.0.1:8000/docs  
- ReDoc: http://127.0.0.1:8000/redoc

## Authentication (Multi-Tenancy)

```
x-tenant-id: tenant-1
```

## Example Workflow

1. **POST** /tools/ – Create a Tool  
2. **POST** /agents/ – Create an Agent  
3. **POST** /agents/{id}/run – Run Agent  
4. **GET** /agents/{id}/history – View History  

> More than 5 calls/min triggers **429 Too Many Requests**.

## Testing

```bash
pytest
```
