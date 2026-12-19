import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mangum import Mangum

from app import domain
from app.config import get_settings
from app.db import apply_schema, get_pool
from app.routes import demo, files, interview, knowledge, voice
from app.services.llm import LLMError
from app.web import with_website


@asynccontextmanager
async def lifespan(_: FastAPI):
    with get_pool().connection() as conn:
        apply_schema(conn)
    yield


app = FastAPI(title="Anubhav API", version="0.1.0", lifespan=lifespan)

# Which websites may call this API from a browser. Set CORS_ORIGINS when deploying.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in get_settings().cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(voice.router)
app.include_router(knowledge.router)
app.include_router(interview.router)
app.include_router(files.router)
app.include_router(demo.router)


# Domain errors become clean HTTP answers in one place, instead of try/except in every route.
log = logging.getLogger(__name__)


@app.exception_handler(domain.PermissionDenied)
async def _denied(_: Request, exc: domain.PermissionDenied):
    return JSONResponse({"detail": str(exc)}, status_code=403)


@app.exception_handler(domain.RuleViolation)
async def _violation(_: Request, exc: domain.RuleViolation):
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.exception_handler(LLMError)
async def _ai_unavailable(_: Request, exc: LLMError):
    # The request's transaction is rolled back, so the worker can safely press send again.
    log.warning("AI provider failed: %s", exc)
    return JSONResponse(
        {"detail": "The AI is busy right now. Wait a few seconds and try again."}, status_code=503
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# AWS Lambda entry point (used after deployment; ignored locally).
# lifespan="off": Lambda has no long-lived startup, so the schema is applied by the deploy step.
handler = Mangum(with_website(app), lifespan="off")
