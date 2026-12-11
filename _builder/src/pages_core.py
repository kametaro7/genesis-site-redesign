"""Core pages generator for the redesigned Genesis website.

Emits:
  - index.html (8-section flagship editorial Top page)
  - works/index.html (3-axis AND filterable Works archive)
  - works/case-*.html (all 12+ flagship case detail pages with honest cost breakdown & lightbox)
  - concept-book/index.html (Digital Concept Book with chapters & Print-to-PDF layout)
  - brand-kit/index.html (Interactive Logo & Brand Guidelines + 15-point Photo Checklist)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import quote

import layout
from layout import (
    esc,
    format_budget,
    nl2br,
    paragraphs,
    rel_url,
    render_breadcrumb,
    render_cta_band,
    render_page_header,
    render_picture,
    render_section_head,
    render_work_card,
)


# ---------------------------------------------------------------------------
# Helpers aligned with verified data/*.json & media_manifest.json
# ---------------------------------------------------------------------------

def _get_hero_slides(ctx: dict[str, Any]) -> list[dict[str, str]]:
    """Collect PC/SP hero slides combining media_manifest.json + pages_content.hero.slides."""
    media = ctx.get("media") or {}
    pc = ctx.get("pages_content") or {}
    pc_slides = (pc.get("hero") or {}).get("slides") or []
    pc_captions = {
        str(s.get("id")): str(s.get("caption_ja") or "")
        for s in pc_slides
        if isinstance(s, dict) and s.get("id")
    }

    hero_list = media.get("hero") or media.get("hero_slides") or []
    slides: list[dict[str, str]] = []

    if isinstance(hero_list, list) and hero_list:
        for idx, item in enumerate(hero_list, start=1):
            if not isinstance(item, dict):
                continue
            sid = str(item.get("id") or f"hero-{idx:02d}")
            pc_src = item.get("pc_webp") or item.get("pc") or item.get("webp") or item.get("path") or ""
            sp_src = item.get("sp_webp") or item.get("sp") or pc_src
            alt = item.get("alt") or pc_captions.get(sid) or f"株式会社ジェネシス 注文住宅 建築実例 {idx}"
            caption = item.get("caption") or item.get("title") or pc_captions.get(sid) or alt
            if pc_src:
                slides.append({"pc": str(pc_src), "sp": str(sp_src), "alt": str(alt), "caption": str(caption)})

    if not slides:
        for idx in range(1, 6):
            sid = f"hero-{idx:02d}"
            pc_rel = f"assets/images/hero/{sid}-pc.webp"
            sp_rel = f"assets/images/hero/{sid}-sp.webp"
            if (ctx["site_root"] / pc_rel).exists():
                cap = pc_captions.get(sid) or (
                    pc_slides[idx - 1].get("caption_ja")
                    if idx - 1 < len(pc_slides) and isinstance(pc_slides[idx - 1], dict)
                    else f"株式会社ジェネシス 建築実例 {idx:02d}"
                )
                slides.append(
                    {
                        "pc": pc_rel,
                        "sp": sp_rel if (ctx["site_root"] / sp_rel).exists() else pc_rel,
                        "alt": str(cap),
                        "caption": str(cap),
                    }
                )

    if not slides:
        cap0 = pc_captions.get("hero-01") or "中庭の光とモルタル土間がつなぐ、吉祥寺基準の住まい"
        slides.append(
            {
                "pc": "assets/logo/ogp-default.jpg",
                "sp": "assets/logo/ogp-default.jpg",
                "alt": cap0,
                "caption": cap0,
            }
        )
    return slides


def _section_image(ctx: dict[str, Any], key: str, fallback_rel: str) -> str:
    media = ctx.get("media") or {}
    sections = media.get("sections") or {}
    if isinstance(sections, dict) and key in sections:
        entry = sections[key]
        if isinstance(entry, dict):
            for field in ("webp", "path", "src", "jpg"):
                if entry.get(field):
                    return str(entry[field]).lstrip("/")
        elif isinstance(entry, str):
            return entry.lstrip("/")
    if (ctx["site_root"] / fallback_rel).exists():
        return fallback_rel
    return "assets/logo/ogp-default.jpg"


def _get_work_gallery(work: dict[str, Any], ctx: dict[str, Any]) -> list[dict[str, str]]:
    """Collect curated photo list for a case detail page, pairing captions from works.json & manifest."""
    work_id = str(work.get("id") or "case-01")
    title = str(work.get("title") or "施工事例")
    work_captions = work.get("photo_captions") if isinstance(work.get("photo_captions"), list) else []
    items: list[dict[str, str]] = []

    def cap_for(idx: int, fallback: str) -> str:
        if idx < len(work_captions) and work_captions[idx]:
            return str(work_captions[idx])
        return fallback

    # 1. Check media_manifest.json -> works[work_id]
    media = ctx.get("media") or {}
    works_media = media.get("works") or {}
    wm_entry = works_media.get(work_id) if isinstance(works_media, dict) else None

    if isinstance(wm_entry, dict):
        gallery = wm_entry.get("gallery") or wm_entry.get("photos") or wm_entry.get("images") or []
        if isinstance(gallery, list):
            for idx, g in enumerate(gallery):
                if isinstance(g, dict):
                    src = g.get("webp") or g.get("path") or g.get("src") or g.get("jpg") or ""
                    alt = str(g.get("alt") or cap_for(idx, f"{title} 建築写真 {idx + 1}"))
                    cap = str(g.get("caption") or cap_for(idx, alt))
                    if src:
                        items.append({"src": str(src).lstrip("/"), "alt": alt, "caption": cap})
                elif isinstance(g, str):
                    cap = cap_for(idx, f"{title} 建築写真 {idx + 1}")
                    items.append({"src": g.lstrip("/"), "alt": cap, "caption": cap})
    elif isinstance(wm_entry, list):
        for idx, g in enumerate(wm_entry):
            if isinstance(g, dict):
                src = g.get("webp") or g.get("path") or g.get("jpg") or ""
                alt = str(g.get("alt") or cap_for(idx, f"{title} 建築写真 {idx + 1}"))
                cap = str(g.get("caption") or cap_for(idx, alt))
                if src:
                    items.append({"src": str(src).lstrip("/"), "alt": alt, "caption": cap})

    # 2. Discover 01.webp..08.webp on disk
    if not items:
        case_dir = ctx["site_root"] / "assets" / "images" / "works" / work_id
        if case_dir.exists():
            webps = sorted(p for p in case_dir.glob("*.webp") if p.stem != "cover")
            if not webps:
                webps = sorted(case_dir.glob("*.webp"))
            for idx, p in enumerate(webps):
                rel = f"assets/images/works/{work_id}/{p.name}"
                entry = layout.get_media_entry(ctx, rel)
                alt = str(entry.get("alt") or cap_for(idx, f"{title} 建築カット {idx + 1:02d}"))
                cap = str(entry.get("caption") or cap_for(idx, alt))
                items.append({"src": rel, "alt": alt, "caption": cap})

    if not items:
        cover = f"assets/images/works/{work_id}/cover.webp"
        fallback_src = cover if (ctx["site_root"] / cover).exists() else "assets/logo/ogp-default.jpg"
        items.append({"src": fallback_src, "alt": title, "caption": cap_for(0, title)})
    return items


def _find_linked_architect(work: dict[str, Any], architects: list[dict[str, Any]]) -> dict[str, Any] | None:
    aid = work.get("architect_id")
    aname = work.get("architect_name") or work.get("architect")
    for arch in architects:
        if aid and str(arch.get("id")) == str(aid):
            return arch
        if aname and str(arch.get("name")) == str(aname):
            return arch
    return None


def _find_linked_voice(work: dict[str, Any], voices: list[dict[str, Any]]) -> dict[str, Any] | None:
    vid = work.get("voice_id")
    wid = work.get("id")
    for v in voices:
        if vid and str(v.get("id")) == str(vid):
            return v
        if wid and str(v.get("linked_case_id") or v.get("work_id") or v.get("case_id")) == str(wid):
            return v
    return None


def _fukuya_branch_list(ctx: dict[str, Any]) -> list[str]:
    cfg = ctx.get("config") or {}
    fb = cfg.get("fukuya_branches")
    if isinstance(fb, dict):
        names = []
        for group_key in ("tokyo_tama", "tokyo_23"):
            for item in fb.get(group_key) or []:
                if isinstance(item, dict) and item.get("branch"):
                    names.append(f"{item['branch']}（{item.get('area', '')}）" if item.get("area") else str(item["branch"]))
        if names:
            return names
    return ["吉祥寺店", "立川店", "調布店", "府中店", "八王子店", "荻窪店", "石神井公園店", "赤羽店", "錦糸町店", "北千住店"]


def _flatten_parens(text: str) -> str:
    """Prevent nested Japanese parentheses by flattening inner parens cleanly."""
    clean = str(text or "").strip()
    if "（" in clean:
        clean = clean.replace("（", "・").replace("）", "")
    if "(" in clean:
        clean = clean.replace("(", "・").replace(")", "")
    return clean.strip("・")


def _wrap_hero_phrases(text: str) -> str:
    """Wrap semantic Japanese phrases in <span class="ib"> to avoid orphan mid-word splits."""
    phrases = [
        "東京の限られた敷地に、",
        "建築家とつくる、",
        "静かで",
        "高性能な",
        "自由設計。",
        "独立建築家10名との",
        "回数無制限の対話",
        "4工法・",
        "全棟構造計算＆気密測定",
        "FUKUYAグループの",
        "土地探し。",
        "吉祥寺を拠点に、",
        "総額3,000万〜5,000万円台の",
        "確かな注文住宅を。",
    ]
    out = nl2br(text)
    for ph in phrases:
        escaped_ph = esc(ph)
        if escaped_ph in out:
            out = out.replace(escaped_ph, f'<span class="ib">{escaped_ph}</span>')
    return out


# ---------------------------------------------------------------------------
# 1. Top Page (index.html) — 8-Section Flagship Editorial Experience
# ---------------------------------------------------------------------------

def render_index(ctx: dict[str, Any]) -> None:
    page_path = "index.html"
    works: list[dict[str, Any]] = ctx.get("works") or []
    architects: list[dict[str, Any]] = ctx.get("architects") or []
    voices: list[dict[str, Any]] = ctx.get("voices") or []
    pc: dict[str, Any] = ctx.get("pages_content") or {}
    hero_cfg = pc.get("hero") if isinstance(pc.get("hero"), dict) else {}

    hero_slides = _get_hero_slides(ctx)
    slide_items_html = []
    for i, slide in enumerate(hero_slides):
        active_cls = " is-active" if i == 0 else ""
        pic = render_picture(
            page_path,
            slide["pc"],
            ctx,
            sp_src=slide["sp"],
            alt=slide["alt"],
            loading="eager" if i == 0 else "lazy",
            fetchpriority="high" if i == 0 else "",
        )
        slide_items_html.append(
            f'<figure class="hero__slide{active_cls}" data-hero-slide data-caption="{esc(slide["caption"])}" aria-hidden="{"false" if i == 0 else "true"}">'
            f"{pic}</figure>"
        )

    hero_eyebrow = str(hero_cfg.get("eyebrow") or "KICHIJOJI ARCHITECTURAL CUSTOM HOMES — EST. 2007")
    hero_tagline = str(hero_cfg.get("tagline_ja") or "東京の限られた敷地に、\n建築家とつくる、静かで高性能な自由設計。")
    hero_subtitle = str(
        hero_cfg.get("subtitle")
        or "独立建築家10名との回数無制限の対話 × 4工法・全棟構造計算＆気密測定 × FUKUYAグループの土地探し。吉祥寺を拠点に、総額3,000万〜5,000万円台の確かな注文住宅を。"
    )

    # Selected works (prioritize featured=True, top 6)
    featured_pool = [w for w in works if w.get("featured")]
    featured_works = (featured_pool if len(featured_pool) >= 6 else works)[:6]
    works_cards = []
    for idx, w in enumerate(featured_works):
        span_cls = (
            "featured-works__item--wide" if idx == 0
            else "featured-works__item" if idx == 1
            else "featured-works__item--half"
        )
        works_cards.append(
            f'<div class="{span_cls}">{render_work_card(w, page_path, ctx)}</div>'
        )

    # Architects preview (first 4)
    arch_cards_html = []
    for a in architects[:4]:
        aid = esc(a.get("id") or "")
        name = esc(a.get("name") or "")
        office = esc(a.get("office") or "")
        tags = "".join(
            f'<span class="tag">{esc(t)}</span>'
            for t in (a.get("specialty_tags") or [])[:3]
        )
        bio = esc(a.get("bio") or "")
        arch_cards_html.append(f"""
<article class="architect-card" data-reveal>
  <div class="architect-card__head">
    <h3 class="architect-card__name">{name}</h3>
    <span class="architect-card__office">{office}</span>
  </div>
  <div class="tag-list">{tags}</div>
  <p class="architect-card__bio">{bio}</p>
  <div style="margin-top:auto;padding-top:8px">
    <a class="link-editorial" href="{esc(rel_url(page_path, f'concept/index.html#architect-{aid}'))}">プロフィールを見る<span class="btn__arrow" aria-hidden="true">→</span></a>
  </div>
</article>
""".strip())

    # 4 Construction Methods preview from pages_content.performance.methods_matrix
    perf_cfg = pc.get("performance") if isinstance(pc.get("performance"), dict) else {}
    methods_data = perf_cfg.get("methods_matrix") or []
    methods_html = []
    for idx, m in enumerate(methods_data[:4], start=1):
        m_name = str(m.get("name") or "")
        m_tag = str(m.get("tag") or "")
        m_desc = str(m.get("summary") or m.get("strengths") or "")
        methods_html.append(f"""
<article class="step-card" data-reveal>
  <span class="step-card__num">0{idx}</span>
  <p style="margin:0;font-size:0.75rem;letter-spacing:0.08em;color:var(--color-accent-ink)">{esc(m_tag)}</p>
  <h3 class="step-card__title">{esc(m_name)}</h3>
  <p style="font-size:var(--text-sm);color:var(--color-muted);margin:0">{esc(m_desc)}</p>
</article>
""".strip())

    # Curated Owner Voices preview (first 2)
    voices_html = []
    for v in voices[:2]:
        v_head = str(v.get("headline") or "お客様の声")
        v_body = str(v.get("quote_short") or "")
        v_client = str(v.get("client") or v.get("area") or "")
        themes = v.get("themes") or []
        tags_html = "".join(f'<span class="tag">{esc(t)}</span>' for t in themes[:2] if t)
        linked_case = v.get("linked_case_id")
        case_link = (
            f'<a class="link-editorial" href="{esc(rel_url(page_path, f"works/{linked_case}.html"))}">該当事例を見る</a>'
            if linked_case
            else f'<a class="link-editorial" href="{esc(rel_url(page_path, "voices/index.html"))}">詳しく読む</a>'
        )
        voices_html.append(f"""
<article class="voice-card" data-reveal>
  <div class="tag-list">{tags_html}</div>
  <blockquote class="voice-card__quote" style="margin:0">「{esc(v_head)}」</blockquote>
  <p class="voice-card__body">{esc(v_body)}</p>
  <div class="voice-card__foot">
    <span>{esc(v_client)}</span>
    {case_link}
  </div>
</article>
""".strip())

    # Events preview (first 3 from pages_content.events.items)
    events_cfg = pc.get("events") if isinstance(pc.get("events"), dict) else {}
    events_list = events_cfg.get("items") if isinstance(events_cfg.get("items"), list) else []
    event_cards_html = []
    for idx, ev in enumerate(events_list[:3]):
        ev_key = str(ev.get("image_key") or ["events-ob", "events-consult", "events-land"][idx])
        ev_img = _section_image(ctx, ev_key, f"assets/images/sections/{ev_key}.webp")
        ev_title = str(ev.get("title") or "")
        ev_cat = str(ev.get("category") or "EVENT")
        ev_desc = str(ev.get("subtitle") or ev.get("description") or "")
        ev_dur = str(ev.get("duration") or "完全予約制")
        ev_id = str(ev.get("id") or f"event-{idx + 1}")
        ev_param = quote(ev_title, safe="") if ev_title else quote(ev_id, safe="")
        event_cards_html.append(f"""
<article class="work-card" data-reveal>
  <a class="work-card__link" href="{esc(rel_url(page_path, f'events/index.html?event={ev_param}#reserve'))}">
    <div class="work-card__media">{render_picture(page_path, ev_img, ctx, alt=ev_title)}</div>
    <div class="work-card__body">
      <div class="work-card__top">
        <span class="work-card__num">{esc(ev_cat)}</span>
        <span>{esc(ev_dur)}</span>
      </div>
      <h3 class="work-card__title">{esc(ev_title)}</h3>
      <p style="margin:4px 0 0;font-size:var(--text-xs);color:var(--color-muted);line-height:1.8">{esc(ev_desc)}</p>
    </div>
  </a>
</article>
""".strip())

    land_cfg = pc.get("land") if isinstance(pc.get("land"), dict) else {}
    land_img = _section_image(ctx, "land", "assets/images/sections/land.webp")
    perf_img = _section_image(ctx, "performance", "assets/images/sections/performance.webp")

    body = f"""
<!-- Section 1: Full-Viewport Architectural Hero (Zero Popups, Zero Badges) -->
<section class="hero" aria-label="代表建築実例スライド" data-hero-slider data-hero-sentinel tabindex="0">
  <div class="hero__slides">
    {"".join(slide_items_html)}
  </div>
  <div class="hero__overlay">
    <div class="container">
      <div class="hero__content">
        <div>
          <p class="hero__eyebrow">{esc(hero_eyebrow)}</p>
          <h1 class="hero__title">{_wrap_hero_phrases(hero_tagline)}</h1>
          <p class="hero__sub">{_wrap_hero_phrases(hero_subtitle)}</p>
        </div>
        <div class="hero__controls">
          <p class="hero__caption" data-hero-caption>{esc(hero_slides[0]["caption"])}</p>
          <div class="hero__pager">
            <span class="hero__counter tnum" data-hero-counter>01 / {len(hero_slides):02d}</span>
            <div class="hero__progress" aria-hidden="true">
              <div class="hero__progress-bar" data-hero-progress></div>
            </div>
            <div class="hero__arrows">
              <button type="button" class="hero__arrow" aria-label="前のスライド" data-hero-prev>‹</button>
              <button type="button" class="hero__arrow" aria-label="次のスライド" data-hero-next>›</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>

<!-- Section 2: Brand Statement & Architectural Trust Metrics -->
<section class="section">
  <div class="container">
    <div class="statement-grid" data-reveal>
      <div>
        <p class="eyebrow">OUR PHILOSOPHY</p>
        <h2 class="statement__heading">建築家の自由設計と、<br>隠さない総額・施工の安心を<br>ひとつにする。</h2>
      </div>
      <div class="statement__body">
        <p>東京の狭小地・旗竿地・変形地において、既製モジュールの住宅では引き出せない光と風があります。ジェネシスは、独立して活躍する10名の外部パートナー建築家（一級建築士事務所中心）から相性の合う一人を選び、ご納得いくまで回数無制限で対話を重ねる自由設計を行っています。</p>
        <p>設計と施工を分離して提携工務店任せにするのではなく、請負契約・現場品質管理・長期アフターサポートまで地元・吉祥寺のジェネシスが一本化。建物総額3,000万〜5,000万円台を中心に、本体工事費だけでなく別途費用・設計料を含めた「正直な総額内訳」を最初から開示します。</p>
        <div style="margin-top:24px;display:flex;flex-wrap:wrap;gap:18px;align-items:center">
          <a class="link-editorial" href="{esc(rel_url(page_path, 'concept/index.html'))}">家づくり・建築家について詳しく<span class="btn__arrow" aria-hidden="true">→</span></a>
          <a class="link-editorial" href="{esc(rel_url(page_path, 'concept-book/index.html'))}">デジタルコンセプトブックを読む<span class="btn__arrow" aria-hidden="true">→</span></a>
        </div>
      </div>
    </div>

    <div class="metric-grid" style="margin-top:clamp(44px,6vw,72px)" data-reveal>
      <div class="metric-card">
        <span class="metric-card__label">吉祥寺での実績</span>
        <div class="metric-card__value tnum">20<span class="metric-card__unit">周年</span></div>
        <p class="metric-card__note">2007年2月創業・福屋ホールディングス100%グループ会社</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">累計施工実例</span>
        <div class="metric-card__value tnum">190<span class="metric-card__unit">邸超</span></div>
        <p class="metric-card__note">本体・別途・設計料まで実例ページで正直に税込公開</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">外部パートナー建築家</span>
        <div class="metric-card__value tnum">10<span class="metric-card__unit">名</span></div>
        <p class="metric-card__note">打ち合わせ回数無制限・初回プランとお見積りまで無料</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">公開中の現場記録</span>
        <div class="metric-card__value tnum">299<span class="metric-card__unit">棟</span></div>
        <p class="metric-card__note">引渡済299件＋建築中52件の施工プロセスを可視化</p>
      </div>
    </div>
  </div>
</section>

<!-- Section 3: Selected Works -->
<section class="section section--surface">
  <div class="container">
    {render_section_head(
        "SELECTED WORKS",
        "建築家の設計と、正直な価格の記録。",
        "LIXILメンバーズコンテスト2025・2024受賞邸宅をはじめ、中庭コートハウス、間口3mのSE構法ガレージハウス、9坪の狭小3階建てまで。厳選した代表12邸をエリア・面積・総額とともにご紹介します。",
        action_href="works/index.html",
        action_label="施工事例を予算・敷地・工法で探す",
        current_page=page_path,
    )}
    <div class="featured-works">
      {"".join(works_cards)}
    </div>
  </div>
</section>

<!-- Section 4: 10 Independent Partner Architects -->
<section class="section">
  <div class="container">
    {render_section_head(
        "ARCHITECTS",
        "作風の異なる10名の独立建築家から選ぶ。",
        "社内テンプレートに当てはめるのではなく、敷地条件やご家族の美意識に最も響く建築家をマッチング。回数制限のない対話を通じて、世界にひとつの住まいを磨き上げます。",
        action_href="concept/index.html#architects",
        action_label="10名の建築家プロフィールをすべて見る",
        current_page=page_path,
    )}
    <div class="architect-grid">
      {"".join(arch_cards_html)}
    </div>
  </div>
</section>

<!-- Section 5: 4 Construction Methods & Quantified Performance Proof -->
<section class="section section--card section--border-top section--border-bottom">
  <div class="container">
    {render_section_head(
        "STRUCTURE & PERFORMANCE",
        "土地と暮らしに最適化する4工法と、全棟検証。",
        "単一工法を押し付けるのではなく、SE構法・SW工法・木造軸組工法・APS工法の4つから敷地の制約とご予算に合わせて最適解を設計。全棟で許容応力度計算と気密測定を実施します。",
        action_href="performance/index.html",
        action_label="4工法比較表・性能・60年サポートを見る",
        current_page=page_path,
    )}
    <div class="step-grid">
      {"".join(methods_html)}
    </div>
    <div class="split-feature" style="margin-top:clamp(40px,5vw,64px)" data-reveal>
      <div class="split-feature__media">
        {render_picture(page_path, perf_img, ctx, alt="全棟構造計算と気密測定による高性能な注文住宅")}
      </div>
      <div>
        <p class="eyebrow">TRANSPARENT QUALITY</p>
        <h3 class="split-feature__title">数値の裏付けと、長期サポートの条件まで誠実に。</h3>
        <p class="split-feature__text">耐震等級3を基本性能とする全棟での許容応力度計算、上棟後の現場気密測定（C値測定）、第三者機関（JIO）による構造・防水検査、住宅性能評価機関の断熱検査を徹底。「家価値60年サポート」についても初期20年の範囲と延長メンテナンス条件を契約前に明示します。</p>
        <div class="tag-list" style="margin-top:18px">
          <span class="tag tag--brass">全棟 許容応力度計算</span>
          <span class="tag tag--brass">全棟 気密測定</span>
          <span class="tag tag--brass">HEAT20 G1・G2基準目標</span>
          <span class="tag tag--brass">家価値60年サポート対応</span>
        </div>
        <div style="margin-top:24px">
          <a class="btn" href="{esc(rel_url(page_path, 'performance/index.html'))}">性能・保証の詳細を見る<span class="btn__arrow" aria-hidden="true">→</span></a>
        </div>
      </div>
    </div>
  </div>
</section>

<!-- Section 6: FUKUYA Group Land Sourcing Dignity Banner -->
<section class="section section--surface">
  <div class="container">
    <div class="split-feature split-feature--reverse" data-reveal>
      <div class="split-feature__media">
        {render_picture(page_path, land_img, ctx, alt="都市部の土地条件を読み解く建築目線の土地探し")}
      </div>
      <div>
        <p class="eyebrow">LAND SOURCING × FUKUYA GROUP</p>
        <h2 class="split-feature__title">{esc(land_cfg.get("heading") or "建築の視点で、東京の土地を見極める。")}</h2>
        <p class="split-feature__text">{esc(land_cfg.get("fukuya_dignity_body") or "福屋ホールディングス100%グループ会社として、福屋不動産販売の東京都内10店舗と連携。購入前に法規制・斜線制限・付帯工事費目安と参考ボリュームプランを無料診断します。")}</p>
        <div style="margin-top:24px">
          <a class="btn btn--primary" href="{esc(rel_url(page_path, 'land/index.html'))}">福屋グループ連携の土地探しを知る<span class="btn__arrow" aria-hidden="true">→</span></a>
        </div>
      </div>
    </div>
  </div>
</section>

<!-- Section 7: Owner Voices & Site Transparency -->
<section class="section">
  <div class="container">
    {render_section_head(
        "VOICES & SITE RECORDS",
        "57組のお施主様の声と、299棟の現場の記録。",
        "良い面だけを並べるのではなく、打合せ記録の書面共有から第三者検査・施工中の現場レポートまでを包み隠さず公開。引き渡し後も続くお施主様との関係が、私たちの誇りです。",
        action_href="voices/index.html",
        action_label="お客様の声・現場の記録をすべて見る",
        current_page=page_path,
    )}
    <div class="voice-grid">
      {"".join(voices_html)}
    </div>
    <div class="editorial-callout" style="margin-top:32px" data-reveal>
      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:20px">
        <div style="max-width:66ch">
          <p class="eyebrow">FIELD TRANSPARENCY</p>
          <h3 class="editorial-callout__title" style="margin-top:8px">打合せの想いを、現場監督へ正確に手渡す仕組み</h3>
          <p style="margin:0;font-size:var(--text-sm);color:var(--color-muted)">設計打合せ仕様書・図面の一元管理、上棟・配線・造作の現地立会い確認、第三者機関（JIO）検査＋全棟気密測定、そして299棟の引渡済レポート・52棟の建築中レポート公開によって施工品質の透明性を担保しています。</p>
        </div>
        <a class="btn" href="{esc(rel_url(page_path, 'performance/index.html#quality'))}">現場品質管理フローを見る<span class="btn__arrow" aria-hidden="true">→</span></a>
      </div>
    </div>
  </div>
</section>

<!-- Section 8: Events & OB様宅訪問会 -->
<section class="section section--surface">
  <div class="container">
    {render_section_head(
        "EVENTS & OB VISITS",
        "リアルな住まいと出会う、見学会・相談会。",
        "高額な維持費がかかる常設展示場を持たない代わりに、実際に暮らしているお施主様邸を訪ねる「OB様宅訪問会」と、建築の専門家が直接お応えする個別相談会・オンライン相談会を開催しています。",
        action_href="events/index.html",
        action_label="見学会・相談会一覧と空き枠予約へ",
        current_page=page_path,
    )}
    <div class="works-grid">
      {"".join(event_cards_html)}
    </div>
  </div>
</section>

{render_cta_band(page_path, dark=False)}
""".strip()

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="東京・吉祥寺の建築家注文住宅｜株式会社ジェネシス",
        full_title=True,
        description="東京・吉祥寺を拠点に、独立建築家10名との回数無制限の対話と4工法・全棟構造計算・気密測定、FUKUYAグループの土地探し連携で総額3,000万〜5,000万円台の自由設計注文住宅を届ける工務店ジェネシス。",
        body_html=body,
        active_nav="",
        has_hero=True,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 2. Works Archive (works/index.html) — Instant 3-Axis AND Filter
# ---------------------------------------------------------------------------

def render_works_index(ctx: dict[str, Any]) -> None:
    page_path = "works/index.html"
    works: list[dict[str, Any]] = ctx.get("works") or []
    works_meta: dict[str, Any] = ctx.get("works_meta") or {}
    f_opts = works_meta.get("filter_options") if isinstance(works_meta.get("filter_options"), dict) else {}

    def _to_pairs(raw: Any, fallback: list[tuple[str, str]]) -> list[tuple[str, str]]:
        if isinstance(raw, list) and raw:
            out = []
            for item in raw:
                if isinstance(item, dict) and "value" in item:
                    out.append((str(item["value"]), str(item.get("label") or item["value"])))
            if out:
                return out
        return fallback

    budget_options = _to_pairs(
        f_opts.get("budget_bands"),
        [
            ("all", "すべての予算帯"),
            ("-3000", "〜3,000万円"),
            ("3000-4000", "3,000〜4,000万円"),
            ("4000-5000", "4,000〜5,000万円"),
            ("5000+", "5,000万円〜"),
        ],
    )
    lot_options = _to_pairs(
        f_opts.get("lot_tags"),
        [
            ("all", "すべての敷地・特徴"),
            ("中庭・吹き抜け", "中庭・吹き抜け"),
            ("狭小・都市型", "狭小・都市型"),
            ("自然素材", "自然素材・造作"),
            ("ガレージ・二世帯", "ガレージ・二世帯"),
        ],
    )
    method_options = _to_pairs(
        f_opts.get("structure_methods"),
        [
            ("all", "すべての工法"),
            ("木造軸組工法", "木造軸組工法"),
            ("SE構法", "SE構法"),
            ("APS工法", "APS工法"),
        ],
    )

    def chips(axis: str, opts: list[tuple[str, str]]) -> str:
        return "".join(
            f'<button type="button" class="filter-chip{" is-active" if val == "all" else ""}" '
            f'data-axis="{esc(axis)}" data-value="{esc(val)}" aria-pressed="{"true" if val == "all" else "false"}">'
            f"{esc(label)}</button>"
            for val, label in opts
        )

    cards_html = "\n".join(
        render_work_card(w, page_path, ctx, show_filters_data=True) for w in works
    )

    transparency_note = str(
        works_meta.get("cost_transparency_note")
        or "ジェネシスでは建築費用の透明性を重視し、本体価格だけでなく別途工事費・設計費を含めた税込総額を公開しています。"
    )

    breadcrumbs = [("ホーム", "index.html"), ("施工事例", None)]
    body = f"""
{render_page_header(
    "WORKS",
    "施工事例",
    "累計190邸以上の実績から、都市の敷地条件やご家族の暮らしに応えた代表邸宅を厳選。予算帯・敷地条件・工法の3軸で絞り込み、本体工事費・別途費用・設計料の正直な税込内訳までご確認いただけます。",
    current_page=page_path,
    breadcrumbs=breadcrumbs,
    meta_note=f"厳選フラッグシップ {len(works)} 邸を掲載（11邸で税込総額内訳を公開）",
)}

<section class="section section--sm">
  <div class="container">
    <div class="filter-bar" data-works-filter aria-label="施工事例の絞り込み">
      <button type="button" class="filter-mobile-toggle" data-filter-mobile-toggle aria-expanded="false" aria-controls="works-filter-panel">
        <span>条件で絞り込む（<strong class="tnum" data-filter-count-inline>{len(works)} / {len(works)} 邸</strong>）</span>
        <span class="filter-mobile-toggle__icon" aria-hidden="true">+</span>
      </button>
      <div class="filter-bar__body" id="works-filter-panel">
        <div class="filter-group">
          <div class="filter-group__label">予算帯（総額）</div>
          <div class="filter-chips">{chips("budget", budget_options)}</div>
        </div>
        <div class="filter-group">
          <div class="filter-group__label">敷地・特徴</div>
          <div class="filter-chips">{chips("lot", lot_options)}</div>
        </div>
        <div class="filter-group">
          <div class="filter-group__label">構造・工法</div>
          <div class="filter-chips">{chips("method", method_options)}</div>
        </div>
        <div class="filter-status">
          <span class="tnum" data-filter-count aria-live="polite">{len(works)} / {len(works)} 邸を表示中</span>
          <button type="button" class="btn btn--sm" data-filter-reset disabled>条件をリセット</button>
        </div>
      </div>
    </div>

    <h2 class="sr-only">厳選施工事例一覧</h2>
    <div class="works-grid" data-works-grid>
      {cards_html}
    </div>

    <p style="margin-top:24px;font-size:var(--text-xs);color:var(--color-muted)">{esc(transparency_note)}</p>

    <div class="filter-empty" data-filter-empty hidden>
      <p style="font-family:var(--font-mincho);font-size:1.125rem;margin-bottom:10px">選択中の条件に一致する代表事例がありませんでした。</p>
      <p class="text-muted" style="font-size:var(--text-sm);margin-bottom:20px">Web厳選12邸以外の約180邸の実例ファイルも吉祥寺スタジオ・オンライン相談にてご覧いただけます。</p>
      <button type="button" class="btn btn--primary" data-filter-reset>絞り込み条件をすべて解除</button>
    </div>

    <div class="editorial-callout" style="margin-top:56px" data-reveal>
      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:20px">
        <div style="max-width:64ch">
          <p class="eyebrow">CONCEPT BOOK &amp; ZONING</p>
          <h2 class="editorial-callout__title" style="margin-top:8px">匿名化ゾーニング図・正直な総額内訳をまとめたデジタルコンセプトブック</h2>
          <p style="margin:0;font-size:var(--text-sm);color:var(--color-muted)">都内の個人邸は防犯・プライバシー保護のため正確な平面図の一般公開を控えております。代表的な空間ゾーニングと予算配分の目安は、オンラインで今すぐ閲覧・PDF保存できるデジタルコンセプトブックに収録しています。</p>
        </div>
        <a class="btn btn--primary" href="{esc(rel_url(page_path, 'concept-book/index.html'))}">デジタルコンセプトブックを見る<span class="btn__arrow" aria-hidden="true">→</span></a>
      </div>
    </div>
  </div>
</section>

{render_cta_band(page_path)}
""".strip()

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="施工事例",
        description="株式会社ジェネシスの注文住宅施工事例一覧。東京・吉祥寺・世田谷・杉並・練馬・渋谷などの狭小地・中庭・ガレージハウス・SE構法実例を予算帯・敷地条件・工法で絞り込めます。",
        body_html=body,
        active_nav="works",
        breadcrumbs=breadcrumbs,
        extra_js=["assets/js/works-filter.js"],
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 3. Works Detail Pages (works/case-*.html)
# ---------------------------------------------------------------------------

def render_work_detail(ctx: dict[str, Any], work: dict[str, Any], index: int, all_works: list[dict[str, Any]]) -> None:
    work_id = str(work.get("id") or f"case-{index + 1:02d}")
    page_path = f"works/{work_id}.html"
    num = work_id.replace("case-", "").upper()
    title = str(work.get("title") or "建築実例")
    area = str(work.get("area") or "東京都")
    client_label = str(work.get("client_label") or "")
    method = str(work.get("structure_method") or "木造軸組工法")
    method_raw = str(work.get("structure_method_raw") or method)
    floor_sqm = work.get("floor_area_sqm")
    floor_tsubo = work.get("floor_area_tsubo")
    site_note = str(work.get("site_area_note") or "都内都市型敷地")
    lot_tags = work.get("lot_tags") or []
    award = work.get("award") or ""
    zero_emi = bool(work.get("zero_emi"))

    cover_path = str(
        work.get("cover_image")
        or work.get("cover")
        or f"assets/images/works/{work_id}/cover.webp"
    )
    gallery = _get_work_gallery(work, ctx)

    floor_str = (
        f"{floor_sqm}㎡（{floor_tsubo}坪）" if floor_sqm and floor_tsubo
        else (f"{floor_sqm}㎡" if floor_sqm else (f"{floor_tsubo}坪" if floor_tsubo else "—"))
    )

    architects = ctx.get("architects") or []
    voices = ctx.get("voices") or []
    linked_arch = _find_linked_architect(work, architects)
    linked_voice = _find_linked_voice(work, voices)

    arch_display = (
        f"{linked_arch.get('name')}（{linked_arch.get('office') or ''}）"
        if linked_arch
        else str(work.get("architect_note") or "外部パートナー建築家とジェネシス施工管理チームの協働設計")
    )

    # Honest Cost Breakdown Box
    cb = work.get("cost_breakdown") or {}
    total_val = cb.get("total")
    body_val = cb.get("body")
    extra_val = cb.get("extra")
    design_val = cb.get("design")
    exterior_val = cb.get("exterior")
    tax_note = _flatten_parens(str(cb.get("tax_note") or "税込表示"))
    extra_note = str(
        cb.get("extra_note")
        or "※別途工事費には、付帯工事・給排水ガス引込・地盤改良・断熱仕様・造作家具等のオプション費用が含まれます。"
    )

    if total_val:
        cost_rows = []
        if body_val:
            cost_rows.append(("本体工事費", format_budget(body_val)))
        if extra_val:
            cost_rows.append(("別途工事費・オプション等", format_budget(extra_val)))
        if design_val:
            cost_rows.append(("設計・監理費", format_budget(design_val)))
        if exterior_val:
            cost_rows.append(("外構工事費", format_budget(exterior_val)))
        rows_html = "".join(
            f'<div class="cost-box__row"><span>{esc(k)}</span><span class="tnum">{esc(v)}</span></div>'
            for k, v in cost_rows
        )
        cost_html = f"""
<div class="cost-box">
  <p class="eyebrow" style="margin-bottom:10px">HONEST COST BREAKDOWN</p>
  <div class="cost-box__total">
    <span style="font-size:var(--text-sm);color:var(--color-muted)">建築総額（{esc(tax_note)}）</span>
    <strong class="cost-box__total-value tnum">{esc(format_budget(total_val))}</strong>
  </div>
  {rows_html}
  <p class="cost-box__note"><strong>別途費用の内訳解説：</strong>{esc(extra_note)}</p>
</div>
""".strip()
    else:
        budget_disp = layout._extract_work_budget_label(work)
        cost_html = f"""
<div class="cost-box">
  <p class="eyebrow" style="margin-bottom:10px">BUDGET GUIDANCE</p>
  <div class="cost-box__total">
    <span style="font-size:var(--text-sm);color:var(--color-muted)">ご予算帯の目安</span>
    <strong class="cost-box__total-value tnum">{esc(budget_disp)}</strong>
  </div>
  <p class="cost-box__note">{esc(extra_note)} お施主様のご配慮により本邸の詳細金額は個別相談にてご案内しております。</p>
</div>
""".strip()

    # Story & Highlights
    story_text = work.get("architectural_story") or work.get("summary") or ""
    highlights = work.get("highlights") or []
    highlights_html = ""
    if highlights:
        li = "".join(
            f'<li style="padding:10px 0;border-bottom:var(--hairline);font-size:var(--text-sm)">'
            f'<span style="color:var(--color-accent-ink);margin-right:10px">—</span>{esc(h)}</li>'
            for h in highlights
        )
        highlights_html = f'<ul style="border-top:var(--hairline);margin-top:20px">{li}</ul>'

    # Photo Story Grid with Lightbox
    photo_items = []
    for p_idx, p in enumerate(gallery):
        is_wide = (p_idx % 3 == 0)
        wide_cls = " photo-story__item--wide" if is_wide else ""
        src_rel = p["src"]
        lb_src = rel_url(page_path, src_rel)
        pic = render_picture(page_path, src_rel, ctx, alt=p["alt"], loading="lazy")
        photo_items.append(f"""
<figure class="photo-story__item{wide_cls}" data-reveal>
  <button type="button" class="photo-story__btn" data-lightbox-trigger data-lightbox-group="{esc(work_id)}" data-lightbox-src="{esc(lb_src)}" data-lightbox-caption="{esc(p['caption'])}" aria-label="写真を拡大表示：{esc(p['caption'])}">
    {pic}
  </button>
  <figcaption class="photo-story__caption"><span class="en-serif" style="color:var(--color-accent-ink);margin-right:8px">{p_idx + 1:02d}</span>{esc(p['caption'])}</figcaption>
</figure>
""".strip())

    # Linked Architect & Owner Voice cards
    related_cards = []
    if linked_arch:
        aid = esc(linked_arch.get("id") or "")
        related_cards.append(f"""
<article class="card" data-reveal>
  <p class="eyebrow">ARCHITECT</p>
  <h3 style="margin-top:10px;font-size:var(--text-lg)">{esc(linked_arch.get("name"))}</h3>
  <p style="font-size:var(--text-xs);color:var(--color-accent-ink);margin-top:4px">{esc(linked_arch.get("office") or "")}</p>
  <p style="margin-top:14px;font-size:var(--text-sm);color:var(--color-muted)">{esc(linked_arch.get("bio") or "")}</p>
  <div style="margin-top:18px">
    <a class="link-editorial" href="{esc(rel_url(page_path, f'concept/index.html#architect-{aid}'))}">建築家プロフィールを見る<span class="btn__arrow" aria-hidden="true">→</span></a>
  </div>
</article>
""".strip())
    else:
        related_cards.append(f"""
<article class="card" data-reveal>
  <p class="eyebrow">ARCHITECTURAL DIALOGUE</p>
  <h3 style="margin-top:10px;font-size:var(--text-lg)">10名の独立建築家と回数無制限の設計</h3>
  <p style="margin-top:14px;font-size:var(--text-sm);color:var(--color-muted)">{esc(arch_display)}。ジェネシスでは独立した10名のパートナー建築家から相性の合う一人を選定し、初回プラン・お見積りまで無料で理想の住まいを磨き上げます。</p>
  <div style="margin-top:18px">
    <a class="link-editorial" href="{esc(rel_url(page_path, 'concept/index.html#architects'))}">10名のパートナー建築家を見る<span class="btn__arrow" aria-hidden="true">→</span></a>
  </div>
</article>
""".strip())

    if linked_voice:
        v_head = str(linked_voice.get("headline") or "お施主様の声")
        v_body = str(linked_voice.get("quote_short") or "")
        v_client = str(linked_voice.get("client") or "")
        related_cards.append(f"""
<article class="card" data-reveal>
  <p class="eyebrow">OWNER VOICE — {esc(v_client)}</p>
  <h3 style="margin-top:10px;font-size:var(--text-lg)">「{esc(v_head)}」</h3>
  <p style="margin-top:14px;font-size:var(--text-sm);color:var(--color-muted)">{esc(v_body)}</p>
  <div style="margin-top:18px">
    <a class="link-editorial" href="{esc(rel_url(page_path, 'voices/index.html'))}">お施主様の声をもっと読む<span class="btn__arrow" aria-hidden="true">→</span></a>
  </div>
</article>
""".strip())
    else:
        related_cards.append(f"""
<article class="card" data-reveal>
  <p class="eyebrow">OWNER VOICES &amp; SITE REPORTS</p>
  <h3 style="margin-top:10px;font-size:var(--text-lg)">57組のお施主様の声と299棟の現場記録</h3>
  <p style="margin-top:14px;font-size:var(--text-sm);color:var(--color-muted)">設計プロセスや住み心地、土地探し・現場対応の率直な感想をご覧いただけます。OB様宅訪問会では、実際にお住まいのご自宅をご体感いただけます。</p>
  <div style="margin-top:18px">
    <a class="link-editorial" href="{esc(rel_url(page_path, 'voices/index.html'))}">お客様の声・現場記録を見る<span class="btn__arrow" aria-hidden="true">→</span></a>
  </div>
</article>
""".strip())

    prev_w = all_works[index - 1] if index > 0 else all_works[-1]
    next_w = all_works[index + 1] if index + 1 < len(all_works) else all_works[0]

    breadcrumbs = [
        ("ホーム", "index.html"),
        ("施工事例", "works/index.html"),
        (title, None),
    ]
    bc_html, _ = render_breadcrumb(page_path, breadcrumbs)

    tags_html = "".join(f'<span class="tag">{esc(t)}</span>' for t in lot_tags)
    if zero_emi:
        tags_html += '<span class="tag tag--brass">東京ゼロエミ住宅</span>'
    award_row = (
        f'<div class="dl-table__row"><dt>受賞・認定</dt><dd>{esc(award)}</dd></div>'
        if award
        else ""
    )

    body = f"""
<section class="case-hero" data-hero-sentinel>
  <div class="case-hero__media">
    {render_picture(page_path, cover_path, ctx, alt=f"{title}（{area}）", loading="eager", fetchpriority="high")}
  </div>
  <div class="case-hero__inner">
    <div class="container">
      <p class="case-hero__num">WORKS / CASE {esc(num)}</p>
      <h1 class="case-hero__title">{esc(title)}</h1>
      <div class="case-hero__meta">
        <span>{esc(client_label or area)}</span>
        <span class="tnum">{esc(floor_str)}</span>
        <span>{esc(method)}</span>
      </div>
    </div>
  </div>
</section>

<section class="section section--sm">
  <div class="container">
    {bc_html}

    <!-- Layer 2: Architectural Title Block & Honest Cost Breakdown -->
    <div class="title-block" data-reveal>
      <div>
        <p class="eyebrow" style="margin-bottom:14px">ARCHITECTURAL DATA</p>
        <dl class="dl-table">
          <div class="dl-table__row"><dt>所在地・邸名</dt><dd>{esc(area)}{f"（{esc(client_label)}）" if client_label else ""}</dd></div>
          <div class="dl-table__row"><dt>構造・工法</dt><dd>{esc(method_raw)}</dd></div>
          <div class="dl-table__row"><dt>延床面積</dt><dd class="tnum">{esc(floor_str)}</dd></div>
          <div class="dl-table__row"><dt>敷地・プラン特徴</dt><dd>{esc(site_note)}</dd></div>
          <div class="dl-table__row"><dt>設計・施工体制</dt><dd>{esc(arch_display)}</dd></div>
          {award_row}
        </dl>
        <div class="tag-list" style="margin-top:18px">{tags_html}</div>
      </div>
      <div>
        {cost_html}
      </div>
    </div>

    <!-- Architectural Narrative -->
    <div class="container--narrow" style="margin:clamp(44px,6vw,72px) auto 0" data-reveal>
      <p class="eyebrow">DESIGN STORY</p>
      <h2 style="margin-top:10px;font-size:var(--text-xl)">設計の意図と空間の仕立て</h2>
      <div style="margin-top:18px;color:var(--color-muted);line-height:var(--leading-loose)">
        {paragraphs(story_text)}
      </div>
      {highlights_html}
    </div>

    <!-- Curated Photo Story with Lightbox -->
    <div style="margin-top:clamp(48px,6vw,80px)">
      <div style="display:flex;align-items:baseline;justify-content:space-between;margin-bottom:20px;gap:12px;flex-wrap:wrap">
        <p class="eyebrow">PHOTO STORY</p>
        <span style="font-size:var(--text-xs);color:var(--color-muted)">写真をクリックすると高解像度で拡大表示します（←/→キー対応）</span>
      </div>
      <div class="photo-story">
        {"".join(photo_items)}
      </div>
    </div>

    <!-- Linked Architect & Owner Voice -->
    <div class="grid grid--2" style="margin-top:clamp(48px,6vw,80px)">
      {"".join(related_cards)}
    </div>

    <!-- Prev / Next Navigation -->
    <nav class="case-pager" style="margin-top:clamp(48px,6vw,72px)" aria-label="前後の施工事例">
      <a class="case-pager__link" href="{esc(rel_url(page_path, f'works/{prev_w["id"]}.html'))}">
        <span style="font-size:var(--text-xs);color:var(--color-muted)">← 前の事例</span>
        <span style="font-family:var(--font-mincho);font-size:var(--text-sm)">{esc(prev_w.get("title"))}</span>
      </a>
      <a class="case-pager__link case-pager__link--center" href="{esc(rel_url(page_path, 'works/index.html'))}">
        <span class="en-serif" style="letter-spacing:0.16em;font-size:var(--text-xs);color:var(--color-accent-ink)">ALL WORKS</span>
        <span style="font-size:var(--text-sm)">施工事例一覧へ戻る</span>
      </a>
      <a class="case-pager__link" href="{esc(rel_url(page_path, f'works/{next_w["id"]}.html'))}">
        <span style="font-size:var(--text-xs);color:var(--color-muted)">次の事例 →</span>
        <span style="font-family:var(--font-mincho);font-size:var(--text-sm)">{esc(next_w.get("title"))}</span>
      </a>
    </nav>
  </div>
</section>

{render_cta_band(
    page_path,
    eyebrow="CASE CONSULTATION",
    title="この事例に近いご予算・敷地条件で相談する。",
    lead=f"「{title}」と同等の規模・工法・ご予算帯で、お持ちの土地や検討中のエリアにどのようなプランが可能か、建築の専門家が無料でご提案します。",
    primary_label="この事例をもとに無料相談を予約",
    primary_href=f"events/index.html?case={work_id}#reserve",
    secondary_label="匿名化ゾーニング・総額ブックを見る",
    secondary_href="concept-book/index.html",
)}
""".strip()

    og_cand = cover_path[:-5] + ".jpg" if cover_path.endswith(".webp") and layout._asset_exists(ctx, cover_path[:-5] + ".jpg") else "assets/logo/ogp-default.jpg"

    html_doc = ctx["render_page"](
        page_path=page_path,
        title=f"{title}（{area}）｜施工事例",
        description=f"{area}の注文住宅実例「{title}」（{method}・{floor_str}）。本体・別途費用・設計料の正直な税込総額内訳と建築ストーリーを掲載。",
        body_html=body,
        active_nav="works",
        has_hero=True,
        og_image=og_cand,
        breadcrumbs=breadcrumbs,
        extra_js=["assets/js/lightbox.js"],
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 4. Digital Concept Book (concept-book/index.html)
# ---------------------------------------------------------------------------

def _zoning_diagram_svg(variant: str) -> str:
    """Render clean, privacy-safe architectural spatial zoning diagrams (SVG)."""
    if variant == "courtyard":
        return """
<svg class="zoning-svg" viewBox="0 0 520 260" role="img" aria-label="中庭型ゾーニング模式図（外周を閉じ中庭から光を取り込む配置）">
  <rect x="20" y="20" width="480" height="220" fill="#FFFFFF" stroke="#1E1D1B" stroke-width="1.5"/>
  <rect x="20" y="20" width="130" height="220" fill="#F7F5F0" stroke="#DDD7CC"/>
  <text x="85" y="122" text-anchor="middle" font-size="12" fill="#1E1D1B">玄関・モルタル土間</text>
  <text x="85" y="142" text-anchor="middle" font-size="10" fill="#6E6A63">視線が抜けるアプローチ</text>
  <rect x="150" y="20" width="190" height="125" fill="#EAE5DC" stroke="#9A7B4F" stroke-dasharray="4 3"/>
  <text x="245" y="78" text-anchor="middle" font-size="12" fill="#765B35">PRIVATE COURTYARD</text>
  <text x="245" y="98" text-anchor="middle" font-size="11" fill="#1E1D1B">中庭（シンボルツリー・採光）</text>
  <rect x="150" y="145" width="350" height="95" fill="#FFFFFF" stroke="#DDD7CC"/>
  <text x="325" y="190" text-anchor="middle" font-size="12" fill="#1E1D1B">ダイニング・リビング・キッチン（中庭へ全開口）</text>
  <text x="325" y="208" text-anchor="middle" font-size="10" fill="#6E6A63">道路からの視線を遮断し、カーテン不要の開放感を確保</text>
  <rect x="340" y="20" width="160" height="125" fill="#F7F5F0" stroke="#DDD7CC"/>
  <text x="420" y="82" text-anchor="middle" font-size="11" fill="#1E1D1B">水回り・造作洗面</text>
  <text x="420" y="100" text-anchor="middle" font-size="10" fill="#6E6A63">回遊家事動線</text>
  <line x1="20" y1="248" x2="500" y2="248" stroke="#6E6A63" stroke-width="1"/>
  <text x="260" y="257" text-anchor="middle" font-size="10" fill="#6E6A63">前面道路側（閉じたファサード × プライバシー配慮）</text>
</svg>
""".strip()
    return """
<svg class="zoning-svg" viewBox="0 0 520 260" role="img" aria-label="都市型狭小3階建て断面ゾーニング模式図（SE構法ビルトインガレージ＋2階LDK）">
  <rect x="80" y="24" width="360" height="212" fill="#FFFFFF" stroke="#1E1D1B" stroke-width="1.5"/>
  <line x1="80" y1="95" x2="440" y2="95" stroke="#1E1D1B" stroke-width="1"/>
  <line x1="80" y1="166" x2="440" y2="166" stroke="#1E1D1B" stroke-width="1"/>
  <rect x="80" y="166" width="210" height="70" fill="#EAE5DC" stroke="#DDD7CC"/>
  <text x="185" y="200" text-anchor="middle" font-size="12" fill="#1E1D1B">1F ビルトインガレージ</text>
  <text x="185" y="218" text-anchor="middle" font-size="10" fill="#6E6A63">SE構法ラーメン接合による大開口</text>
  <text x="365" y="205" text-anchor="middle" font-size="11" fill="#1E1D1B">玄関・個室</text>
  <rect x="80" y="95" width="360" height="71" fill="#F7F5F0" stroke="#9A7B4F"/>
  <text x="260" y="128" text-anchor="middle" font-size="12" fill="#1E1D1B">2F 採光LDK＋吹き抜け（最も明るい階を家族の中心に）</text>
  <text x="260" y="146" text-anchor="middle" font-size="10" fill="#765B35">隣家視線を外すハイサイドライト計画</text>
  <text x="260" y="62" text-anchor="middle" font-size="12" fill="#1E1D1B">3F 主寝室・子ども室・ルーフバルコニー連絡</text>
  <text x="260" y="80" text-anchor="middle" font-size="10" fill="#6E6A63">縦の抜け感で9〜18坪の狭小地でも伸びやかに暮らす</text>
  <text x="260" y="254" text-anchor="middle" font-size="10" fill="#6E6A63">※プライバシー保護のため匿名化模式図としています</text>
</svg>
""".strip()


def render_concept_book(ctx: dict[str, Any]) -> None:
    page_path = "concept-book/index.html"
    works: list[dict[str, Any]] = ctx.get("works") or []
    pc: dict[str, Any] = ctx.get("pages_content") or {}
    cfg: dict[str, Any] = ctx.get("config") or {}
    company = cfg.get("company") if isinstance(cfg.get("company"), dict) else cfg
    book_cfg = pc.get("concept_book") if isinstance(pc.get("concept_book"), dict) else {}
    chapters = book_cfg.get("chapters") if isinstance(book_cfg.get("chapters"), list) else []

    logo_stacked = rel_url(page_path, "assets/logo/logo-stacked-dark.svg")
    hero_slides = _get_hero_slides(ctx)
    cover_img = hero_slides[0]["pc"]

    # Pick 5 representative works with published cost breakdowns
    priced_works = [w for w in works if (w.get("cost_breakdown") or {}).get("total")]
    showcase_works = priced_works[:5] if priced_works else works[:4]

    case_rows_html = []
    for w in showcase_works:
        cb = w.get("cost_breakdown") or {}
        case_rows_html.append(f"""
<tr>
  <td><strong>{esc(w.get("title"))}</strong><br><span class="text-muted" style="font-size:var(--text-xs)">{esc(w.get("client_label") or w.get("area"))} / {esc(w.get("structure_method"))}</span></td>
  <td class="tnum">{esc(layout._extract_work_floor_label(w) or "—")}</td>
  <td class="tnum">{esc(format_budget(cb.get("body"))) if cb.get("body") else "—"}</td>
  <td class="tnum">{esc(format_budget(cb.get("extra"))) if cb.get("extra") else "—"}</td>
  <td class="tnum">{esc(format_budget(cb.get("design"))) if cb.get("design") else "—"}</td>
  <td class="tnum"><strong>{esc(format_budget(cb.get("total"))) if cb.get("total") else esc(layout._extract_work_budget_label(w))}</strong><br><span class="text-muted" style="font-size:0.68rem">{esc(cb.get("tax_note") or "")}</span></td>
</tr>
""".strip())

    # 4 methods table from pages_content.performance.methods_matrix
    methods_matrix = (pc.get("performance") or {}).get("methods_matrix") or []
    methods_rows = "".join(
        f'<tr><th>{esc(m.get("name"))}</th><td>{esc(m.get("best_for") or m.get("strengths"))}</td><td>{esc(m.get("thermal_profile") or m.get("summary"))}</td></tr>'
        for m in methods_matrix
    )

    # 7 steps from pages_content.concept.process_steps
    steps = (pc.get("concept") or {}).get("process_steps") or []
    steps_li = "".join(
        f'<li><strong>STEP {esc(s.get("step"))}｜{esc(s.get("title"))}</strong> '
        f'<span style="font-size:var(--text-xs);color:var(--color-accent-ink)">［{esc(_flatten_parens(str(s.get("duration") or "")))} ／ {esc(_flatten_parens(str(s.get("payment") or "")))}］</span>'
        f'<br><span class="text-muted" style="font-size:var(--text-xs)">{esc(s.get("body"))}</span></li>'
        for s in steps
    )

    branch_names = _fukuya_branch_list(ctx)
    ch01 = chapters[0] if len(chapters) > 0 else {}
    ch02 = chapters[1] if len(chapters) > 1 else {}
    ch03 = chapters[2] if len(chapters) > 2 else {}
    ch04 = chapters[3] if len(chapters) > 3 else {}
    ch05 = chapters[4] if len(chapters) > 4 else {}

    breadcrumbs = [("ホーム", "index.html"), ("デジタルコンセプトブック", None)]
    bc_html, _ = render_breadcrumb(page_path, breadcrumbs)

    postal = str(company.get("postal_code") or "180-0004")
    addr = str(company.get("address") or "東京都武蔵野市吉祥寺本町3-9-14")
    full_addr = addr if addr.startswith("〒") else f"〒{postal} {addr}"

    body = f"""
<div class="book-nav no-print" data-book-nav>
  <div class="container">
    <div class="book-nav__inner">
      <div class="book-nav__links">
        <a class="book-nav__link is-active" href="#ch-cover">表紙</a>
        <a class="book-nav__link" href="#ch-01">01 哲学</a>
        <a class="book-nav__link" href="#ch-02">02 実例・総額・ゾーニング</a>
        <a class="book-nav__link" href="#ch-03">03 4工法と性能</a>
        <a class="book-nav__link" href="#ch-04">04 福屋グループ土地探し</a>
        <a class="book-nav__link" href="#ch-05">05 工程と60年サポート</a>
      </div>
      <button type="button" class="btn btn--primary btn--sm" data-print-book>PDF保存 / 印刷</button>
    </div>
  </div>
</div>

<section class="section section--sm">
  <div class="container container--narrow">
    <div class="no-print">{bc_html}</div>

    <!-- Cover Spread -->
    <article id="ch-cover" class="book-spread book-cover">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:20px;border-bottom:var(--hairline);padding-bottom:24px">
        <img src="{esc(logo_stacked)}" alt="GENESIS" width="128" height="73">
        <div style="text-align:right;font-family:var(--font-en);font-size:0.8125rem;letter-spacing:0.18em;color:var(--color-muted)">
          <div>{esc(book_cfg.get("title") or "GENESIS CONCEPT BOOK")}</div>
          <div>{esc(book_cfg.get("edition") or "20th Anniversary Edition")}</div>
        </div>
      </div>

      <div style="margin-block:32px">
        <p class="eyebrow">DIGITAL EDITION — INSTANT READ &amp; PRINT READY</p>
        <h1 style="margin-top:14px;font-size:var(--text-2xl);line-height:1.45">{esc(book_cfg.get("subtitle") or "東京・吉祥寺で、建築家とつくる高性能な注文住宅")}</h1>
        <p class="lead" style="margin-top:16px">{esc(book_cfg.get("intro") or "")}</p>
      </div>

      <div style="aspect-ratio:16/10;overflow:hidden;background:var(--color-surface)">
        {render_picture(page_path, cover_img, ctx, alt="中庭を望むモルタル土間ダイニングのある建築実例", loading="eager")}
      </div>

      <div style="margin-top:24px;display:flex;justify-content:space-between;font-size:var(--text-xs);color:var(--color-muted)">
        <span>株式会社ジェネシス｜{esc(addr)}</span>
        <span>FUKUYA HOLDINGS GROUP</span>
      </div>
    </article>

    <!-- Chapter 01 -->
    <article id="ch-01" class="book-spread">
      <span class="book-spread__num">CHAPTER 01 — {esc(ch01.get("title_en") or "PHILOSOPHY")}</span>
      <h2 style="margin-top:10px;font-size:var(--text-xl)">{esc(ch01.get("title") or "吉祥寺発、建築家×工務店の誠実なハイブリッド")}</h2>
      <div class="grid grid--2" style="margin-top:24px">
        <div style="font-size:var(--text-sm);color:var(--color-muted);line-height:var(--leading-loose)">
          <p>{esc(ch01.get("summary") or "")}</p>
          <p>大手ハウスメーカーの規格サイズでは狭小地で制約が多くなりがちであり、設計事務所単体の分離発注では工事費や施工管理の分断が不安になります。ジェネシスは、独立した外部建築家10名の創造性と、地元・吉祥寺の工務店としての責任一本化を両立しています。</p>
        </div>
        <div class="card--surface">
          <h3 style="font-size:1rem;margin-bottom:12px">ジェネシスの3つの特徴</h3>
          <ul style="display:grid;gap:12px;font-size:var(--text-sm)">
            {"".join(f'<li><span style="color:var(--color-accent-ink);margin-right:8px">—</span>{esc(pt)}</li>' for pt in (ch01.get("points") or []))}
          </ul>
        </div>
      </div>
    </article>

    <!-- Chapter 02 -->
    <article id="ch-02" class="book-spread">
      <span class="book-spread__num">CHAPTER 02 — {esc(ch02.get("title_en") or "REAL COST & WORKS")}</span>
      <h2 style="margin-top:10px;font-size:var(--text-xl)">{esc(ch02.get("title") or "総額3,000万〜5,000万円台の正直なコスト構造")}</h2>
      <p style="margin-top:12px;font-size:var(--text-sm);color:var(--color-muted)">{esc(ch02.get("summary") or "")}</p>

      <div class="spec-table-wrap" style="margin-top:20px" tabindex="0" role="region" aria-label="代表実例の建築総額内訳表（横スクロール可）">
        <table class="spec-table">
          <thead>
            <tr>
              <th>実例・エリア・工法</th>
              <th>延床面積</th>
              <th>本体工事費</th>
              <th>別途工事費</th>
              <th>設計料</th>
              <th>税込総額合計</th>
            </tr>
          </thead>
          <tbody>
            {"".join(case_rows_html)}
          </tbody>
        </table>
      </div>
      <p style="margin-top:10px;font-size:var(--text-xs);color:var(--color-muted)">※金額は施工当時のお引き渡し実績であり、資材価格・敷地条件（地盤改良・解体・高低差等）・仕様により変動します。</p>

      <h3 style="margin-top:34px;font-size:var(--text-lg)">都内狭小・都市型敷地の代表ゾーニング模式図</h3>
      <div class="grid grid--2" style="margin-top:16px">
        <div>
          {_zoning_diagram_svg("courtyard")}
          <p style="margin-top:8px;font-size:var(--text-xs);color:var(--color-muted)"><strong>プランA｜中庭囲い込み型：</strong>道路面を静かに閉じ、中央の中庭へLDKとモルタル土間を開く構成。</p>
        </div>
        <div>
          {_zoning_diagram_svg("narrow")}
          <p style="margin-top:8px;font-size:var(--text-xs);color:var(--color-muted)"><strong>プランB｜狭小3階ビルトインガレージ型（SE/APS工法）：</strong>間口3m〜でも1階車庫＋2階採光LDKを両立。</p>
        </div>
      </div>
    </article>

    <!-- Chapter 03 -->
    <article id="ch-03" class="book-spread">
      <span class="book-spread__num">CHAPTER 03 — {esc(ch03.get("title_en") or "STRUCTURE & THERMAL")}</span>
      <h2 style="margin-top:10px;font-size:var(--text-xl)">{esc(ch03.get("title") or "敷地と暮らしに最適化する4つの工法と全棟数値検証")}</h2>
      <p style="margin-top:12px;font-size:var(--text-sm);color:var(--color-muted)">{esc(ch03.get("summary") or "")}</p>
      <div class="compare-table-wrap" style="margin-top:20px" tabindex="0" role="region" aria-label="4工法比較表（横スクロール可）">
        <table class="compare-table">
          <thead>
            <tr>
              <th>工法</th>
              <th>適した敷地・強み</th>
              <th>温熱・構造プロファイル</th>
            </tr>
          </thead>
          <tbody>
            {methods_rows}
          </tbody>
        </table>
      </div>
      <p style="margin-top:14px;font-size:var(--text-xs);color:var(--color-muted)">※全棟で許容応力度計算（耐震等級3基本）・気密測定（C値測定）・住宅性能評価機関による断熱検査を実施します。</p>
    </article>

    <!-- Chapter 04 -->
    <article id="ch-04" class="book-spread">
      <span class="book-spread__num">CHAPTER 04 — {esc(ch04.get("title_en") or "URBAN LAND & FUKUYA")}</span>
      <h2 style="margin-top:10px;font-size:var(--text-xl)">{esc(ch04.get("title") or "FUKUYAグループ都内10店舗と連携する建築起点の土地探し")}</h2>
      <p style="margin-top:14px;font-size:var(--text-sm);color:var(--color-muted);line-height:var(--leading-loose)">{esc(ch04.get("summary") or "")}</p>
      <ul style="margin-top:16px;display:grid;gap:8px;font-size:var(--text-sm)">
        {"".join(f'<li><span style="color:var(--color-accent-ink);margin-right:8px">—</span>{esc(pt)}</li>' for pt in (ch04.get("points") or []))}
      </ul>
      <div style="margin-top:18px;padding:16px 20px;background:var(--color-base);border:var(--hairline);font-size:var(--text-xs)">
        <div style="color:var(--color-accent-ink);letter-spacing:0.1em;margin-bottom:6px">福屋不動産販売 東京都内直営ネットワーク（10店舗）</div>
        <div>{esc(" ／ ".join(branch_names))}</div>
      </div>
    </article>

    <!-- Chapter 05 -->
    <article id="ch-05" class="book-spread">
      <span class="book-spread__num">CHAPTER 05 — {esc(ch05.get("title_en") or "PROCESS & PEACE OF MIND")}</span>
      <h2 style="margin-top:10px;font-size:var(--text-xl)">{esc(ch05.get("title") or "7ステップの透明な工程と最長60年の長期サポート")}</h2>
      <ol style="margin-top:18px;display:grid;gap:12px;font-size:var(--text-sm)">
        {steps_li}
      </ol>
      <div style="margin-top:28px;padding-top:20px;border-top:var(--hairline);display:flex;flex-wrap:wrap;justify-content:space-between;gap:16px;font-size:var(--text-xs);color:var(--color-muted)">
        <div>
          <strong style="color:var(--color-ink)">株式会社ジェネシス（吉祥寺スタジオ）</strong><br>
          {esc(full_addr)}<br>
          TEL: {esc(company.get("tel") or "0422-21-1835")} ／ 営業時間 {esc(company.get("hours") or "9:00〜18:00（定休日：火・水・祝日）")}
        </div>
        <div class="no-print" style="display:flex;gap:10px;align-items:center">
          <a class="btn btn--primary btn--sm" href="{esc(rel_url(page_path, 'events/index.html#reserve'))}">無料個別相談を予約する</a>
          <a class="btn btn--sm" href="{esc(rel_url(page_path, 'contact/index.html#catalog'))}">製本版を郵送請求</a>
        </div>
      </div>
    </article>
  </div>
</section>
""".strip()

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="デジタルコンセプトブック",
        description="東京・狭小地×建築家の注文住宅実例と、本体・別途・設計料を含めた正直な税込総額内訳、空間ゾーニング模式図をまとめた株式会社ジェネシスのデジタルコンセプトブック（PDF保存・印刷対応）。",
        body_html=body,
        active_nav="concept",
        breadcrumbs=breadcrumbs,
        extra_css=["assets/css/print-book.css"],
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 5. Brand & Photography Guidelines Kit (brand-kit/index.html)
# ---------------------------------------------------------------------------

def render_brand_kit(ctx: dict[str, Any]) -> None:
    page_path = "brand-kit/index.html"
    pc: dict[str, Any] = ctx.get("pages_content") or {}
    bk = pc.get("brand_kit") if isinstance(pc.get("brand_kit"), dict) else {}
    breadcrumbs = [("ホーム", "index.html"), ("ブランド・撮影ガイドライン", None)]

    logos = [
        ("Horizontal — Sumi Charcoal（標準）", "assets/logo/logo-horizontal-dark.svg", "logo-stage__canvas--base", "240"),
        ("Horizontal — Pure White（写真・暗背景）", "assets/logo/logo-horizontal-light.svg", "logo-stage__canvas--dark", "240"),
        ("Horizontal — Burnished Brass（20周年・印刷物）", "assets/logo/logo-horizontal-brass.svg", "logo-stage__canvas--card", "240"),
        ("Architectural Monogram 'G'（1:1 記号）", "assets/logo/logo-mark.svg", "logo-stage__canvas--surface", "80"),
        ("Stacked Lockup — Dark（表紙・看板・真鍮プレート）", "assets/logo/logo-stacked-dark.svg", "logo-stage__canvas--base", "176"),
        ("Stacked Lockup — Light（フッター・ダーク面）", "assets/logo/logo-stacked-light.svg", "logo-stage__canvas--dark", "176"),
    ]
    logo_cards = []
    for label, path, bg_cls, w in logos:
        href = rel_url(page_path, path)
        fname = Path(path).name
        logo_cards.append(f"""
<article class="logo-stage" data-reveal>
  <div class="logo-stage__canvas {bg_cls}">
    <img src="{esc(href)}" alt="{esc(label)}" style="width:{w}px;height:auto">
  </div>
  <div class="logo-stage__foot">
    <span>{esc(label)}</span>
    <a class="btn btn--sm" href="{esc(href)}" download="{esc(fname)}">SVG保存</a>
  </div>
</article>
""".strip())

    palette_data = bk.get("palette") or [
        {"name": "Warm Paper（ベース背景）", "hex": "#F7F5F0", "usage": "ページ背景・和紙や漆喰の柔らかな余白"},
        {"name": "Warm Charcoal（本文・見出し）", "hex": "#1E1D1B", "usage": "見出し・本文・ダークフッター・主ロゴ"},
        {"name": "Stone Muted（補助文字）", "hex": "#5B5751", "usage": "キャプション・建築データラベル・注記（WCAG AA準拠）"},
        {"name": "Sand Surface（面・罫線）", "hex": "#EAE5DC", "usage": "スペック表・セクション帯・カード区切り（枠線 #DDD7CC）"},
        {"name": "Burnished Brass（真鍮アクセント）", "hex": "#9A7B4F", "usage": "最小限の強調・ラベル・真鍮銘板・ホバー演出"},
    ]
    swatch_cards = []
    for sw in palette_data:
        hx = str(sw.get("hex") or "#F7F5F0")
        name = str(sw.get("name") or "")
        usage = str(sw.get("usage") or "")
        swatch_cards.append(f"""
<button type="button" class="swatch-card" data-copy-text="{esc(hx)}" aria-label="{esc(name)} {esc(hx)} をコピー">
  <span class="swatch-card__chip" style="background-color:{esc(hx)}"></span>
  <span class="swatch-card__meta">
    <strong class="swatch-card__hex">{esc(hx)}</strong>
    <span style="font-size:var(--text-xs);color:var(--color-ink)">{esc(name)}</span>
    <span style="font-size:0.72rem;color:var(--color-muted);margin-top:4px">{esc(usage)}</span>
  </span>
</button>
""".strip())

    checklist_items = bk.get("photo_checklist_15") or []
    checklist_rows = []
    for idx, text in enumerate(checklist_items, start=1):
        checklist_rows.append(f"""
<label class="checklist__item">
  <input type="checkbox">
  <span class="checklist__num tnum">{idx:02d}</span>
  <span class="checklist__text" style="font-size:var(--text-sm)">{esc(text)}</span>
</label>
""".strip())

    body = f"""
{render_page_header(
    str(bk.get("eyebrow") or "20TH ANNIVERSARY BRAND SYSTEM"),
    "ブランド・ロゴ・建築写真ガイドライン",
    str(bk.get("lead") or "2027年2月の創業20周年に向けたジェネシスの新ブランド・アイデンティティ体系、5色パレット、軽量書体設計、現場運用できる15項目建築写真チェックリストをまとめています。"),
    current_page=page_path,
    breadcrumbs=breadcrumbs,
    meta_note="SVG全バリエーション即時ダウンロード・HEXワンクリックコピー・対話式撮影チェックリスト収録",
)}

<!-- 01 Logo System -->
<section class="section section--sm">
  <div class="container">
    {render_section_head(
        "01 / LOGO SYSTEM",
        "中庭と光を描く建築的モノグラム「G」",
        "従来の3色分裂・赤い太陽マークを刷新し、外からプライバシーを囲い中庭から光を取り込む建築平面を1本の端正な線で表現。16pxのファビコンから現場養生シート・引き渡し真鍮プレートまで一貫して機能します。",
    )}
    <div class="logo-stage-grid">
      {"".join(logo_cards)}
    </div>

    <div class="grid grid--3" style="margin-top:28px" data-reveal>
      <div class="card">
        <p class="eyebrow">FAVICON &amp; ICON</p>
        <div style="display:flex;align-items:center;gap:18px;margin-top:14px">
          <img src="{esc(rel_url(page_path, 'assets/logo/favicon.svg'))}" alt="Favicon 16px" width="16" height="16">
          <img src="{esc(rel_url(page_path, 'assets/logo/favicon.svg'))}" alt="Favicon 32px" width="32" height="32">
          <img src="{esc(rel_url(page_path, 'assets/logo/apple-touch-icon.png'))}" alt="Apple Touch Icon" width="48" height="48" style="border:var(--hairline)">
        </div>
        <p style="margin-top:12px;font-size:var(--text-xs);color:var(--color-muted)">最小16pxでも潰れず「GENESIS」と識別できる単色ベクター構造。</p>
      </div>
      <div class="card">
        <p class="eyebrow">CLEARSPACE</p>
        <p style="margin-top:12px;font-size:var(--text-sm);color:var(--color-muted)">モノグラムの高さの50%以上をロゴ周囲の保護エリア（余白）として確保し、他要素や受賞バッジと重ねません。</p>
      </div>
      <div class="card">
        <p class="eyebrow">DON'TS</p>
        <p style="margin-top:12px;font-size:var(--text-sm);color:var(--color-muted)">白四角背景の貼り付け、縦横比の変形、原色グラデーションや影の付与、写真上への宣伝バナー重畳を禁止します。</p>
      </div>
    </div>
  </div>
</section>

<!-- 02 Color Palette -->
<section class="section section--sm section--surface">
  <div class="container">
    {render_section_head(
        "02 / COLOR SYSTEM",
        "吉祥寺アーキテクチュラル・パレット（5色厳守）",
        "各色カードをクリックするとHEXカラーコードをコピーできます。原色の赤・青・オレンジ・蛍光色を排し、建築写真そのものが主役となる静かな色面構成を厳守します。",
    )}
    <div class="swatch-grid">
      {"".join(swatch_cards)}
    </div>
  </div>
</section>

<!-- 03 Typography -->
<section class="section section--sm">
  <div class="container">
    {render_section_head(
        "03 / TYPOGRAPHY",
        "軽量ラテンセリフ × 0KB標準日本語書体",
        "英語セクション見出しのみ軽量な Cormorant Garamond（WOFF2）を読み込み、日本語はOS標準の明朝・ゴシック体を精密な字間設計で運用。表示速度と建築誌の品格を両立します。",
    )}
    <div class="grid grid--2" data-reveal>
      <div class="card">
        <p class="eyebrow">LATIN DISPLAY — CORMORANT GARAMOND</p>
        <div class="en-serif" style="font-size:clamp(2rem,4vw,3rem);line-height:1.15;margin-top:16px">Architecture &amp; Light</div>
        <div class="en-serif" style="font-size:1.25rem;font-style:italic;color:var(--color-muted);margin-top:6px">Kichijoji Custom Homes — Est. 2007</div>
        <p style="margin-top:16px;font-size:var(--text-xs);color:var(--color-muted)">用途：英語アイブロウ、事例番号（CASE 01）、メトリクス数値、表紙タイポグラフィ（Light 300 / Regular 400 / Italic）</p>
      </div>
      <div class="card">
        <p class="eyebrow">JAPANESE EDITORIAL — 0KB NATIVE SYSTEM</p>
        <div class="jp-mincho" style="font-size:1.5rem;letter-spacing:0.1em;margin-top:16px">東京の限られた敷地に、光と余白を。</div>
        <p style="margin-top:14px;font-size:var(--text-sm);color:var(--color-muted);line-height:1.9">見出しはOS標準明朝（Yu Mincho / Hiragino Mincho ProN）、本文はOS標準ゴシック（Hiragino Kaku Gothic ProN / Yu Gothic）。価格・坪数・実測値には等幅数字（tabular-nums）を適用します。</p>
      </div>
    </div>
  </div>
</section>

<!-- 04 Interactive 15-Point Pre-Shoot Photography Checklist -->
<section class="section section--sm section--surface">
  <div class="container">
    {render_section_head(
        "04 / PHOTOGRAPHY DIRECTION",
        "現場で使う撮影前NG排除 15項目チェックリスト",
        "撮影開始30分前に現場担当者が確認する実運用チェックリストです。1棟12〜15枚のストーリー構成と2名検品で、写真のばらつきと致命的な映り込みを根絶します。",
    )}
    <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px">
      <strong class="tnum" style="font-size:var(--text-sm);color:var(--color-accent-ink)" data-checklist-status>0 / {len(checklist_items)} 項目を確認済み</strong>
      <button type="button" class="btn btn--sm" data-checklist-reset>チェックをリセット</button>
    </div>
    <div class="checklist" data-checklist>
      {"".join(checklist_rows)}
    </div>
  </div>
</section>

{render_cta_band(page_path)}
""".strip()

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="ブランド・ロゴ・撮影ガイドライン",
        description="株式会社ジェネシスの新SVGロゴ体系、5色建築カラーパレット、軽量タイポグラフィ仕様、現場運用できる15項目建築写真チェックリスト。",
        body_html=body,
        active_nav="company",
        breadcrumbs=breadcrumbs,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# Entrypoint invoked by build.py
# ---------------------------------------------------------------------------

def render_core_pages(ctx: dict[str, Any]) -> None:
    """Render all core pages into dist/."""
    render_index(ctx)
    render_works_index(ctx)
    works: list[dict[str, Any]] = ctx.get("works") or []
    for idx, work in enumerate(works):
        render_work_detail(ctx, work, idx, works)
    render_concept_book(ctx)
    render_brand_kit(ctx)
