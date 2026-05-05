from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.hcp_agent import run_hcp_agent
from app.db.database import get_session
from app.models.interaction import HCP
from app.schemas.interaction import (
    ChatRequest,
    ChatResponse,
    HCPOut,
)


router = APIRouter(prefix="/api")


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    result = await run_hcp_agent(req.message, req.session_id, req.current_form_state)
    return ChatResponse(
        message=result.message,
        form_updates=result.form_updates,
        tool_called=result.tool_called,
        suggestions=result.suggestions,
    )


@router.get("/hcps", response_model=list[HCPOut])
async def list_hcps(q: str | None = None, session: AsyncSession = Depends(get_session)) -> list[HCPOut]:
    stmt = select(HCP).order_by(HCP.name.asc()).limit(50)
    if q:
        stmt = select(HCP).where(HCP.name.ilike(f"%{q.strip()}%")).order_by(HCP.name.asc()).limit(50)
    res = await session.execute(stmt)
    hcps = res.scalars().all()
    return [HCPOut.model_validate(h, from_attributes=True) for h in hcps]


