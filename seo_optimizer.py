"""
SEO Optimizer — optimize content for search: keywords, readability, meta.

Usage:
  from seo_optimizer import optimize_seo, SEOResults
  results = optimize_seo(content, keywords=["AI agents", "SaaS"])
"""

from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Literal
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage


# ─── Data Structures ─────────────────────────────────────────────────────────

@dataclass
class SEOResults:
    keyword_density: dict[str, float]    # keyword → % of content
    readability_score: str               # easy / moderate / difficult
    reading_time_minutes: float
    meta_title: str
    meta_description: str
    improvements: list[str]
    optimized_content: str               # LLM-rewritten with better SEO


# ─── Helpers ─────────────────────────────────────────────────────────────────

def count_words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def keyword_density(text: str, keywords: list[str]) -> dict[str, float]:
    text_lower = text.lower()
    word_count = count_words(text)
    if word_count == 0:
        return {}
    densities = {}
    for kw in keywords:
        occurrences = len(re.findall(re.escape(kw.lower()), text_lower))
        densities[kw] = round(occurrences / word_count * 100, 2)
    return densities


def estimate_readability(text: str) -> str:
    """Very rough readability estimate based on avg sentence length."""
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        return "unknown"
    avg_words_per_sentence = count_words(text) / max(len(sentences), 1)
    if avg_words_per_sentence < 10:
        return "easy"
    elif avg_words_per_sentence < 16:
        return "moderate"
    else:
        return "difficult"


def generate_meta(
    title: str,
    description_focus: str,
    model_name: str = "qwen3.5:9b",
    base_url: str = "http://localhost:11434",
) -> tuple[str, str]:
    """Generate a meta title and description for SEO."""
    model = ChatOllama(model=model_name, base_url=base_url, temperature=0.3)

    prompt = f"""Given this content title, write:
1. A meta title (max 60 characters)
2. A meta description (max 160 characters)

Both should be compelling for search engines and include relevant keywords naturally.

TITLE: {title}
TOPIC FOCUS: {description_focus}

Respond as JSON: {{"meta_title": "...", "meta_description": "..."}}"""

    try:
        response = model.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n?", "", content).strip()
            content = re.sub(r"\n?```$", "", content).strip()
        import json
        data = json.loads(content)
        return data.get("meta_title", title[:60]), data.get("meta_description", "")[:160]
    except Exception:
        return title[:60], description_focus[:160]


def improve_content(
    content: str,
    keywords: list[str],
    target_density: float = 2.0,
    model_name: str = "qwen3.5:9b",
    base_url: str = "http://localhost:11434",
) -> str:
    """Rewrite content to naturally incorporate keywords at target density."""
    model = ChatOllama(model=model_name, base_url=base_url, temperature=0.3)
    keyword_str = ", ".join(keywords)

    prompt = f"""Rewrite the following content to improve SEO.
RULES:
- Naturally incorporate these keywords: {keyword_str}
- Target keyword density: ~{target_density}% (do NOT over-stuff)
- Improve readability: shorter sentences where possible
- Keep the same tone, structure, and word count
- Output ONLY the rewritten content in Markdown — no preamble

CONTENT:
{content}"""

    try:
        response = model.invoke([HumanMessage(content=prompt)])
        return response.content.strip()
    except Exception as e:
        return content  # Return original on failure


def optimize_seo(
    content: str,
    keywords: list[str],
    title: str = "",
    model_name: str = "qwen3.5:9b",
    base_url: str = "http://localhost:11434",
) -> SEOResults:
    """Full SEO analysis and optimization pipeline."""
    word_count = count_words(content)
    reading_time = word_count / 200  # 200 wpm average

    # Density check
    densities = keyword_density(content, keywords) if keywords else {}

    # Readability
    readability = estimate_readability(content)

    # Meta generation
    meta_title, meta_desc = generate_meta(
        title or content.split("\n")[0][:80],
        content[80:200],
        model_name,
        base_url,
    )

    # SEO improvements list
    improvements = []
    for kw, density in densities.items():
        if density < 0.5:
            improvements.append(f"Add '{kw}' — current density {density}% (too low)")
        elif density > 4.0:
            improvements.append(f"Reduce '{kw}' — current density {density}% (may be over-stuffed)")

    if readability == "difficult":
        improvements.append("Break up long sentences to improve readability")
    if reading_time > 7:
        improvements.append(f"Reading time {reading_time:.0f}min — consider shortening")

    # LLM rewrite
    improved_content = improve_content(content, keywords, model_name=model_name, base_url=base_url)

    return SEOResults(
        keyword_density=densities,
        readability_score=readability,
        reading_time_minutes=round(reading_time, 1),
        meta_title=meta_title,
        meta_description=meta_desc,
        improvements=improvements,
        optimized_content=improved_content,
    )
