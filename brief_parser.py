"""
Brief Parser — parse a content brief into structured specs.

Usage:
  from brief_parser import parse_brief, ContentBrief
  brief = parse_brief("Write a blog post about AI agents for SaaS teams...")
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Literal


# ─── Data Structures ─────────────────────────────────────────────────────────

@dataclass
class ContentBrief:
    topic: str
    tone: str = "informative"
    target_length: str = "medium"   # short (~500w) / medium (~1000w) / long (~2000w+)
    audience: str = "general"
    goal: str = ""                   # inform, persuade, convert, educate
    cta: str = ""                    # call-to-action text
    keywords: list[str] = field(default_factory=list)
    format: str = "blog_post"        # blog_post, thread, email, landing_page
    style_notes: str = ""


WORD_COUNT_MAP = {"short": 500, "medium": 1000, "long": 2000}


# ─── Prompt-based LLM Parsing ───────────────────────────────────────────────

def parse_brief_with_llm(
    raw_brief: str,
    model_name: str = "qwen3.5:9b",
    base_url: str = "http://localhost:11434",
) -> ContentBrief:
    """Parse a free-text brief using an LLM."""
    from langchain_ollama import ChatOllama
    from langchain_core.messages import HumanMessage

    model = ChatOllama(model=model_name, base_url=base_url, temperature=0)

    prompt = f"""Parse the following content brief. Extract:
- topic (what is this about)
- tone (conversational, formal, friendly, authoritative, etc.)
- target_length (short ~500w, medium ~1000w, long ~2000w+)
- audience (who is this for)
- goal (inform, persuade, convert, educate)
- cta (call-to-action if mentioned, else empty string)
- keywords (list of important terms to include, 3-8 items)
- format (blog_post, thread, email, landing_page)
- style_notes (any special instructions)

Return your answer as a JSON object with these exact keys.

BRIEF:
{raw_brief}

JSON:"""

    try:
        response = model.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        # Strip markdown code fences if present
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n?", "", content).strip()
            content = re.sub(r"\n?```$", "", content).strip()

        import json
        data = json.loads(content)
        return ContentBrief(
            topic=data.get("topic", raw_brief),
            tone=data.get("tone", "informative"),
            target_length=data.get("target_length", "medium"),
            audience=data.get("audience", "general"),
            goal=data.get("goal", "inform"),
            cta=data.get("cta", ""),
            keywords=data.get("keywords", []),
            format=data.get("format", "blog_post"),
            style_notes=data.get("style_notes", ""),
        )
    except Exception as e:
        # Fallback: return a minimal brief
        return ContentBrief(topic=raw_brief)


def parse_brief(
    raw_brief: str,
    model_name: str = "qwen3.5:9b",
    base_url: str = "http://localhost:11434",
) -> ContentBrief:
    """Parse a content brief. Falls back to rule-based parsing if LLM unavailable."""
    # First try rule-based shortcut for structured formats
    brief = _rule_based_parse(raw_brief)
    if brief is not None:
        return brief

    # Fall back to LLM
    return parse_brief_with_llm(raw_brief, model_name, base_url)


def _rule_based_parse(raw: str) -> ContentBrief | None:
    """Simple rule-based parsing for structured brief formats.

    Detects sections like:
      Topic: ...
      Tone: ...
      Keywords: ...
    """
    lines = raw.strip().split("\n")
    fields = {}
    for line in lines:
        match = re.match(r"^([A-Za-z ]+):\s*(.+)", line.strip())
        if match:
            key = match.group(1).strip().lower().replace(" ", "_")
            val = match.group(2).strip()
            if key in ["topic", "tone", "target_length", "audience", "goal", "cta",
                       "keywords", "format", "style_notes"]:
                fields[key] = val

    if not fields:
        return None

    # Handle keywords (comma-separated)
    if "keywords" in fields:
        fields["keywords"] = [k.strip() for k in fields["keywords"].split(",")]

    return ContentBrief(**fields)
