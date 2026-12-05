import os
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend import telemetry
from backend.config import settings
from backend.database.session import init_db, SessionLocal
from backend.seed_data import seed_database
from backend.api import candidates, jobs, graph, interview, metrics, seed, auth, companies, applications, academy, tracker, recruiter, ux


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        from backend.database.models import UserDB
        if db.query(UserDB).count() == 0:
            seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.PROJECT_NAME, version=settings.VERSION,
              description="Evidence-based skill intelligence for candidates and recruiters", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        ms = (time.perf_counter() - t0) * 1000
        if request.url.path.startswith("/api"):
            telemetry.record(ms, status)


for r in (auth, seed, companies, candidates, recruiter, jobs, applications, tracker, academy, graph, interview, metrics, ux):
    app.include_router(r.router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {"app": settings.PROJECT_NAME, "version": settings.VERSION, "status": "ONLINE", "docs_url": "/docs"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
