from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.db.database import engine, lifespan_init_db
from app.models.interaction import Base


load_dotenv()


def _parse_cors() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    return [x.strip() for x in raw.split(",") if x.strip()]


app = FastAPI(title="AI-First HCP CRM", lifespan=lifespan_init_db)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_cors(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("startup")
async def _create_tables() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

