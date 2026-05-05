from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.hcp_agent import run_hcp_agent
from app.db.database import get_session
from app.models.interaction import HCP, Interaction
from app.schemas.interaction import (
    ChatRequest,
    ChatResponse,
    HCPOut,
    InteractionCreateRequest,
    InteractionCreateResponse,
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


@router.post("/interactions", response_model=InteractionCreateResponse)
async def create_interaction(
    payload: InteractionCreateRequest, session: AsyncSession = Depends(get_session)
) -> InteractionCreateResponse:
    hcp_name = payload.hcp_name.strip()
    hcp_res = await session.execute(select(HCP).where(HCP.name == hcp_name))
    hcp = hcp_res.scalar_one_or_none()
    if hcp is None:
        hcp = HCP(name=hcp_name)
        session.add(hcp)
        await session.flush()

    interaction = Interaction(
        hcp_id=hcp.id,
        interaction_type=payload.interaction_type,
        date=payload.date,
        time=payload.time,
        attendees=payload.attendees,
        topics_discussed=payload.topics_discussed,
        materials_shared=payload.materials_shared,
        samples_distributed=payload.samples_distributed,
        sentiment=payload.sentiment,
        outcomes=payload.outcomes,
        followup_actions=payload.followup_actions,
        ai_suggestions=payload.ai_suggestions,
        raw_chat_log=payload.raw_chat_log,
        created_by=payload.created_by,
    )
    session.add(interaction)
    await session.commit()
    await session.refresh(interaction)
    return InteractionCreateResponse(id=interaction.id)


