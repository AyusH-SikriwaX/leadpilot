from fastapi import FastAPI

from app.database.session import SessionLocal, get_db
from app.routers import auth, items, leads


def create_app(session_factory=SessionLocal) -> FastAPI:

    app = FastAPI(
        title="LeadPilot API",
        description="AI-powered Lead Management and Sales Automation Backend",
        version="0.1.0"
    )

    # Allow tests to inject an isolated database session factory
    if session_factory is not SessionLocal:

        def override_get_db():
            db = session_factory()

            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

    # Register API routers
    app.include_router(auth.router)
    app.include_router(items.router)
    app.include_router(leads.router)

    return app


app = create_app()