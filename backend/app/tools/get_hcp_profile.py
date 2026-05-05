from __future__ import annotations

from datetime import date
from typing import Any

from langchain_core.tools import tool
from sqlalchemy import func, select

from app.db.database import AsyncSessionLocal
from app.models.interaction import HCP, Interaction


@tool
async def get_hcp_profile(hcp_name: str) -> dict:
    """
    Fetch HCP details and derived interaction stats.
    """
    name = (hcp_name or "").strip()
    if not name:
        return {
            "specialty": None,
            "territory": None,
            "last_interaction_date": None,
            "interaction_count": 0,
            "preferred_topics": [],
            "compliance_notes": "",
            "is_new_hcp": True,
        }

    async with AsyncSessionLocal() as session:
        stmt = select(HCP).where(HCP.name.ilike(f"%{name}%")).limit(5)
        res = await session.execute(stmt)
        candidates = res.scalars().all()

        if not candidates:
            return {
                "specialty": None,
                "territory": None,
                "last_interaction_date": None,
                "interaction_count": 0,
                "preferred_topics": [],
                "compliance_notes": "",
                "is_new_hcp": True,
                "matched_name": name,
            }

        # pick best match (shortest distance proxy: shortest name containing query)
        hcp = sorted(candidates, key=lambda h: len(h.name))[0]

        count_stmt = select(func.count(Interaction.id)).where(Interaction.hcp_id == hcp.id)
        count_res = await session.execute(count_stmt)
        interaction_count = int(count_res.scalar() or 0)

        last_stmt = select(func.max(Interaction.date)).where(Interaction.hcp_id == hcp.id)
        last_res = await session.execute(last_stmt)
        last_date = last_res.scalar()
        if isinstance(last_date, date):
            last_date_out: str | None = last_date.isoformat()
        else:
            last_date_out = None

        # Preferred topics heuristic: take most recent topics_discussed (not perfect, but useful)
        recent_stmt = (
            select(Interaction.topics_discussed)
            .where(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.date.desc(), Interaction.time.desc())
            .limit(3)
        )
        recent_res = await session.execute(recent_stmt)
        recent_topics = [t for t in recent_res.scalars().all() if t]

        return {
            "specialty": hcp.specialty,
            "territory": hcp.territory,
            "last_interaction_date": last_date_out,
            "interaction_count": interaction_count,
            "preferred_topics": recent_topics,
            "compliance_notes": "",
            "is_new_hcp": False,
            "hcp_id": hcp.id,
            "matched_name": hcp.name,
        }

