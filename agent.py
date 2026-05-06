"""
CLI for Content Creation Agent.

Usage:
  echo "Write a blog post about AI agents for SaaS teams" | python agent.py
  python agent.py --brief "Topic: AI in SaaS\nTone: friendly\nKeywords: AI agents, automation, SaaS"
"""

import argparse
import sys

from brief_parser import parse_brief
from draft_generator import generate_drafts
from seo_optimizer import optimize_seo
from cms_exporter import export_to_markdown


def main():
    parser = argparse.ArgumentParser(description="Content Creation Agent")
    parser.add_argument("--brief", "-b", help="Content brief text")
    parser.add_argument("--keywords", "-k", help="Comma-separated keywords override")
    parser.add_argument("--n", "-n", type=int, default=3, help="Number of drafts (default: 3)")
    parser.add_argument("--cms", default="generic", choices=["ghost", "wordpress", "jekyll", "notion", "generic"])
    parser.add_argument("--export", "-e", help="Export selected draft to file")
    args = parser.parse_args()

    # Get brief
    raw_brief = args.brief or sys.stdin.read().strip()
    if not raw_brief:
        print("Error: no brief provided. Use --brief or pipe content to stdin.")
        return

    print("=" * 60)
    print("Content Creation Agent")
    print("=" * 60)
    print(f"\nBrief: {raw_brief[:80]}{'...' if len(raw_brief) > 80 else ''}")

    # Parse
    brief = parse_brief(raw_brief)
    if args.keywords:
        brief.keywords = [k.strip() for k in args.keywords.split(",")]
    print(f"\nParsed — Topic: {brief.topic} | Tone: {brief.tone} | Length: {brief.target_length}")
    if brief.keywords:
        print(f"Keywords: {', '.join(brief.keywords)}")

    # Drafts
    print(f"\nGenerating {args.n} drafts...")
    drafts = generate_drafts(brief, n=args.n)
    for d in drafts:
        print(f"\n  [{d.version}] {d.angle} — {d.word_count} words")

    # SEO on first draft
    print(f"\nOptimizing {drafts[0].version} for SEO...")
    seo = optimize_seo(drafts[0].content, brief.keywords, title=brief.topic)
    print(f"  Readability: {seo.readability_score} | Reading time: {seo.reading_time_minutes}min")
    if seo.keyword_density:
        for kw, density in seo.keyword_density.items():
            print(f"  '{kw}': {density}% density")
    if seo.improvements:
        for imp in seo.improvements[:3]:
            print(f"  → {imp}")

    # Export
    if args.export:
        md = export_to_markdown(drafts[0], seo, cms=args.cms)
        with open(args.export, "w") as f:
            f.write(md)
        print(f"\n✓ Exported to {args.export}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
