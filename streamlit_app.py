"""
Streamlit web UI for Content Creation Agent.
Brief → multiple drafts → SEO optimization → CMS export.
"""

import streamlit as st

st.set_page_config(page_title="Content Creation Agent", page_icon="✍️")
st.title("✍️ Content Creation Agent")
st.markdown(
    "Enter a content brief → generate 3 SEO-optimized drafts → export to Markdown with frontmatter."
)

# ── Session state ─────────────────────────────────────────────────────────────

if "drafts" not in st.session_state:
    st.session_state.drafts = []
if "selected_idx" not in st.session_state:
    st.session_state.selected_idx = None
if "seo_results" not in st.session_state:
    st.session_state.seo_results = {}
if "show_seo" not in st.session_state:
    st.session_state.show_seo = {}


# ── Sidebar: Brief Input ────────────────────────────────────────────────────

st.sidebar.title("📝 Content Brief")

with st.sidebar:
    with st.expander("Brief format guide", expanded=False):
        st.markdown("""
**Simple free-text:**
`Write a blog post about AI agents for SaaS teams`

**Structured format:**
```
Topic: AI agents for SaaS teams
Tone: friendly
Audience: engineering managers
Goal: persuade
Keywords: AI agents, automation, productivity
Format: blog_post
```
        """)

    raw_brief = st.text_area(
        "Your brief",
        placeholder="Describe the content you want to create...",
        height=120,
        help="Enter a free-text or structured brief",
    )

    col_gen1, col_gen2 = st.columns(2)
    generate_btn = col_gen1.button("✍️ Generate", use_container_width=True)
    clear_btn = col_gen2.button("🗑️ Clear", use_container_width=True)

    if clear_btn:
        for key in ["drafts", "selected_idx", "seo_results", "show_seo", "current_brief"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

# ── Generate ────────────────────────────────────────────────────────────────

if generate_btn and raw_brief:
    brief = None
    with st.spinner("Parsing brief..."):
        from brief_parser import parse_brief
        brief = parse_brief(raw_brief)
        st.session_state.current_brief = brief

    with st.spinner(f"Generating {len(st.session_state.drafts) or 3} drafts..."):
        from draft_generator import generate_drafts
        drafts = generate_drafts(brief, n=3)
        st.session_state.drafts = drafts
        st.session_state.selected_idx = 0
        st.session_state.seo_results = {}
        st.session_state.show_seo = {d.version: False for d in drafts}

    st.rerun()

# ── Draft Selection + Display ──────────────────────────────────────────────

if st.session_state.drafts:
    st.markdown("## 📄 Drafts")

    tabs = st.tabs([f"**{d.version}** — {d.angle}" for d in st.session_state.drafts])

    for tab, draft in zip(tabs, st.session_state.drafts):
        with tab:
            col_sel, col_wc = st.columns([5, 1])
            is_selected = st.session_state.selected_idx == st.session_state.drafts.index(draft)
            sel = col_sel.checkbox("✓ Select this draft", value=is_selected, key=f"sel_{draft.version}")
            col_wc.caption(f"{draft.word_count} words")

            st.markdown(draft.content)

            # SEO section
            sep = st.session_state.show_seo.get(draft.version, False)
            with st.expander("🔍 SEO Analysis", expanded=sep):
                seo_key = f"seo_{draft.version}"
                if seo_key not in st.session_state.seo_results:
                    with st.spinner("Running SEO analysis..."):
                        from seo_optimizer import optimize_seo
                        brief = st.session_state.get("current_brief")
                        keywords = brief.keywords if brief else []
                        seo = optimize_seo(draft.content, keywords, title=brief.topic if brief else "")
                        st.session_state.seo_results[seo_key] = seo

                seo = st.session_state.seo_results[seo_key]

                # SEO metrics
                m_col1, m_col2, m_col3 = st.columns(3)
                m_col1.metric("Reading time", f"{seo.reading_time_minutes} min")
                m_col2.metric("Readability", seo.readability_score.title())
                if seo.keyword_density:
                    top_kw = max(seo.keyword_density, key=seo.keyword_density.get)
                    m_col3.metric("Top keyword", f"{top_kw} ({seo.keyword_density[top_kw]}%)")
                else:
                    m_col3.metric("Top keyword", "—")

                # Keyword densities
                if seo.keyword_density:
                    st.markdown("**Keyword densities:**")
                    for kw, density in seo.keyword_density.items():
                        bar_color = "normal" if density <= 4 else "inverse"
                        st.progress(min(density / 5, 1.0), text=f"{kw}: {density}%",)

                # Meta
                st.markdown("**Meta:**")
                st.text_input("Meta title", seo.meta_title, disabled=True)
                st.text_area("Meta description", seo.meta_description, disabled=True, height=80)

                # Improvements
                if seo.improvements:
                    with st.expander(f"📋 Improvements ({len(seo.improvements)})"):
                        for imp in seo.improvements:
                            st.markdown(f"- {imp}")

                # Optimized content toggle
                if st.checkbox("Show optimized content", key=f"show_opt_{draft.version}"):
                    st.markdown("**Optimized version:**")
                    st.markdown(seo.optimized_content)

            if sel:
                st.session_state.selected_idx = st.session_state.drafts.index(draft)

    # ── Export ──────────────────────────────────────────────────────────────
    if st.session_state.selected_idx is not None:
        st.markdown("---")
        st.markdown("## 📤 Export")

        selected_draft = st.session_state.drafts[st.session_state.selected_idx]
        seo_key = f"seo_{selected_draft.version}"
        seo = st.session_state.seo_results.get(seo_key)

        exp_col1, exp_col2, exp_col3 = st.columns(3)
        cms_choice = exp_col1.selectbox(
            "CMS",
            ["generic", "ghost", "wordpress", "jekyll", "notion"],
            index=0,
        )
        title_input = exp_col2.text_input("Title", value=selected_draft.content.split("\n")[0][2:] if "\n" in selected_draft.content else "")
        tags_input = exp_col3.text_input("Tags (comma-sep)", placeholder="AI, SaaS, automation")

        tags = [t.strip() for t in tags_input.split(",")] if tags_input else []

        if st.button("📥 Download Markdown", use_container_width=True):
            from cms_exporter import export_to_markdown
            md = export_to_markdown(
                selected_draft,
                seo=seo,
                title=title_input,
                tags=tags,
                cms=cms_choice,
            )
            filename = f"{title_input[:40] or 'content'}.md".replace(" ", "-").lower()
            st.download_button(
                "⬇️ Download .md",
                data=md,
                file_name=filename,
                mime="text/markdown",
                use_container_width=True,
            )
            with st.expander("📄 Preview frontmatter"):
                frontmatter = md.split("---")[1] if "---" in md else "No frontmatter"
                st.code(frontmatter, language="yaml")

elif not generate_btn:
    st.info("👈 Enter a content brief in the sidebar to get started.")
