"""
CMS Exporter — export content to Markdown with frontmatter for any CMS.

Usage:
  from cms_exporter import export_to_markdown, export_to_html, ContentDraft
  md = export_to_markdown(draft, title="My Post", tags=["AI", "SaaS"], publish=True)
"""

from __future__ import annotations
import re
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Literal

from draft_generator import Draft
from seo_optimizer import SEOResults


# ─── Data Structures ─────────────────────────────────────────────────────────

@dataclass
class ContentDraft:
    draft: Draft
    seo: SEOResults | None = None
    selected: bool = False


# ─── Markdown Export ─────────────────────────────────────────────────────────

FRONTMATTER_TEMPLATE = """---
title: "{title}"
date: "{date}"
{author_block}tags: [{tags}]
{description: "{description}"}
{seo_block}---
"""


def slugify(text: str) -> str:
    """Convert text to a URL-friendly slug."""
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return re.sub(r"^-+|-+$", "", text)


def export_to_markdown(
    draft: Draft,
    seo: SEOResults | None = None,
    title: str = "",
    author: str = "",
    tags: list[str] | None = None,
    categories: list[str] | None = None,
    publish: bool = False,
    cms: Literal["ghost", "wordpress", "jekyll", "notion", "generic"] = "generic",
) -> str:
    """Export a draft to Markdown with YAML frontmatter for the target CMS."""

    # Extract title from content if not provided
    if not title:
        lines = draft.content.strip().split("\n")
        for line in lines:
            if line.startswith("# "):
                title = line[2:].strip()
                break
        if not title:
            title = "Untitled"

    # Sanitize
    safe_title = title.replace('"', '\\"')
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Build frontmatter
    author_block = f'author: "{author}"\n' if author else ""
    tags_str = ", ".join(f'"{t}"' for t in (tags or []))
    cat_str = ", ".join(f'"{c}"' for c in (categories or []))
    tags_block = f"tags: [{tags_str}]" + (f"\ncategories: [{cat_str}]" if categories else "")
    desc_block = f'\ndescription: "{seo.meta_description}"' if seo and seo.meta_description else ""
    seo_block = ""
    if seo:
        kw_list = ", ".join(f'"{k}"' for k in seo.keyword_density.keys())
        seo_block = f'\nseo_keywords: [{kw_list}]'

    frontmatter = FRONTMATTER_TEMPLATE.format(
        title=safe_title,
        date=date,
        author_block=author_block,
        tags=tags_str or "",
        description=desc_block,
        seo_block=seo_block,
    ).rstrip() + "\n---\n"

    # Use optimized content if SEO ran, else original
    body = seo.optimized_content if seo else draft.content

    # For Jekyll: add `published: false` if draft
    if cms == "jekyll" and not publish:
        frontmatter = frontmatter.replace(
            "---\n",
            "---\npublished: false\n",
        )

    # For Ghost: convert Markdown image syntax to Ghost-compatible
    if cms == "ghost":
        body = _ghost_compat(body)

    return frontmatter + "\n" + body


def export_to_html(
    draft: Draft,
    seo: SEOResults | None = None,
    title: str = "",
) -> str:
    """Basic HTML export for email or landing pages."""
    import markdown

    body = seo.optimized_content if seo else draft.content
    html_body = markdown.markdown(body, extensions=["tables", "fenced_code"])

    meta = ""
    if seo:
        meta = f"""
    <meta name="description" content="{seo.meta_description}">
    <meta property="og:title" content="{title or draft.angle}">
    <meta property="og:description" content="{seo.meta_description}">
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">{meta}
    <title>{title or "Content"}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; line-height: 1.7; }}
        h1 {{ border-bottom: 2px solid #eee; padding-bottom: 8px; }}
        code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
        pre {{ background: #f4f4f4; padding: 16px; border-radius: 6px; overflow-x: auto; }}
        blockquote {{ border-left: 4px solid #4F8FE8; margin-left: 0; padding-left: 16px; color: #555; }}
    </style>
</head>
<body>
{html_body}
</body>
</html>"""


def _ghost_compat(text: str) -> str:
    """Convert Markdown for Ghost compatibility."""
    # Ghost supports standard Markdown but not all variants
    text = re.sub(r"!\[\]\((https?://[^\)]+)\)", r'![](<card>\1</card>)', text)
    return text
