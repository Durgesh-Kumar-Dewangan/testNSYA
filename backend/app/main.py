import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine
from app.api.routers import knowledge, syllabus

settings = get_settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Explainable AI Personalized Learning Platform",
    version="0.1.0",
    description="Phase 1 – Foundation + Syllabus Parsing",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# NOTE: this must be registered *before* the syllabus router below, because
# that router exposes a catch-all "/{syllabus_id}" route. Starlette matches
# routes in registration order, so if the router were included first, a
# request to "/health" would match "/{syllabus_id}" (with syllabus_id="health")
# and 404 with "Syllabus not found" instead of ever reaching this handler.
@app.get("/health")
def health():
    return {"status": "ok", "phase": 1}


app.include_router(syllabus.router, tags=["Syllabus"])
app.include_router(knowledge.router, prefix="/api/v1/knowledge", tags=["Knowledge"])
