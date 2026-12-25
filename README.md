
# LeadPilot
### AI-Powered Lead Intelligence & Sales Automation Platform

LeadPilot is a backend-driven CRM and sales automation platform designed to streamline lead management, automate company research, evaluate prospect fit, and generate personalized sales outreach using AI.

The platform aims to reduce manual sales research and repetitive prospecting tasks through an intelligent processing pipeline that combines structured data management, asynchronous workflows, and LLM-powered analysis.

**Built with Python, FastAPI, PostgreSQL, and modern backend engineering practices.**

---

## Overview

Sales teams often spend considerable time researching potential customers, identifying relevant business information, evaluating prospects, and preparing personalized outreach.

LeadPilot aims to bring these activities into a unified workflow.

The platform is being developed around an automated lead intelligence pipeline that can:

- Manage and organize sales leads.
- Enrich company profiles using publicly available website information.
- Evaluate prospects against an Ideal Customer Profile (ICP).
- Generate contextual company insights and lead qualification scores.
- Create personalized outreach email drafts.
- Process time-consuming operations asynchronously.
- Maintain traceable processing logs and failure states.

The goal is to move beyond conventional lead management towards an intelligent system that assists the sales process through automation and AI-driven decision support.

## Core Capabilities

| Capability | Description |
|---|---|
| Lead Management | Centralized management of lead information and associated records. |
| Company Intelligence | Extract and summarize relevant information from company websites. |
| ICP Evaluation | Assess prospect suitability using configurable qualification criteria. |
| AI-Powered Enrichment | Generate structured company insights using LLM-based analysis. |
| Personalized Outreach | Generate contextual email drafts based on company and prospect information. |
| Background Processing | Execute enrichment and AI workflows asynchronously. |
| Workflow Traceability | Track processing states, execution outcomes, and failures. |
| Secure Access | JWT-based authentication and user-level data isolation. |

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
| Message Broker / Cache | Redis |
| AI Integration | Google Gemini API |
| Web Data Extraction | HTTPX, BeautifulSoup |
| Testing | Pytest, unittest |
| LLM Evaluation | Weights & Biases Weave |
| Containerization | Docker, Docker Compose |
| Version Control | Git, GitHub |

*The technology stack includes both implemented components and technologies planned for subsequent development phases.*

## System Architecture

LeadPilot follows a modular monolithic architecture, keeping application responsibilities separated while maintaining a single deployable backend.

The architecture is designed to support independent development of authentication, data access, business logic, AI integrations, and background processing without introducing unnecessary microservice complexity.

```text
                    Client / API Consumer
                            |
                            v
                     FastAPI Application
                            |
              +-------------+-------------+
              |             |             |
              v             v             v
          Auth Layer    API Routers   Validation
              |             |          (Pydantic)
              |             |
              v             v
          JWT Security   Business Logic
                            |
                            v
                     Service Layer
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
         PostgreSQL     AI Services    Background Jobs
         SQLAlchemy     (Gemini API)   (Celery / Redis)
             |              |              |
             v              v              v
         Persistent     Lead Analysis   Async Execution
           Storage      & Enrichment    & Processing
```

*The diagram represents the intended architecture. Components are being integrated incrementally.*

## Engineering Highlights

### 1. Modular Backend Architecture
- Organized application code into dedicated modules for configuration, database access, models, schemas, routers, services, and workers.
- Separated API handling from persistence and business logic.
- Designed the codebase to accommodate additional processing capabilities without tightly coupling components.

### 2. Authentication & Authorization
- JWT-based authentication.
- Secure password hashing using Argon2.
- Protected endpoints using reusable authentication dependencies.
- User-level data isolation to prevent unauthorized access to other users' records.

### 3. Database Engineering
- PostgreSQL as the primary relational database.
- SQLAlchemy for ORM-based database interactions.
- Alembic for version-controlled schema migrations.
- Environment-based configuration for database credentials and application secrets.

### 4. Testing & Reliability
- Automated API tests covering authentication, validation, and authorization.
- Isolated test database configuration.
- Validation of user-level access restrictions and error-handling scenarios.

## Development & Version History

LeadPilot is being developed incrementally, with each major version introducing architectural improvements and additional backend capabilities.

| Version | Milestone | Key Updates |
|---|---|---|
| v2.0.0 | Authentication | JWT authentication, secure password hashing, registration and login workflows. |
| v2.1.0 | Authorization | User-specific resource access, ownership validation, and protected API operations. |
| v3.0.0 | Database & Architecture Modernization | Modular application structure, PostgreSQL integration, Docker-based database setup, and Alembic migrations. |

### v3.0.0 — Database & Architecture Modernization

This milestone focuses on establishing a more production-oriented backend foundation.

Key engineering changes:
- Migration from the initial SQLite-based setup to PostgreSQL.
- Introduction of Docker Compose for database provisioning.
- Integration of SQLAlchemy with centralized database configuration.
- Alembic-based schema migration management.
- Modular separation of application components.
- Preservation of testability through an independently configured test database.

*Version 3.0.0 is the current development milestone and will be tagged after integration testing and release verification.*

## Project Roadmap

The following capabilities represent the planned development direction.

- [x] JWT authentication and secure password hashing
- [x] User-level authorization and data isolation
- [x] Modular FastAPI application structure
- [x] PostgreSQL database integration
- [x] Alembic migration setup
- [x] Dedicated lead data model and lead management workflows
- [x] Asynchronous job processing with Celery and Redis
- [ ] Company website extraction and enrichment
- [ ] LLM-powered company summarization
- [ ] Ideal Customer Profile (ICP) scoring and reasoning
- [ ] Personalized outreach email generation
- [ ] Workflow execution logs and failure handling
- [ ] LLM evaluation using Weights & Biases Weave
- [ ] Dockerized application deployment and CI/CD

## Getting Started

### Prerequisites

- Python 3.11+
- Docker Desktop
- Git

### 1. Clone the repository

```bash
git clone https://github.com/AyusH-SikriwaX/leadpilot.git
cd leadpilot
```

### 2. Create a virtual environment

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
```

Use a securely generated secret key and do not commit `.env` to version control.

### 5. Start PostgreSQL

```bash
docker compose up -d db
```

### 6. Apply database migrations

```bash
alembic upgrade head
```

### 7. Start the application

```bash
uvicorn app.main:app --reload
```

The API documentation is available at:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### 8. Run tests

```bash
python -m unittest discover -s tests -v
```

## Repository Structure

```text
leadpilot/
│
├── app/
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── dependencies.py
│   │
│   ├── database/
│   │   ├── base.py
│   │   └── session.py
│   │
│   ├── models/
│   │   ├── user.py
│   │   └── item.py
│   │
│   ├── schemas/
│   │   ├── auth.py
│   │   └── item.py
│   │
│   ├── routers/
│   │   ├── auth.py
│   │   └── items.py
│   │
│   ├── services/
│   ├── workers/
│   └── main.py
│
├── alembic/
│   └── versions/
│
├── evaluations/
├── tests/
│
├── docker-compose.yml
├── alembic.ini
├── requirements.txt
├── .env.example
└── README.md
```

## Future Direction

The long-term objective is to evolve LeadPilot into an intelligent sales operations backend where company research, lead qualification, and outreach preparation can be executed through coordinated automated workflows.

The emphasis is on building reliable backend infrastructure around AI capabilities rather than simply integrating an LLM API into a conventional application.

---

## Author

**Ayush Sikriwal**

Information Science and Engineering  
Nitte Meenakshi Institute of Technology, Bengaluru

[GitHub](https://github.com/AyusH-SikriwaX)

---

*LeadPilot is an actively developing project. Features listed in the roadmap are planned capabilities and should not be interpreted as completed functionality.*
