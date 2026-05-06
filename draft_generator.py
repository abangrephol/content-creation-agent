"""
Draft Generator — generate multiple content drafts with distinct angles.

Usage:
  from draft_generator import generate_drafts, Draft
  drafts = generate_drafts(brief, n=3)
"""

from __future__ import annotations
from dataclasses import dataclass
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage

from brief_parser import ContentBrief, WORD_COUNT_MAP


# ─── Data Structures ─────────────────────────────────────────────────────────

@dataclass
class Draft:
    version: str          # "v1", "v2", "v3"
    angle: str            # e.g. "story-driven", "data-driven", "listicle"
    content: str          # full markdown content
    word_count: int
    key_includes: list[str]  # what this draft emphasizes


DRAFT_ANGLES = [
    ("v1", "Narrative", "story-driven, personal experience, conversational hook"),
    ("v2", "Data-Driven", "research-backed, statistics, authoritative and factual"),
    ("v3", "Listicle", "numbered list format, scannable, high-value takeaways"),
]


# ─── Generator ───────────────────────────────────────────────────────────────

def generate_drafts(
    brief: ContentBrief,
    n: int = 3,
    model_name: str = "qwen3.5:9b",
    base_url: str = "http://localhost:11434",
) -> list[Draft]:
    """Generate n distinct drafts of the content brief.

    Each draft takes a different angle and is aimed at the same target audience.
    """
    model = ChatOllama(model=model_name, base_url=base_url, temperature=0.7)
    target_words = WORD_COUNT_MAP.get(brief.target_length, 1000)
    keyword_str = ", ".join(brief.keywords) if brief.keywords else "none specified"

    drafts = []
    for version_label, angle_name, angle_desc in DRAFT_ANGLES[:n]:
        prompt = f"""Write a {brief.format.replace('_', ' ')} in a {brief.tone} tone.

TOPIC: {brief.topic}
AUDIENCE: {brief.audience}
GOAL: {brief.goal}
TARGET LENGTH: ~{target_words} words
KEYWORDS TO NATURALLY INCORPORATE: {keyword_str}
ANGLE: This draft should be {angle_desc}.
{f"CTA (include naturally): {brief.cta}" if brief.cta else ""}
{f"STYLE NOTES: {brief.style_notes}" if brief.style_notes else ""}

Write the complete content in Markdown format. Include an H1 title.
Start directly with the content — no preamble like "Here is a draft"."""

        try:
            response = model.invoke([HumanMessage(content=prompt)])
            content = response.content.strip()

            # Count words
            word_count = len(content.split())

            drafts.append(Draft(
                version=version_label,
                angle=angle_name,
                content=content,
                word_count=word_count,
                key_includes=brief.keywords[:3],
            ))
        except Exception as e:
            drafts.append(Draft(
                version=version_label,
                angle=angle_name,
                content=f"(Draft generation failed: {e})",
                word_count=0,
                key_includes=[],
            ))

    return drafts
