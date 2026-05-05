from __future__ import annotations

import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq


load_dotenv()


def get_groq_llm(model: str) -> ChatGroq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GROQ_API_KEY in environment")
    return ChatGroq(
        api_key=api_key,
        model=model,
        temperature=0.2,
        max_tokens=1024,
    )


def get_primary_then_fallback() -> tuple[ChatGroq, ChatGroq]:
    primary = get_groq_llm("gemma2-9b-it")
    fallback = get_groq_llm("llama-3.3-70b-versatile")
    return primary, fallback

