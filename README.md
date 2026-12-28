# LeadPilot
### AI-Powered Lead Intelligence & Sales Automation Platform

LeadPilot is a backend-driven CRM and sales automation platform designed to streamline lead management, automate company research, evaluate prospect fit, and generate personalized sales outreach using AI.

The platform combines structured lead management, asynchronous processing, website data extraction, and LLM-powered company enrichment to reduce repetitive sales research and prospecting tasks.

**Built with Python, FastAPI, PostgreSQL, and Google Gemini.**

---

## Overview

Sales teams spend considerable time researching potential customers, identifying relevant business information, evaluating prospects, and preparing personalized outreach.

LeadPilot aims to bring these activities into a unified workflow.

The platform currently provides:

- Secure user registration and authentication.
- User-specific lead management and data isolation.
- Lead creation, retrieval, updating, deletion, search, and filtering.
- Asynchronous lead processing using Celery and Redis.
- Company website content extraction.
- AI-powered company enrichment using Google Gemini.
- Structured company summaries, industry information, products and services, target customers, and business model extraction.
- Processing status tracking and failure handling.

The next development phases will introduce explainable ICP scoring and personalized outreach generation.

## Core Capabilities

| Capability | Description |
|---|---|
| Lead Management | Create, retrieve, update, delete, search, and filter leads. |
| Secure Access | JWT authentication and user-level data isolation. |
| Website Extraction | Extract relevant text and metadata from company websites. |
| AI Company Enrichment | Generate structured company insights using Google Gemini. |
| Background Processing | Execute time-consuming workflows asynchronously using Celery and Redis. |
| Processing Status | Track queued, processing, completed, and failed states. |
| Error Handling | Preserve extracted website information and record processing failures. |

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Data Validation | Pydantic |
| Authentication | JWT, Argon2 |
| Background Processing | Celery |
| Message Broker / Result Backend | Redis |
| AI Integration | Google Gemini API |
| Web Data Extraction | HTTPX, BeautifulSoup |
| Testing | Pytest, unittest |
| Containerization | Docker, Docker Compose |
| Version Control | Git, GitHub |

## System Architecture

LeadPilot follows a modular monolithic architecture. Application responsibilities are separated into dedicated modules while maintaining a single deployable backend.

### Lead Processing Workflow

```text
                 Client / API Consumer
                          |
                          v
                   FastAPI Application
                          |
                          v
                  Lead Management API
                          |
                          v
                 Trigger Processing Task
                          |
                          v
                    Celery Worker
                          |
                          v
               Extract Company Website
                          |
                          v
                Persist Website Content
                          |
                          v
                  Google Gemini API
                          |
                          v
                 Structured Enrichment
                          |
                          v
                 Validate with Pydantic
                          |
                          v
                 Persist Enrichment Data
                          |
                          v
                 Update Processing Status
```

PostgreSQL stores application and enrichment data, while Redis supports asynchronous task execution through Celery.

## Engineering Highlights

### 1. Modular Backend Architecture
- Separated configuration, database access, models, schemas, routers, services, and workers.
- Used dependency injection for database sessions.
- Kept API handling separate from business logic and background processing.

### 2. Authentication & Authorization
- JWT-based authentication.
- Argon2 password hashing.
- Protected endpoints using reusable authentication dependencies.
- User-level data isolation across lead operations.

### 3. Database Engineering
- PostgreSQL as the primary relational database.
- SQLAlchemy for ORM-based database interactions.
- Alembic for version-controlled schema migrations.
- Environment-based application configuration.

### 4. Asynchronous Processing
- Celery workers execute lead processing outside the API request lifecycle.
- Redis acts as the message broker and result backend.
- Processing states track task execution.
- Temporary website network failures support retry handling.

### 5. AI-Powered Company Enrichment
- HTTPX and BeautifulSoup extract relevant company website information.
- Google Gemini analyses the extracted content.
- Pydantic validates structured AI responses.
- Enrichment results are persisted in PostgreSQL.
- Manually supplied industry information is preserved rather than overwritten by AI-generated data.

### 6. Testing & Reliability
- Automated tests covering authentication, authorization, lead CRUD, and background processing.
- Isolated SQLite-based test database configuration.
- Mocked external services for deterministic worker tests.
- Validation of failure handling and malformed AI responses.

## Development & Version History

| Version | Milestone | Key Updates |
|---|---|---|
| v2.0.0 | Authentication | JWT authentication and secure password hashing. |
| v2.1.0 | Authorization | User-specific resource access and data isolation. |
| v3.0.0 | Architecture Modernization | Modular architecture, PostgreSQL, Docker Compose, and Alembic. |
| v3.1.0 | Lead Management API | Lead CRUD operations, search, filtering, and asynchronous processing foundation. |
| Latest | Gemini Integration | Website extraction, structured AI enrichment, and worker integration. |

## Getting Started

### Prerequisites

- Python 3.11+
- Docker Desktop
- Git
- Google Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/AyusH-SikriwaX/leadpilot.git
cd leadpilot
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the following variables:

```dotenv
POSTGRES_USER=leadpilot_user
POSTGRES_PASSWORD=your_password
POSTGRES_DB=leadpilot

DATABASE_URL=postgresql+psycopg://leadpilot_user:your_password@localhost:5432/leadpilot

SECRET_KEY=your_secure_secret

REDIS_URL=redis://localhost:6379/0
REDIS_RESULT_BACKEND_URL=redis://localhost:6379/1

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_supported_gemini_model
```

Use a securely generated secret key and a valid Gemini API key. Never commit `.env` to version control.

### 5. Start PostgreSQL and Redis

```bash
docker compose up -d db redis
```

### 6. Apply database migrations

```bash
alembic upgrade head
```

### 7. Start the FastAPI application

```bash
uvicorn app.main:app --reload
```

### 8. Start the Celery worker

Open a separate terminal, activate the virtual environment, and run:

```bash
celery -A app.workers.celery_app.celery_app worker --loglevel=info
```

### 9. Access API documentation

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### 10. Run tests

```bash
python -m unittest discover -s tests -v
```

## API Workflow

A typical lead processing workflow:

1. Register a user through `/auth/register`.
2. Authenticate through `/auth/login` and obtain a JWT access token.
3. Create a lead through `POST /leads`.
4. Trigger company processing through `POST /leads/{lead_id}/process`.
5. Check task status through `GET /leads/{lead_id}/processing-status`.
6. Retrieve the enriched lead through `GET /leads/{lead_id}`.

All protected lead operations require authentication.

## Repository Structure

```text
leadpilot/
├── app/
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── dependencies.py
│   ├── database/
│   │   ├── base.py
│   │   └── session.py
│   ├── models/
│   │   ├── user.py
│   │   └── lead.py
│   ├── schemas/
│   │   ├── auth.py
│   │   └── lead.py
│   ├── routers/
│   │   ├── auth.py
│   │   └── leads.py
│   ├── services/
│   │   ├── lead_processing.py
│   │   └── gemini_enrichment.py
│   ├── workers/
│   │   ├── celery_app.py
│   │   └── tasks.py
│   └── main.py
├── alembic/
│   └── versions/
├── tests/
├── evaluations/
├── docker-compose.yml
├── alembic.ini
├── requirements.txt
├── .env.example
└── README.md
```

## Project Roadmap

- [x] JWT authentication and secure password hashing
- [x] User-level authorization and data isolation
- [x] Modular FastAPI application architecture
- [x] PostgreSQL integration
- [x] Alembic database migrations
- [x] Lead management CRUD APIs
- [x] Lead search, filtering, and pagination
- [x] Celery and Redis integration
- [x] Company website content extraction
- [x] Gemini-powered company enrichment
- [x] Structured AI response validation
- [x] Background processing status and failure handling
- [ ] Ideal Customer Profile (ICP) scoring engine
- [ ] Personalized outreach email generation
- [ ] End-to-end pipeline integration
- [ ] LLM evaluation using Weights & Biases Weave
- [ ] Dockerized application deployment
- [ ] GitHub Actions CI/CD

## Future Direction

The objective is to evolve LeadPilot into an intelligent sales operations backend where company research, lead qualification, and outreach preparation are coordinated through automated workflows.

The emphasis is on building reliable backend infrastructure around AI capabilities rather than simply integrating an LLM API into a conventional application.

---

## Author

**Ayush Sikriwal**

Information Science and Engineering  
Nitte Meenakshi Institute of Technology, Bengaluru

[GitHub](https://github.com/AyusH-SikriwaX)

---

*LeadPilot is an actively developing project. Roadmap items not marked as completed represent planned development work.*
