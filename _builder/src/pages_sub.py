"""Subpages & Interactive Conversion Builder for the redesigned Genesis website.

Renders the 7 subpages via render_subpages(ctx), called by build.py:
  1. concept/index.html      (家づくり・建築家・7ステップ工程)
  2. performance/index.html  (性能・4工法比較・品質管理フロー・60年保証)
  3. land/index.html         (土地探し・FUKUYA都内10店舗連携・狭小地事例)
  4. events/index.html       (OB様宅訪問会・個別相談会・booking.js予約フォーム)
  5. voices/index.html       (お客様の声フィルター・現場の記録299+52件)
  6. company/index.html      (会社概要・16名スタッフ・FAQアコーディオン+JSON-LD)
  7. contact/index.html      (3タブ変換ハブ: カタログ請求 / お問い合わせ / 公式LINE)
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import layout
from layout import (
    abs_url,
    esc,
    nl2br,
    rel_url,
    render_cta_band,
    render_page_header,
    render_picture,
    render_section_head,
    render_work_card,
)


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


def _section_media(ctx: dict[str, Any], key: str) -> str:
    """Resolve a section image key or path against media_manifest.json gracefully."""
    candidates = (
        f"sections.{key}",
        f"assets/images/sections/{key}.webp",
        key,
    )
    for cand in candidates:
        entry = layout.get_media_entry(ctx, cand)
        if entry:
            for field in ("webp", "path", "src", "jpg", "file"):
                val = entry.get(field)
                if isinstance(val, str) and val:
                    return val.lstrip("/")
    return f"assets/images/sections/{key}.webp"


def _works_by_id(ctx: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(w.get("id")): w for w in (ctx.get("works") or []) if w.get("id")}


def _company(ctx: dict[str, Any]) -> dict[str, Any]:
    cfg = ctx.get("config") or {}
    return cfg.get("company") if isinstance(cfg.get("company"), dict) else cfg


def _sns(ctx: dict[str, Any]) -> dict[str, Any]:
    cfg = ctx.get("config") or {}
    return cfg.get("sns") if isinstance(cfg.get("sns"), dict) else {}


def _architect_work_filter(arch: dict[str, Any]) -> tuple[str, str]:
    """Map an architect's specialty tags to an honest filtered works link."""
    tags = " ".join(arch.get("specialty_tags") or [])
    if "変形地" in tags or "旗竿" in tags or "狭小" in tags or "都市型" in tags:
        return (
            f"works/index.html?lot={quote('狭小・都市型')}",
            "都市型・狭小地の施工事例を見る",
        )
    if "中庭" in tags or "借景" in tags or "光" in tags or "広がり" in tags:
        return (
            f"works/index.html?lot={quote('中庭・吹き抜け')}",
            "中庭・吹き抜けの施工事例を見る",
        )
    if "構造" in tags:
        return (
            f"works/index.html?method={quote('SE構法')}",
            "高耐震・SE構法の施工事例を見る",
        )
    if "素材" in tags or "造作" in tags or "余白" in tags:
        return (
            f"works/index.html?lot={quote('自然素材')}",
            "自然素材・造作の施工事例を見る",
        )
    return ("works/index.html", "協働施工事例アーカイブを見る")


# ---------------------------------------------------------------------------
# 1. concept/index.html — 家づくり・建築家・7ステップ工程
# ---------------------------------------------------------------------------


def _render_concept(ctx: dict[str, Any]) -> None:
    page_path = "concept/index.html"
    pc = (ctx.get("pages_content") or {}).get("concept") or {}
    architects: list[dict[str, Any]] = ctx.get("architects") or []
    works: list[dict[str, Any]] = ctx.get("works") or []

    breadcrumbs = [("ホーム", "index.html"), ("家づくり・建築家", None)]

    header_html = render_page_header(
        pc.get("eyebrow") or "CONCEPT & ARCHITECTS",
        "家づくり・建築家",
        pc.get("lead") or "",
        current_page=page_path,
        breadcrumbs=breadcrumbs,
        meta_note="二級建築士事務所 × 外部独立建築家10名協働｜プラン・お見積り無料｜打合せ回数無制限",
    )

    concept_pic = render_picture(
        page_path,
        _section_media(ctx, "concept"),
        ctx,
        fallback_alt="光と陰影が調和するジェネシスの建築家注文住宅",
        loading="eager",
    )

    philosophy_html = f"""
<section class="section">
  <div class="container">
    <div class="split-feature" data-reveal>
      <div class="split-feature__media">{concept_pic}</div>
      <div>
        <p class="eyebrow">ARCHITECTURAL PHILOSOPHY</p>
        <h2 class="split-feature__title">{esc(pc.get("heading") or "「これでいい」ではなく、「これがいい」と思える家づくりを。")}</h2>
        <div class="split-feature__text">
          <p>大手ハウスメーカーの規格化された安心感でも、設計事務所との分離発注に伴う施工・コストの不透明さでもない。東京・城西の限られた敷地で暮らす方のための、第3の建築のかたちをジェネシスは選び続けています。</p>
          <p>社内設計の枠に当てはめるのではなく、10名の独立した外部建築家と協働しながら、工事請負・現場管理・お引渡し後の長期サポートまでは地元・吉祥寺のジェネシスが一貫窓口として責任を負います。</p>
        </div>
        <div class="tag-list" style="margin-top:22px">
          <a class="tag tag--brass" href="#promises" style="text-decoration:none">3つの約束</a>
          <a class="tag tag--brass" href="#architects" style="text-decoration:none">パートナー建築家10名</a>
          <a class="tag tag--brass" href="#process" style="text-decoration:none">家づくりの7ステップ</a>
        </div>
      </div>
    </div>
  </div>
</section>
"""

    promises = pc.get("promises") or []
    promise_cards = []
    for p in promises:
        promise_cards.append(
            f"""
<article class="card" data-reveal>
  <p class="en-serif" style="font-size:1.75rem;color:var(--color-accent-ink);line-height:1">{esc(p.get("num"))}</p>
  <p class="eyebrow" style="margin-top:10px">{esc(p.get("title_en"))}</p>
  <h3 style="margin-top:12px;font-size:1.125rem">{esc(p.get("title"))}</h3>
  <p class="text-muted" style="margin-top:14px;font-size:var(--text-sm);line-height:1.9">{nl2br(p.get("body"))}</p>
</article>
""".strip()
        )

    promises_html = f"""
<section id="promises" class="section section--surface section--border-top section--border-bottom">
  <div class="container">
    {render_section_head(
        "THREE PROMISES",
        "ジェネシスの家づくりを支える、3つの約束",
        "「建築家の発想力」「対話の自由度」「工務店の一貫責任」を兼ね備えたハイブリッド体制が、総額3,000万〜5,000万円台の本質的な注文住宅を可能にします。",
    )}
    <div class="grid grid--3 grid--hairline">
      {"".join(promise_cards)}
    </div>
  </div>
</section>
"""

    # All 10 Real Partner Architects Grid
    arch_cards = []
    for idx, arch in enumerate(architects, start=1):
        arch_id = str(arch.get("id") or f"arch-{idx:02d}")
        tags_html = "".join(
            f'<span class="tag">{esc(t)}</span>'
            for t in (arch.get("specialty_tags") or [])
        )

        # Link directly to attributed works if present; otherwise to specialty-matched works filter
        linked_works = [w for w in works if w.get("architect_id") == arch_id]
        work_links: list[str] = []
        if linked_works:
            for lw in linked_works[:3]:
                w_href = rel_url(page_path, f"works/{lw['id']}.html")
                work_links.append(
                    f'<a class="link-editorial" href="{esc(w_href)}">'
                    f'{esc(lw.get("title"))}<span class="btn__arrow" aria-hidden="true">→</span></a>'
                )
        else:
            filt_target, filt_label = _architect_work_filter(arch)
            work_links.append(
                f'<a class="link-editorial" href="{esc(rel_url(page_path, filt_target))}">'
                f'{esc(filt_label)}<span class="btn__arrow" aria-hidden="true">→</span></a>'
            )

        ext_links: list[str] = []
        if arch.get("website"):
            ext_links.append(
                f'<a class="tag" href="{esc(arch["website"])}" target="_blank" rel="noopener noreferrer" style="text-decoration:none">公式サイト ↗</a>'
            )
        if arch.get("instagram"):
            ext_links.append(
                f'<a class="tag" href="{esc(arch["instagram"])}" target="_blank" rel="noopener noreferrer" style="text-decoration:none">Instagram ↗</a>'
            )

        ext_html = f'<div class="tag-list">{"".join(ext_links)}</div>' if ext_links else ""

        arch_cards.append(
            f"""
<article class="architect-card" id="architect-{esc(arch_id)}" data-reveal>
  <div class="architect-card__head">
    <div>
      <span class="en-serif" style="font-size:0.78rem;color:var(--color-muted);letter-spacing:0.14em">{idx:02d} — {esc(arch.get("name_en"))}</span>
      <h3 class="architect-card__name" style="margin-top:4px">{esc(arch.get("name"))}</h3>
    </div>
    <span class="architect-card__office">{esc(arch.get("office"))}</span>
  </div>
  <div class="tag-list">{tags_html}</div>
  <p class="architect-card__bio">{nl2br(arch.get("bio"))}</p>
  <div style="margin-top:auto;padding-top:14px;border-top:var(--hairline);display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px">
    <div style="display:flex;flex-wrap:wrap;gap:12px">{"".join(work_links)}</div>
    {ext_html}
  </div>
</article>
""".strip()
        )

    architects_html = f"""
<section id="architects" class="section">
  <div class="container">
    {render_section_head(
        "PARTNER ARCHITECTS — 10",
        "協働する10名の独立建築家",
        "敷地の個性やご家族の美意識に合わせて、一級建築士事務所を中心とした10名の独立建築家から相性の合うパートナーをご提案します。初回ヒアリングから建築家が同席し、プラン・概算お見積りまで無料で承ります。",
        action_href="works/index.html",
        action_label="施工事例一覧を見る",
        current_page=page_path,
    )}
    <div class="architect-grid">
      {"".join(arch_cards)}
    </div>
  </div>
</section>
"""

    # 7-Step Transparent Process Timeline (Step 01 to Step 07 fixed!)
    steps = pc.get("process_steps") or []
    step_rows = []
    for st in steps:
        step_rows.append(
            f"""
<li class="timeline-step" data-reveal>
  <div class="timeline-step__num tnum">STEP {esc(st.get("step"))}</div>
  <div>
    <h3 class="timeline-step__title">{esc(st.get("title"))}</h3>
    <p class="text-muted" style="font-size:var(--text-sm);line-height:1.9">{nl2br(st.get("body"))}</p>
  </div>
  <div class="timeline-step__meta tnum">
    <div><span style="color:var(--color-accent-ink)">目安期間</span><br>{esc(st.get("duration"))}</div>
    <div style="margin-top:8px;padding-top:8px;border-top:var(--hairline)"><span style="color:var(--color-accent-ink)">費用・お支払い</span><br>{esc(st.get("payment"))}</div>
  </div>
</li>
""".strip()
        )

    process_html = f"""
<section id="process" class="section section--surface section--border-top">
  <div class="container">
    {render_section_head(
        "7-STEP PROCESS & MILESTONES",
        "ご相談からご入居・長期サポートまでの7ステップ",
        "初回のご相談から建築家同席ヒアリング・敷地調査・プランおよびお見積りのご提示までは無料です。全体の標準期間はご相談からご入居まで約10〜14ヶ月が目安となります。",
    )}
    <ol class="timeline">
      {"".join(step_rows)}
    </ol>

    <div style="margin-top:var(--space-7)" data-reveal>
      <p class="eyebrow" style="margin-bottom:16px">4-STAGE PAYMENT SCHEDULE</p>
      <div class="metric-grid" style="background:var(--color-card)">
        <div class="metric-card">
          <span class="metric-card__label">1回目｜ご契約時</span>
          <div class="metric-card__value tnum">10<span class="metric-card__unit">%</span></div>
          <p class="metric-card__note">工事請負契約締結時の手付金。プラン・お見積り確定前のお支払いは不要です。</p>
        </div>
        <div class="metric-card">
          <span class="metric-card__label">2回目｜上棟時</span>
          <div class="metric-card__value tnum">20<span class="metric-card__unit">%</span></div>
          <p class="metric-card__note">基礎工事・配筋検査を経て、建物の骨組みが立ち上がる上棟時の中間金。</p>
        </div>
        <div class="metric-card">
          <span class="metric-card__label">3回目｜上棟1ヶ月後</span>
          <div class="metric-card__value tnum">20<span class="metric-card__unit">%</span></div>
          <p class="metric-card__note">躯体検査・断熱検査・気密測定のフェーズに合わせた2回目の中間金。</p>
        </div>
        <div class="metric-card">
          <span class="metric-card__label">4回目｜お引渡し時</span>
          <div class="metric-card__value tnum">50<span class="metric-card__unit">%</span></div>
          <p class="metric-card__note">完了検査・施主立会い確認を経て、鍵と保証書一式をお渡しする際の残代金。</p>
        </div>
      </div>
      <div class="editorial-callout" style="margin-top:24px">
        <p class="editorial-callout__title">明朗な4回分割と住宅ローン・つなぎ融資の伴走</p>
        <p class="text-muted" style="font-size:var(--text-sm)">{nl2br(pc.get("payment_note") or "")}</p>
      </div>
    </div>
  </div>
</section>
"""

    cta_html = render_cta_band(
        page_path,
        eyebrow="START YOUR DIALOGUE",
        title="建築家との家づくりを、まずは吉祥寺で。",
        lead="「どの建築家が自分たちに合うか知りたい」「総額予算の中でどんな設計ができるか相談したい」など、初回のご相談・プラン作成まで無料で承ります。",
        primary_label="無料個別相談を予約する",
        primary_href="events/index.html#reserve",
        secondary_label="デジタルコンセプトブックを見る",
        secondary_href="concept-book/index.html",
    )

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="家づくり・建築家（10名のパートナー建築家と7ステップ工程）",
        description="東京・吉祥寺の注文住宅ジェネシスの家づくり。10名の独立した外部建築家との回数無制限の対話、請負・施工・アフター一貫窓口、初回プラン無料から4回分割払いの7ステップ工程をご案内します。",
        body_html=header_html + philosophy_html + promises_html + architects_html + process_html + cta_html,
        active_nav="concept",
        breadcrumbs=breadcrumbs,
        show_breadcrumb=False,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 2. performance/index.html — 性能・4工法・品質管理フロー・60年保証
# ---------------------------------------------------------------------------


def _render_performance(ctx: dict[str, Any]) -> None:
    page_path = "performance/index.html"
    perf = (ctx.get("pages_content") or {}).get("performance") or {}

    breadcrumbs = [("ホーム", "index.html"), ("性能・4工法・保証", None)]

    header_html = render_page_header(
        perf.get("eyebrow") or "PERFORMANCE, STRUCTURE & WARRANTY",
        "性能・4工法・保証",
        perf.get("lead") or "",
        current_page=page_path,
        breadcrumbs=breadcrumbs,
        meta_note="全棟 許容応力度計算（耐震等級3基本）｜全棟 気密測定実施｜4工法最適選択｜家価値60年サポート",
    )

    # Core Proof Metrics + Split Feature
    perf_pic = render_picture(
        page_path,
        _section_media(ctx, "performance"),
        ctx,
        fallback_alt="高い断熱性能と耐震構造を備えたジェネシスの注文住宅",
        loading="eager",
    )

    commitments = perf.get("core_commitments") or []
    commitment_cards = []
    for idx, c in enumerate(commitments, start=1):
        commitment_cards.append(
            f"""
<article class="card" data-reveal>
  <p class="eyebrow">PROOF {idx:02d} — {esc(c.get("label"))}</p>
  <h3 style="margin-top:12px;font-size:1.1875rem">{esc(c.get("value"))}</h3>
  <p class="text-muted" style="margin-top:12px;font-size:var(--text-sm);line-height:1.9">{nl2br(c.get("detail"))}</p>
</article>
""".strip()
        )

    proof_html = f"""
<section class="section">
  <div class="container">
    <div class="metric-grid" style="background:var(--color-card);margin-bottom:var(--space-8)" data-reveal>
      <div class="metric-card">
        <span class="metric-card__label">構造計算（全棟標準）</span>
        <div class="metric-card__value tnum">等級3<span class="metric-card__unit">基準</span></div>
        <p class="metric-card__note">簡易計算に頼らず、全棟で許容応力度計算を実施。</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">現場気密測定（C値）</span>
        <div class="metric-card__value tnum">100<span class="metric-card__unit">%</span></div>
        <p class="metric-card__note">工事途中に全棟実測し、測定結果を施主様へ開示。</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">温熱・省エネ基準</span>
        <div class="metric-card__value">G1 / G2</div>
        <p class="metric-card__note">HEAT20・東京ゼロエミ住宅・ZEH水準に柔軟対応。</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">選べる構造システム</span>
        <div class="metric-card__value tnum">4<span class="metric-card__unit">工法</span></div>
        <p class="metric-card__note">SE・SW・木造軸組・APSから敷地と予算に最適選択。</p>
      </div>
    </div>

    <div class="split-feature" data-reveal>
      <div class="split-feature__media">{perf_pic}</div>
      <div>
        <p class="eyebrow">THERMAL &amp; STRUCTURAL RIGOR</p>
        <h2 class="split-feature__title">{esc(perf.get("heading") or "デザインの美しさを、構造と温熱の確かな裏付けで支える。")}</h2>
        <div class="split-feature__text">
          <p>東京（省エネ地域区分6地域）における快適な温熱環境を叶えるため、ジェネシスでは全棟で外皮平均熱貫流率（UA値）の計算と住宅性能評価機関による断熱検査を実施。HEAT20 G1（UA値 0.56以下目安）・G2（UA値 0.46以下目安）や東京ゼロエミ住宅の水準を、ご予算と開口部計画に合わせて最適設計します。</p>
          <p>単一仕様を画一的に押し付けるのではなく、4つの工法それぞれの構造特性・温熱ポテンシャルを正直に比較した上で選定できることが、多様な敷地が混在する東京の注文住宅における私たちの強みです。</p>
        </div>
        <div class="tag-list" style="margin-top:20px">
          <a class="tag tag--brass" href="#methods" style="text-decoration:none">4工法比較マトリクス</a>
          <a class="tag tag--brass" href="#quality" style="text-decoration:none">品質管理フロー</a>
          <a class="tag tag--brass" href="#warranty" style="text-decoration:none">60年サポート・保証一覧</a>
        </div>
      </div>
    </div>

    <div class="grid grid--3" style="margin-top:var(--space-7)">
      {"".join(commitment_cards)}
    </div>
  </div>
</section>
"""

    # 4-Method Comparison Matrix
    methods = perf.get("methods_matrix") or []
    method_links_map = {
        "se": (f"works/index.html?method={quote('SE構法')}", "SE構法の施工事例を見る"),
        "sw": (f"events/index.html?event={quote('家づくり無料個別相談会')}#reserve", "SW工法の詳細を相談する"),
        "jiku": (f"works/index.html?method={quote('木造軸組工法')}", "木造軸組の施工事例を見る"),
        "aps": (f"works/index.html?method={quote('APS工法')}", "APS工法の施工事例を見る"),
    }

    thead_cols = "".join(
        f'<th><div style="font-size:0.72rem;color:var(--color-accent-ink);margin-bottom:4px">{esc(m.get("tag"))}</div>'
        f'<div>{esc(m.get("name"))}</div></th>'
        for m in methods
    )

    def _matrix_row(label: str, field: str) -> str:
        tds = "".join(f"<td>{nl2br(m.get(field) or '')}</td>" for m in methods)
        return f"<tr><th scope=\"row\">{esc(label)}</th>{tds}</tr>"

    link_tds = []
    for m in methods:
        m_id = str(m.get("id") or "")
        href, lbl = method_links_map.get(m_id, ("works/index.html", "関連事例を見る"))
        link_tds.append(
            f'<td><a class="link-editorial" href="{esc(rel_url(page_path, href))}" style="font-size:var(--text-xs)">'
            f'{esc(lbl)}<span class="btn__arrow" aria-hidden="true">→</span></a></td>'
        )

    methods_html = f"""
<section id="methods" class="section section--surface section--border-top section--border-bottom">
  <div class="container">
    {render_section_head(
        "FOUR CONSTRUCTION METHODS",
        "敷地と暮らしから選ぶ、4つの工法比較マトリクス",
        "狭小3階建てのビルトインガレージから、魔法瓶のような高気密・高断熱、無垢材と造作に予算を注ぐ自由設計まで。目的に合わせて4工法をフラットに比較・ご提案します。",
    )}
    <div class="compare-table-wrap" tabindex="0" role="region" aria-label="4工法比較表（横スクロール可）" data-reveal>
      <table class="compare-table">
        <thead>
          <tr>
            <th scope="col" style="width:16%">比較項目</th>
            {thead_cols}
          </tr>
        </thead>
        <tbody>
          {_matrix_row("構造の概要", "summary")}
          {_matrix_row("最大の強み", "strengths")}
          {_matrix_row("断熱・気密プロファイル", "thermal_profile")}
          {_matrix_row("向いている敷地・ご要望", "best_for")}
          {_matrix_row("価格帯の目安", "cost_tier")}
          <tr>
            <th scope="row">実例・ご相談</th>
            {"".join(link_tds)}
          </tr>
        </tbody>
      </table>
    </div>
    <p class="text-muted" style="margin-top:16px;font-size:var(--text-xs)">
      ※いずれの工法においても全棟で許容応力度計算および気密測定を実施しています。敷地条件・防火区分・ご予算のバランスを踏まえ、初回プラン提案時に最適な工法をご提案いたします。
    </p>
  </div>
</section>
"""

    # Quality Control Flow (neutralizing site-communication concerns)
    qa_flow = perf.get("quality_assurance_flow") or {}
    qa_steps = qa_flow.get("steps") or []
    qa_cards = []
    for st in qa_steps:
        qa_cards.append(
            f"""
<article class="qa-step" data-reveal>
  <span class="qa-step__num tnum">{esc(st.get("num"))}</span>
  <h3 class="qa-step__title">{esc(st.get("title"))}</h3>
  <p class="text-muted" style="font-size:var(--text-sm);line-height:1.85">{nl2br(st.get("body"))}</p>
</article>
""".strip()
        )

    quality_html = f"""
<section id="quality" class="section">
  <div class="container">
    {render_section_head(
        "QUALITY CONTROL FLOW",
        qa_flow.get("heading") or "「打合せと現場のズレ」を防ぐ、透明な施工管理体制",
        qa_flow.get("lead") or "",
        action_href="voices/index.html#site-reports",
        action_label="引渡済299棟・建築中52棟の現場記録を見る",
        current_page=page_path,
    )}
    <div class="qa-flow">
      {"".join(qa_cards)}
    </div>
    <div class="editorial-callout" style="margin-top:28px" data-reveal>
      <p class="editorial-callout__title">打ち合わせ記録 → 現場共有 → 第三者機関（JIO）検査の一貫運用</p>
      <p class="text-muted" style="font-size:var(--text-sm)">
        ジェネシスは吉祥寺スタジオにプロデューサー・施工管理部（一級・二級施工管理技士在籍）・アシスタントが同居する16名のチームです。営業と現場が別会社・別拠点になることによる伝達ロスを防ぎ、図面と仕様書に加えて現場立会い確認とJIO・住宅性能評価機関の客観的検査を重ねることで、打合せの意図を最後の一手まで現場へ届けます。
      </p>
    </div>
  </div>
</section>
"""

    # Transparent 60-Year Support & Warranty Table
    warranties = perf.get("warranty_matrix") or []
    warranty_rows = []
    for w in warranties:
        name = str(w.get("name") or "")
        terms = str(w.get("terms_note") or "")
        has_paid_ext = ("有償" in terms) or ("延長" in terms) or ("別途" in terms)
        badge_html = (
            '<span class="badge-standard">初期標準</span> '
            '<span class="badge-optional">延長・条件明記</span>'
            if has_paid_ext
            else '<span class="badge-standard">標準付帯</span>'
        )
        warranty_rows.append(
            f"""
<tr>
  <th scope="row" style="width:24%">
    <div style="font-family:var(--font-mincho);font-size:0.95rem">{esc(name)}</div>
    <div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:4px">{badge_html}</div>
  </th>
  <td class="tnum" style="width:16%;white-space:nowrap;font-weight:500">{esc(w.get("period"))}</td>
  <td>
    <div>{nl2br(w.get("coverage"))}</div>
    <p class="text-muted" style="margin-top:8px;font-size:var(--text-xs);line-height:1.75">{nl2br(terms)}</p>
  </td>
</tr>
""".strip()
        )

    warranty_html = f"""
<section id="warranty" class="section section--surface section--border-top">
  <div class="container">
    {render_section_head(
        "60-YEAR SUPPORT & WARRANTY",
        "標準範囲と延長条件を明記した、重層的な長期保証体制",
        "「最長60年」という言葉だけを掲げるのではなく、初期保証として標準付帯される範囲と、長期延長時に必要な定期点検・有償メンテナンスの条件を最初から誠実にお伝えします。",
    )}
    <div class="spec-table-wrap" tabindex="0" role="region" aria-label="基本仕様・保証一覧（横スクロール可）" data-reveal>
      <table class="spec-table">
        <thead>
          <tr>
            <th scope="col">保証・サポート制度</th>
            <th scope="col">保証期間</th>
            <th scope="col">保証内容・延長および有償条件の明記</th>
          </tr>
        </thead>
        <tbody>
          {"".join(warranty_rows)}
        </tbody>
      </table>
    </div>
    <div class="editorial-callout" style="margin-top:24px" data-reveal>
      <p class="editorial-callout__title">誠実な長期維持管理のお約束</p>
      <p class="text-muted" style="font-size:var(--text-sm)">
        長期保証の延長にあたって必要となる点検スケジュールや将来の外装・防水・防蟻メンテナンスの概算費用は、ご契約前に書面でご説明いたします。福屋ホールディングス100%グループの安定基盤に加え、万一の住宅会社倒産時にも第三者機関（JIO・家価値60年サポート）によるサポートが継続する二重の安心を備えています。
      </p>
    </div>
  </div>
</section>
"""

    cta_html = render_cta_band(
        page_path,
        eyebrow="PERFORMANCE CONSULTATION",
        title="構造計算・気密実測・4工法の違いを、実物資料で詳しく。",
        lead="吉祥寺スタジオでは実際の構造模型・断熱パネル・気密測定報告書をご覧いただけます。ご自宅からのオンライン相談も承っています。",
        primary_label="性能・工法の個別相談を予約する",
        primary_href=f"events/index.html?event={quote('家づくり無料個別相談会')}#reserve",
        secondary_label="SE構法・SW工法の資料を請求する",
        secondary_href="contact/index.html#catalog",
    )

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="性能・4工法・60年サポート保証（全棟許容応力度計算・気密測定）",
        description="ジェネシスの住宅性能・4工法比較（SE構法・SW工法・木造軸組・APS工法）・品質管理フロー・家価値60年サポート保証一覧。全棟許容応力度計算（耐震等級3基本）と全棟気密測定、標準範囲と有償延長条件を透明に公開します。",
        body_html=header_html + proof_html + methods_html + quality_html + warranty_html + cta_html,
        active_nav="performance",
        breadcrumbs=breadcrumbs,
        show_breadcrumb=False,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 3. land/index.html — 土地探し・FUKUYAグループ連携
# ---------------------------------------------------------------------------


def _render_land(ctx: dict[str, Any]) -> None:
    page_path = "land/index.html"
    land = (ctx.get("pages_content") or {}).get("land") or {}
    cfg = ctx.get("config") or {}
    fukuya = cfg.get("fukuya_branches") or {}
    works_map = _works_by_id(ctx)

    breadcrumbs = [("ホーム", "index.html"), ("土地探し（FUKUYAグループ連携）", None)]

    header_html = render_page_header(
        land.get("eyebrow") or "LAND SOURCING × FUKUYA GROUP",
        "土地探し・FUKUYAグループ連携",
        land.get("lead") or "",
        current_page=page_path,
        breadcrumbs=breadcrumbs,
        meta_note="福屋ホールディングス 100%グループ｜福屋不動産販売 都内10店舗直結｜仲介手数料優遇制度あり",
    )

    land_pic = render_picture(
        page_path,
        _section_media(ctx, "land"),
        ctx,
        fallback_alt="東京の都市型敷地を建築家の視点で活かした注文住宅",
        loading="eager",
    )

    benefit_items = "".join(
        f'<li style="padding:6px 0;border-bottom:var(--hairline);font-size:var(--text-xs);color:var(--color-muted)">・{esc(cond)}</li>'
        for cond in (fukuya.get("benefit_conditions") or [])
    )

    synergy_html = f"""
<section class="section">
  <div class="container">
    <div class="split-feature" data-reveal>
      <div class="split-feature__media">{land_pic}</div>
      <div>
        <p class="eyebrow">FUKUYA HOLDINGS SYNERGY</p>
        <h2 class="split-feature__title">{esc(land.get("fukuya_dignity_heading") or "福屋不動産販売（都内10店舗）との直結ネットワーク")}</h2>
        <div class="split-feature__text">
          <p>{nl2br(land.get("fukuya_dignity_body") or "")}</p>
        </div>
        <div class="editorial-callout" style="margin-top:24px">
          <p class="eyebrow" style="margin-bottom:8px">GROUP PRIVILEGE</p>
          <p class="editorial-callout__title">{esc(fukuya.get("benefit_title") or "FUKUYAグループ連携による仲介手数料優遇制度")}</p>
          <p class="text-muted" style="font-size:var(--text-sm)">
            土地購入時の諸費用をグループ連携により抑えることで、その分を建物の断熱・構造グレードや造作家具、外構の植栽計画へと無理なく充てていただけます。
          </p>
          <ul style="margin-top:14px">
            {benefit_items}
          </ul>
        </div>
      </div>
    </div>
  </div>
</section>
"""

    # Architectural-First Land Diagnosis Flow
    flow_steps = land.get("flow_steps") or []
    flow_cards = []
    for st in flow_steps:
        flow_cards.append(
            f"""
<article class="step-card" data-reveal>
  <span class="step-card__num tnum">{esc(st.get("num"))}</span>
  <h3 class="step-card__title">{esc(st.get("title"))}</h3>
  <p class="text-muted" style="font-size:var(--text-sm);line-height:1.85">{nl2br(st.get("body"))}</p>
</article>
""".strip()
        )

    flow_html = f"""
<section class="section section--surface section--border-top section--border-bottom">
  <div class="container">
    {render_section_head(
        "ARCHITECTURAL-FIRST DIAGNOSIS",
        "後悔を防ぐ、建築起点の土地診断フロー",
        "「良さそうな土地を先に買ってしまい、後から法規制や地盤・付帯工事で建物予算が足りなくなる」——東京の土地探しで最も多い失敗を、購入前の建築診断で未然に防ぎます。",
    )}
    <div class="step-grid">
      {"".join(flow_cards)}
    </div>
  </div>
</section>
"""

    # Accurate Tokyo 10-Branch Network (5 in 23-ku + 5 in Tama)
    tokyo_23 = fukuya.get("tokyo_23") or []
    tokyo_tama = fukuya.get("tokyo_tama") or []

    def _render_branch_items(items: list[dict[str, Any]]) -> str:
        return "".join(
            f"""
<div class="branch-item">
  <div class="branch-item__name">{esc(b.get("branch"))}</div>
  <div class="branch-item__area">{esc(b.get("area"))}</div>
</div>
""".strip()
            for b in items
        )

    branches_html = f"""
<section id="branches" class="section">
  <div class="container">
    {render_section_head(
        "TOKYO 10-BRANCH NETWORK",
        "福屋不動産販売 東京都内10店舗ネットワーク",
        f"{fukuya.get('nationwide_note') or '全国7都道府県に90店舗以上を展開するFUKUYAグループ'}。東京都内の直営10店舗（23区5店舗・多摩エリア5店舗）とジェネシス吉祥寺スタジオが緊密に連携し、城西・多摩エリアを中心とした鮮度の高い土地情報をお届けします。",
    )}
    <div class="grid" style="gap:28px" data-reveal>
      <div>
        <p class="eyebrow" style="margin-bottom:12px">TOKYO 23 WARDS — 5 BRANCHES（東京23区エリア・5店舗）</p>
        <div class="branch-grid">
          {_render_branch_items(tokyo_23)}
        </div>
      </div>
      <div>
        <p class="eyebrow" style="margin-bottom:12px">TOKYO TAMA — 5 BRANCHES（東京多摩エリア・5店舗）</p>
        <div class="branch-grid">
          {_render_branch_items(tokyo_tama)}
        </div>
      </div>
    </div>
  </div>
</section>
"""

    # Urban Narrow / Flagpole Lot Solutions + Linked Works
    strengths = land.get("urban_lot_strengths") or []
    strength_cards = []
    for idx, s in enumerate(strengths, start=1):
        strength_cards.append(
            f"""
<article class="card" data-reveal>
  <p class="eyebrow">SOLUTION {idx:02d}</p>
  <h3 style="margin-top:10px;font-size:1.125rem">{esc(s.get("title"))}</h3>
  <p class="text-muted" style="margin-top:12px;font-size:var(--text-sm);line-height:1.9">{nl2br(s.get("body"))}</p>
</article>
""".strip()
        )

    linked_ids = land.get("linked_case_ids") or ["case-01", "case-08", "case-10", "case-12"]
    linked_cards = [
        render_work_card(works_map[cid], page_path, ctx)
        for cid in linked_ids
        if cid in works_map
    ]

    urban_html = f"""
<section id="urban-lots" class="section section--surface section--border-top">
  <div class="container">
    {render_section_head(
        "URBAN LOT MASTERY",
        "狭小地・旗竿地・変形地を、設計力で価値に変える",
        "東京で理想の立地と予算を両立する鍵は、一見むずかしい敷地条件を読み解く設計力にあります。9坪の狭小3階建てや間口3mのビルトインガレージなど、ジェネシスの実例をご覧ください。",
        action_href=f"works/index.html?lot={quote('狭小・都市型')}",
        action_label="狭小・都市型の施工事例をもっと見る",
        current_page=page_path,
    )}
    <div class="grid grid--3" style="margin-bottom:var(--space-8)">
      {"".join(strength_cards)}
    </div>
    <div class="works-grid works-grid--2">
      {"".join(linked_cards)}
    </div>
  </div>
</section>
"""

    cta_html = render_cta_band(
        page_path,
        eyebrow="LAND CONSULTATION",
        title="候補地の無料ボリューム診断・土地探し相談を承ります。",
        lead="「気になっている土地があるが理想の間取りが入るか診てほしい」「吉祥寺・杉並・練馬・世田谷エリアで土地＋建物の総額を知りたい」など、まずはお気軽にご相談ください。",
        primary_label="土地探し個別相談会を予約する",
        primary_href=f"events/index.html?event={quote('土地探し個別相談会')}#reserve",
        secondary_label="公式LINEで候補地URLを送る",
        secondary_href="contact/index.html#line",
    )

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="土地探し・FUKUYAグループ連携（福屋不動産販売 都内10店舗）",
        description="福屋ホールディングス100%グループの強みを活かし、福屋不動産販売の東京都内10店舗と建築家・工務店の設計眼が連動する土地探し。購入前の無料ボリューム診断・仲介手数料優遇制度・狭小地・旗竿地の解決事例をご紹介します。",
        body_html=header_html + synergy_html + flow_html + branches_html + urban_html + cta_html,
        active_nav="land",
        breadcrumbs=breadcrumbs,
        show_breadcrumb=False,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 4. events/index.html — 見学会・相談会 + booking.js 予約フォーム
# ---------------------------------------------------------------------------


def _render_events(ctx: dict[str, Any]) -> None:
    page_path = "events/index.html"
    ev = (ctx.get("pages_content") or {}).get("events") or {}
    comp = _company(ctx)
    items: list[dict[str, Any]] = ev.get("items") or []
    booking_cfg = ev.get("booking_config") or {}
    formats = booking_cfg.get("formats") or ["吉祥寺スタジオへご来場", "オンライン（Zoom）"]

    breadcrumbs = [("ホーム", "index.html"), ("見学会・相談会", None)]

    header_html = render_page_header(
        ev.get("eyebrow") or "EVENTS & CONSULTATION",
        "見学会・個別相談会",
        ev.get("lead") or "",
        current_page=page_path,
        breadcrumbs=breadcrumbs,
        meta_note=f"完全予約制・参加無料｜営業時間 {comp.get('hours') or '9:00〜18:00（定休日：火・水・祝日）'}",
    )

    # Flyer-free architectural event cards + Event JSON-LD
    event_cards = []
    event_jsonld: list[dict[str, Any]] = []
    site_url = str((ctx.get("config") or {}).get("site_url") or layout.SITE_URL_DEFAULT).rstrip("/")

    for idx, item in enumerate(items):
        ev_id = str(item.get("id") or f"event-{idx+1}")
        is_featured = (ev_id == "event-ob") or (idx == 0)
        card_cls = "event-card event-card--featured" if is_featured else "event-card"
        tag_cls = "tag tag--brass" if is_featured else "tag"
        img_key = str(item.get("image_key") or "events-consult")
        ev_pic = render_picture(
            page_path,
            _section_media(ctx, img_key),
            ctx,
            fallback_alt=f"{item.get('title')}（株式会社ジェネシス）",
            loading="eager" if idx == 0 else "lazy",
        )
        rec_items = "".join(
            f'<li style="font-size:var(--text-xs);color:var(--color-muted)">・{esc(r)}</li>'
            for r in (item.get("recommended_for") or [])
        )
        ev_title = str(item.get("title") or "")
        reserve_href = f"?event={quote(ev_title)}#reserve"

        event_cards.append(
            f"""
<article class="{card_cls}" id="{esc(ev_id)}" data-reveal>
  <div class="event-card__media">{ev_pic}</div>
  <div class="event-card__body">
    <div class="tag-list">
      <span class="{tag_cls}">{esc(item.get("category"))}</span>
      {'<span class="tag tag--dark">FLAGSHIP EXPERIENCE</span>' if is_featured else ''}
    </div>
    <h2 class="event-card__title">{esc(ev_title)}</h2>
    <p style="font-size:var(--text-sm);color:var(--color-ink)">{esc(item.get("subtitle"))}</p>
    <p class="text-muted" style="font-size:var(--text-sm);line-height:1.9">{nl2br(item.get("description"))}</p>
    {f'<ul style="display:grid;gap:4px;margin-top:4px">{rec_items}</ul>' if rec_items else ''}
    <div class="event-card__meta">
      <span>所要時間：{esc(item.get("duration"))}</span>
      <span>会場：{esc(item.get("location"))}</span>
      <span>定休日：{esc(comp.get("holidays") or "火曜日・水曜日・祝日")}</span>
    </div>
    <div style="margin-top:8px">
      <a class="btn {'btn--primary' if is_featured else ''} btn--sm" href="{esc(reserve_href)}">
        このメニューで予約日時を選ぶ<span class="btn__arrow" aria-hidden="true">→</span>
      </a>
    </div>
  </div>
</article>
""".strip()
        )

        is_online = "オンライン" in ev_title or ev_id == "event-online"
        event_jsonld.append(
            {
                "@context": "https://schema.org",
                "@type": "Event",
                "name": ev_title,
                "description": str(item.get("description") or ""),
                "eventAttendanceMode": (
                    "https://schema.org/OnlineEventAttendanceMode"
                    if is_online
                    else "https://schema.org/MixedEventAttendanceMode"
                ),
                "eventStatus": "https://schema.org/EventScheduled",
                "isAccessibleForFree": True,
                "location": (
                    {
                        "@type": "VirtualLocation",
                        "url": abs_url(ctx, page_path),
                    }
                    if is_online
                    else {
                        "@type": "Place",
                        "name": "株式会社ジェネシス 吉祥寺スタジオ",
                        "address": {
                            "@type": "PostalAddress",
                            "postalCode": str(comp.get("postal_code") or "180-0004"),
                            "addressRegion": "東京都",
                            "addressLocality": "武蔵野市",
                            "streetAddress": str(comp.get("address") or "東京都武蔵野市吉祥寺本町3-9-14").replace("東京都武蔵野市", "").strip() or "吉祥寺本町3-9-14",
                            "addressCountry": "JP",
                        },
                    }
                ),
                "organizer": {
                    "@type": "Organization",
                    "name": str(comp.get("name") or layout.SITE_NAME),
                    "url": f"{site_url}/",
                },
            }
        )

    events_list_html = f"""
<section class="section">
  <div class="container">
    {render_section_head(
        "REAL-LIFE EXPERIENCES",
        "開催中の見学会・個別相談会",
        ev.get("schedule_note") or "",
    )}
    <div class="event-list">
      {"".join(event_cards)}
    </div>
  </div>
</section>
"""

    # Embedded Low-Friction Reservation Section (powered by booking.js)
    topic_options = "".join(
        f'<option value="{esc(item.get("title"))}" data-event-id="{esc(item.get("id") or "")}">{esc(item.get("title"))}</option>'
        for item in items
    )

    format_radios = []
    for idx, fmt in enumerate(formats):
        is_zoom = "オンライン" in fmt or "Zoom" in fmt
        desc = "ご自宅から45〜60分・ご住所入力不要" if is_zoom else "吉祥寺駅北口徒歩約10分・駐車場あり"
        checked = " checked" if idx == 0 else ""
        format_radios.append(
            f"""
<label class="radio-card">
  <input type="radio" name="style" value="{esc(fmt)}"{checked} required>
  <span>
    <span class="radio-card__title">{esc(fmt)}</span>
    <span class="radio-card__desc">{esc(desc)}</span>
  </span>
</label>
""".strip()
        )

    booking_html = f"""
<section id="reserve" class="section section--surface section--border-top">
  <div class="container">
    {render_section_head(
        "ONLINE RESERVATION",
        "見学・個別相談のご予約",
        "カレンダーからご希望の日時を選び、5つの必須項目をご入力いただくだけでご予約が完了します。オンライン相談を含め、郵便番号・ご住所の入力は一切不要です。",
    )}

    <div class="booking-shell" data-booking-app data-min-lead-days="{esc(booking_cfg.get('min_lead_days', 3))}" data-reveal>
      <div>
        <div class="form-label" style="margin-bottom:12px">
          <span>1. ご希望の日時を選択</span>
          <span class="form-req">必須</span>
        </div>
        <div class="booking-calendar" data-booking-calendar></div>

        <div style="margin-top:20px">
          <div class="form-label">
            <span>ご希望の時間帯を選択</span>
            <span class="form-opt">各枠 1組様限定</span>
          </div>
          <div class="slot-grid" data-booking-slots></div>
        </div>

        <div class="booking-summary" data-booking-summary aria-live="polite">
          <span>ご希望日時</span>
          <span>カレンダーから空き日程をお選びください</span>
        </div>
      </div>

      <div class="card">
        <form class="form-grid" data-booking-form>
          <input type="hidden" name="booking_date" required>
          <input type="hidden" name="booking_time" required>
          <p class="form-error" data-error-for="booking_date" aria-live="polite" style="margin:-10px 0 0"></p>
          <p class="form-error" data-error-for="booking_time" aria-live="polite" style="margin:-18px 0 0"></p>

          <div class="form-field">
            <label class="form-label" for="booking-topic">
              <span>ご希望のメニュー</span>
              <span class="form-opt">変更可能</span>
            </label>
            <select id="booking-topic" name="topic" class="form-select">
              {topic_options}
            </select>
          </div>

          <fieldset style="border:0;padding:0;margin:0" class="form-field">
            <legend class="form-label" style="margin-bottom:8px">
              <span>2. ご参加形式</span>
              <span class="form-req">必須</span>
            </legend>
            <div class="radio-cards">
              {"".join(format_radios)}
            </div>
          </fieldset>

          <div class="form-field">
            <label class="form-label" for="booking-name">
              <span>3. お名前</span>
              <span class="form-req">必須</span>
            </label>
            <input id="booking-name" name="name" type="text" class="form-input" autocomplete="name" placeholder="例：山田 太郎" required>
            <span class="form-error" aria-live="polite"></span>
          </div>

          <div class="form-field">
            <label class="form-label" for="booking-email">
              <span>4. メールアドレス</span>
              <span class="form-req">必須</span>
            </label>
            <input id="booking-email" name="email" type="email" class="form-input" autocomplete="email" inputmode="email" placeholder="例：taro@example.com" required>
            <span class="form-error" aria-live="polite"></span>
          </div>

          <div class="form-field">
            <label class="form-label" for="booking-tel">
              <span>5. 電話番号（当日のご連絡用）</span>
              <span class="form-req">必須</span>
            </label>
            <input id="booking-tel" name="tel" type="tel" class="form-input" autocomplete="tel" inputmode="tel" placeholder="例：090-1234-5678" required>
            <span class="form-help">※通常のご連絡はメールにて行います。営業目的のお電話はいたしません。</span>
            <span class="form-error" aria-live="polite"></span>
          </div>

          <div class="form-field">
            <label class="form-label" for="booking-land">
              <span>土地の状況</span>
              <span class="form-opt">任意</span>
            </label>
            <select id="booking-land" name="land_status" class="form-select">
              <option value="">選択してください（未定でも可）</option>
              <option value="これから土地探しを始める">これから土地探しを始める</option>
              <option value="検討中の候補地がある">検討中の候補地がある</option>
              <option value="土地所有・建て替え予定">土地所有・建て替え予定</option>
            </select>
          </div>

          <div class="form-field">
            <label class="form-label" for="booking-message">
              <span>ご相談内容・気になる施工事例など</span>
              <span class="form-opt">任意</span>
            </label>
            <textarea id="booking-message" name="message" class="form-textarea" placeholder="ご検討中のエリア、ご予算の目安、聞いてみたいことなどがあれば自由にご記入ください。"></textarea>
          </div>

          <div>
            <button type="submit" class="btn btn--primary btn--full">
              予約リクエストを送信する<span class="btn__arrow" aria-hidden="true">→</span>
            </button>
            <p class="form-help" style="margin-top:12px;text-align:center">
              送信後、1〜2営業日以内（火・水・祝日除く）に確定日時またはZoom URLをメールでご案内します。
            </p>
          </div>
        </form>
      </div>
    </div>
  </div>
</section>
"""

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="見学会・個別相談会・ご予約（OB様宅訪問会／吉祥寺／オンライン）",
        description="株式会社ジェネシスのOB様宅訪問会、家づくり無料個別相談会、土地探し相談会（FUKUYA連携）、オンラインZoom相談会のご予約。火・水・祝日を除く空き枠をカレンダーから選択でき、ご住所入力不要の5項目で簡単にご予約いただけます。",
        body_html=header_html + events_list_html + booking_html,
        active_nav="events",
        breadcrumbs=breadcrumbs,
        show_breadcrumb=False,
        extra_js=["assets/js/booking.js"],
        extra_jsonld=event_jsonld,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 5. voices/index.html — お客様の声・現場の記録
# ---------------------------------------------------------------------------


def _render_voices(ctx: dict[str, Any]) -> None:
    page_path = "voices/index.html"
    voices: list[dict[str, Any]] = ctx.get("voices") or []
    works_map = _works_by_id(ctx)
    comp = _company(ctx)
    stats = comp.get("stats") or {}

    breadcrumbs = [
        ("ホーム", "index.html"),
        ("会社案内・声", "company/index.html"),
        ("お客様の声・現場の記録", None),
    ]

    header_html = render_page_header(
        "OWNER VOICES & SITE LOGS",
        "お客様の声・現場の記録",
        "これまでに寄せられた57件のお施主様アンケートから厳選したリアルな声と、着工から完成までの施工工程を公開し続けている現場レポートの記録をご紹介します。",
        current_page=page_path,
        breadcrumbs=breadcrumbs,
        meta_note=f"お客様の声 累計{stats.get('owner_voices_count', 57)}件｜引渡済現場レポート {stats.get('handover_reports_count', 299)}件｜建築中 {stats.get('active_reports_count', 52)}件",
    )

    stats_html = f"""
<section class="section section--sm">
  <div class="container">
    <div class="metric-grid" style="background:var(--color-card)" data-reveal>
      <div class="metric-card">
        <span class="metric-card__label">お施主様アンケート</span>
        <div class="metric-card__value tnum">{esc(stats.get("owner_voices_count", 57))}<span class="metric-card__unit">件</span></div>
        <p class="metric-card__note">住み心地・設計対話・現場対応の本音を公開。</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">引渡済 現場レポート</span>
        <div class="metric-card__value tnum">{esc(stats.get("handover_reports_count", 299))}<span class="metric-card__unit">棟</span></div>
        <p class="metric-card__note">基礎から上棟・断熱・仕上げまでの施工過程を記録。</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">建築中 現場レポート</span>
        <div class="metric-card__value tnum">{esc(stats.get("active_reports_count", 52))}<span class="metric-card__unit">棟</span></div>
        <p class="metric-card__note">現在進行中の現場の様子も隠さず共有。</p>
      </div>
      <div class="metric-card">
        <span class="metric-card__label">公開施工事例アーカイブ</span>
        <div class="metric-card__value tnum">{esc(stats.get("works_count", "190+"))}<span class="metric-card__unit">邸</span></div>
        <p class="metric-card__note">東京・城西エリアを中心とした自由設計の蓄積。</p>
      </div>
    </div>
  </div>
</section>
"""

    # Curated Owner Voices with Theme Filter Tabs
    filter_themes = [
        ("all", "すべて"),
        ("設計・建築家", "設計・建築家"),
        ("土地探し", "土地探し"),
        ("性能・住み心地", "性能・住み心地"),
        ("現場対応", "現場対応"),
    ]
    filter_btns = "".join(
        f'<button type="button" class="tab-btn{" is-active" if val == "all" else ""}" '
        f'role="tab" data-filter-value="{esc(val)}" aria-selected="{"true" if val == "all" else "false"}">'
        f"{esc(lbl)}</button>"
        for val, lbl in filter_themes
    )

    voice_cards = []
    for v in voices:
        themes = v.get("themes") or []
        themes_attr = "|".join(str(t) for t in themes)
        tags_html = "".join(f'<span class="tag tag--brass">{esc(t)}</span>' for t in themes)

        qa_items = v.get("qa") or []
        qa_html = ""
        if qa_items:
            qa_rows = "".join(
                f"""
<div style="padding:10px 0;border-top:var(--hairline)">
  <div style="font-size:var(--text-xs);color:var(--color-accent-ink)">Q. {esc(row.get("q"))}</div>
  <div style="margin-top:4px;font-size:var(--text-xs);color:var(--color-muted);line-height:1.8">{nl2br(row.get("a"))}</div>
</div>
""".strip()
                for row in qa_items
            )
            qa_html = f"""
<details style="margin-top:4px">
  <summary style="cursor:pointer;font-size:var(--text-xs);color:var(--color-ink);letter-spacing:0.06em;padding:6px 0">アンケート詳細（Q&amp;A）を読む</summary>
  <div style="margin-top:6px">{qa_rows}</div>
</details>
""".strip()

        linked_id = v.get("linked_case_id")
        case_link_html = ""
        if linked_id and linked_id in works_map:
            cw = works_map[linked_id]
            case_link_html = (
                f'<a class="link-editorial" href="{esc(rel_url(page_path, f"works/{linked_id}.html"))}" style="font-size:var(--text-xs)">'
                f'この住まいの事例を見る（{esc(cw.get("structure_method"))}）<span class="btn__arrow" aria-hidden="true">→</span></a>'
            )

        voice_cards.append(
            f"""
<article class="voice-card" data-voice-card data-themes="{esc(themes_attr)}" data-reveal>
  <div class="tag-list">{tags_html}</div>
  <h3 class="voice-card__quote">「{esc(v.get("headline"))}」</h3>
  <p class="voice-card__body">{nl2br(v.get("quote_short"))}</p>
  {qa_html}
  <div class="voice-card__foot">
    <div>
      <strong style="color:var(--color-ink);font-weight:500">{esc(v.get("client"))}</strong>
      <span style="margin-left:10px">満足度：{esc(v.get("satisfaction") or "満足")}</span>
    </div>
    {case_link_html}
  </div>
</article>
""".strip()
        )

    voices_section_html = f"""
<section id="voices" class="section section--surface section--border-top section--border-bottom">
  <div class="container">
    {render_section_head(
        "CURATED OWNER VOICES",
        "テーマ別・お施主様の声（厳選12邸）",
        "累計57件のお施主様アンケートから、設計・建築家との対話、土地探し、温熱・構造性能、現場対応それぞれのリアルなご感想をテーマ別にご覧いただけます。",
    )}
    <div class="filter-tabs" role="tablist" aria-label="テーマで絞り込む" data-voice-filter>
      {filter_btns}
    </div>
    <p class="text-muted tnum" style="margin-bottom:24px;font-size:var(--text-xs)" data-voice-count>
      {len(voices)} / {len(voices)} 件を表示中
    </p>
    <div class="voice-grid">
      {"".join(voice_cards)}
    </div>
  </div>
</section>
"""

    # Transparent Showcase of 299 Completed & 52 Active Site Reports
    report_milestones = [
        ("01", "地盤調査・配筋検査", "着工前の地盤解析から基礎配筋・JIO第三者検査まで、隠れてしまう足元の精度を写真で記録。"),
        ("02", "上棟・構造金物・躯体検査", "全棟許容応力度計算に基づく柱・梁・耐力壁の納まりを上棟立会いとともに確認。"),
        ("03", "断熱検査・全棟気密測定", "断熱材の充填精度と気密テープ施工を住宅性能評価機関が検査し、専門機器でC値を実測。"),
        ("04", "造作・左官仕上げ・竣工確認", "現場で大工と納まりを調整しながら無垢材・造作家具を仕上げ、施主立会いのもと完成へ。"),
    ]
    milestone_cards = "".join(
        f"""
<article class="qa-step" data-reveal>
  <span class="qa-step__num tnum">{num}</span>
  <h3 class="qa-step__title">{esc(title)}</h3>
  <p class="text-muted" style="font-size:var(--text-sm);line-height:1.85">{esc(desc)}</p>
</article>
""".strip()
        for num, title, desc in report_milestones
    )

    sample_report_cases = [
        works_map[cid]
        for cid in ("case-01", "case-02", "case-07", "case-10")
        if cid in works_map
    ]
    report_case_cards = "".join(
        render_work_card(w, page_path, ctx) for w in sample_report_cases
    )

    site_reports_html = f"""
<section id="site-reports" class="section">
  <div class="container">
    {render_section_head(
        "TRANSPARENT SITE LOGS — 299 + 52",
        "完成後だけでは見えない品質を、351棟の現場記録で証明する。",
        "引渡済299棟・建築中52棟にのぼる現場レポートは、単なる工事日記ではありません。お施主様と建築家が描いた図面が、現場監督と職人の手によってどう形になっていくかを包み隠さず記録してきた透明性の証です。",
        action_href="performance/index.html#quality",
        action_label="品質管理・JIO検査フローを見る",
        current_page=page_path,
    )}
    <div class="qa-flow" style="margin-bottom:var(--space-8)">
      {milestone_cards}
    </div>
    <p class="eyebrow" style="margin-bottom:20px">FEATURED COMPLETED BUILDS WITH SITE LOGS</p>
    <div class="works-grid works-grid--2">
      {report_case_cards}
    </div>
  </div>
</section>
"""

    cta_html = render_cta_band(
        page_path,
        eyebrow="VISIT AN ACTUAL HOME",
        title="お施主様の生の声を、実際の住まいで聞く。",
        lead="完成から数年が経ったお施主様邸を訪ねる「OB様宅訪問会」では、夏冬のエアコン効率や光熱費、家づくりの本音を直接お尋ねいただけます。",
        primary_label="OB様宅訪問会を予約する",
        primary_href=f"events/index.html?event={quote('OB様宅訪問会')}#reserve",
        secondary_label="施工事例一覧を見る",
        secondary_href="works/index.html",
    )

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="お客様の声（57件）・現場の記録（引渡済299棟／建築中52棟）",
        description="株式会社ジェネシスで注文住宅を建てられたお施主様の声（テーマ別フィルター付き）と、引渡済299棟・建築中52棟の透明な現場レポート記録をご紹介。設計・土地探し・温熱性能・現場対応のリアルな評価をご覧いただけます。",
        body_html=header_html + stats_html + voices_section_html + site_reports_html + cta_html,
        active_nav="company",
        breadcrumbs=breadcrumbs,
        show_breadcrumb=False,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 6. company/index.html — 会社案内・スタッフ・FAQ (+ FAQPage JSON-LD)
# ---------------------------------------------------------------------------


def _render_company(ctx: dict[str, Any]) -> None:
    page_path = "company/index.html"
    comp = _company(ctx)
    pc = ctx.get("pages_content") or {}
    staff_data = pc.get("staff") or {}
    faq_data = pc.get("faq") or {}

    breadcrumbs = [("ホーム", "index.html"), ("会社案内・スタッフ・FAQ", None)]

    founded_str = str(comp.get("founded") or "2007年2月")
    anniv_str = str(comp.get("anniversary_note") or "2027年2月 創業20周年")

    header_html = render_page_header(
        "COMPANY, TEAM & FAQ",
        "会社案内・スタッフ・よくあるご質問",
        "2007年の設立以来、東京・吉祥寺を拠点に都市型注文住宅を手掛けてきた株式会社ジェネシス。福屋ホールディングス100%グループの安定した経営基盤と、16名の少数精鋭チームでお客様の住まいづくりを支えます。",
        current_page=page_path,
        breadcrumbs=breadcrumbs,
        meta_note=f"設立 {founded_str}｜{anniv_str}｜福屋ホールディングスグループ｜二級建築士事務所",
    )

    # Studio Access + Accurate Company Table
    studio_pic = render_picture(
        page_path,
        _section_media(ctx, "studio"),
        ctx,
        fallback_alt="株式会社ジェネシス 吉祥寺スタジオ",
        loading="eager",
    )

    postal = str(comp.get("postal_code") or "180-0004")
    address = str(comp.get("address") or "東京都武蔵野市吉祥寺本町3-9-14")
    map_url = f"https://www.google.com/maps/search/?api=1&query={quote(str(comp.get('map_query') or address))}"
    tel = str(comp.get("tel") or "0422-21-1835")
    fax = str(comp.get("fax") or "0422-21-1777")
    group = comp.get("group_parent") or {}

    def _bullets(items: list[str]) -> str:
        return "<br>".join(esc(x) for x in items)

    quals_str = " ／ ".join(
        f"{esc(q.get('label'))} {esc(q.get('count'))}"
        for q in (comp.get("qualifications") or [])
    )

    profile_rows = [
        ("会社名", f"{esc(comp.get('name') or '株式会社ジェネシス')}（{esc(comp.get('name_en') or 'Genesis Co., Ltd.')}）"),
        ("設立", f"{esc(founded_str)}｜{esc(anniv_str)}"),
        ("代表取締役", esc(comp.get("representative") or "平山 誠")),
        ("資本金", esc(comp.get("capital") or "2,000万円")),
        ("従業員数", f"{esc(comp.get('employees_count') or 16)}名（外部パートナー建築家 10名協働）"),
        (
            "グループ体制",
            f"<strong>{esc(group.get('name') or '株式会社福屋ホールディングス')}</strong><br>"
            f"<span class=\"text-muted\" style=\"font-size:var(--text-xs)\">{esc(group.get('note') or '')}</span>",
        ),
        (
            "所在地・アクセス",
            f"〒{esc(postal)} {esc(address)}<br>"
            f"<span class=\"text-muted\" style=\"font-size:var(--text-xs)\">{esc(comp.get('access') or '')}</span>",
        ),
        ("電話番号 / FAX", f'TEL: <a href="tel:{esc(tel.replace("-", ""))}">{esc(tel)}</a> ／ FAX: {esc(fax)}'),
        ("営業時間・定休日", esc(comp.get("hours") or "9:00〜18:00（定休日：火・水・祝日）")),
        ("許可・登録", _bullets(comp.get("licenses") or [])),
        ("加盟・登録団体", _bullets(comp.get("registrations") or [])),
        ("有資格者在籍状況", quals_str),
        ("主要取引銀行", _bullets(comp.get("banks") or [])),
        ("事業内容", _bullets(comp.get("business_lines") or [])),
        ("施工対応エリア", esc(comp.get("service_area_short") or "")),
    ]

    dl_rows_html = "".join(
        f'<div class="dl-table__row"><dt>{esc(k)}</dt><dd>{v}</dd></div>'
        for k, v in profile_rows
    )

    profile_html = f"""
<section id="profile" class="section">
  <div class="container">
    <div class="tag-list" style="margin-bottom:var(--space-7)">
      <a class="tag tag--brass" href="#profile" style="text-decoration:none">会社概要・アクセス</a>
      <a class="tag tag--brass" href="#staff" style="text-decoration:none">スタッフ紹介（16名）</a>
      <a class="tag tag--brass" href="#faq" style="text-decoration:none">よくあるご質問（FAQ）</a>
      <a class="tag" href="{esc(rel_url(page_path, 'voices/index.html'))}" style="text-decoration:none">お客様の声・現場の記録 →</a>
    </div>

    <div class="split-feature" style="margin-bottom:var(--space-8)" data-reveal>
      <div class="split-feature__media">{studio_pic}</div>
      <div>
        <p class="eyebrow">KICHIJOJI STUDIO</p>
        <h2 class="split-feature__title">吉祥寺スタジオのご案内</h2>
        <div class="split-feature__text">
          <p>〒{esc(postal)} {esc(address)}<br>{esc(comp.get("access") or "")}</p>
          <p>スタジオ内では、無垢フローリングや左官・タイル等の素材サンプル、SE構法・SW工法の構造模型、過去の実例図面集をご覧いただきながら、落ち着いた空間でお打ち合わせいただけます。お車でお越しの際は事前にご連絡ください。</p>
        </div>
        <div style="margin-top:20px;display:flex;flex-wrap:wrap;gap:12px">
          <a class="btn btn--primary btn--sm" href="{esc(rel_url(page_path, 'events/index.html#reserve'))}">スタジオ相談を予約する<span class="btn__arrow" aria-hidden="true">→</span></a>
          <a class="btn btn--sm" href="{esc(map_url)}" target="_blank" rel="noopener noreferrer">Googleマップを開く ↗</a>
        </div>
      </div>
    </div>

    {render_section_head("CORPORATE PROFILE", "会社概要")}
    <dl class="dl-table" data-reveal>
      {dl_rows_html}
    </dl>
  </div>
</section>
"""

    # Unified 16-Member Staff Grid (clean spacing & roles)
    members = staff_data.get("members") or []
    staff_cards = []
    for m in members:
        dept = str(m.get("dept") or "")
        role = str(m.get("role") or "")
        role_line = f"{dept}｜{role}" if dept and role and dept not in role else (role or dept)
        staff_cards.append(
            f"""
<article class="staff-card" data-reveal>
  <span class="staff-card__role">{esc(role_line)}</span>
  <h3 class="staff-card__name">{esc(m.get("name"))}</h3>
  <p class="staff-card__qual">{nl2br(m.get("message") or "")}</p>
</article>
""".strip()
        )

    staff_html = f"""
<section id="staff" class="section section--surface section--border-top section--border-bottom">
  <div class="container">
    {render_section_head(
        staff_data.get("eyebrow") or "TEAM — 16 MEMBERS",
        staff_data.get("heading") or "吉祥寺の16名が、設計から施工・アフターまで伴走します。",
        staff_data.get("lead") or "",
        action_href="voices/index.html",
        action_label="お施主様からの評価・声を見る",
        current_page=page_path,
    )}
    <div class="staff-grid">
      {"".join(staff_cards)}
    </div>
    <div class="editorial-callout" style="margin-top:28px" data-reveal>
      <p class="eyebrow" style="margin-bottom:8px">LICENSED SPECIALISTS IN-HOUSE</p>
      <p style="font-size:var(--text-sm);color:var(--color-ink)">{quals_str}</p>
      <p class="text-muted" style="margin-top:8px;font-size:var(--text-xs)">
        ※二級建築士事務所登録のもと、一級・二級施工管理技士、宅地建物取引士、FP有資格者が在籍し、外部の独立建築家10名と緊密に連携しています。
      </p>
    </div>
  </div>
</section>
"""

    # Accessible FAQ Accordion + FAQPage JSON-LD
    faq_items = faq_data.get("items") or []
    accordion_items = []
    faq_entities = []
    for idx, item in enumerate(faq_items, start=1):
        q = str(item.get("q") or "")
        a = str(item.get("a") or "")
        cat = str(item.get("category") or "")
        panel_id = f"faq-panel-{idx:02d}"

        accordion_items.append(
            f"""
<div class="accordion-item">
  <h3>
    <button
      type="button"
      class="accordion-trigger"
      aria-expanded="false"
      aria-controls="{panel_id}"
    >
      <span class="accordion-trigger__text">
        <span class="accordion-trigger__q">Q{idx:02d}</span>
        <span>
          {f'<span style="display:block;font-family:var(--font-gothic);font-size:0.7rem;color:var(--color-muted);margin-bottom:2px">{esc(cat)}</span>' if cat else ''}
          {esc(q)}
        </span>
      </span>
      <span class="accordion-trigger__icon" aria-hidden="true"></span>
    </button>
  </h3>
  <div class="accordion-panel" id="{panel_id}" hidden>
    <p>{nl2br(a)}</p>
  </div>
</div>
""".strip()
        )
        faq_entities.append(
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": a,
                },
            }
        )

    faq_jsonld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": faq_entities,
    }

    faq_html = f"""
<section id="faq" class="section">
  <div class="container container--narrow">
    {render_section_head(
        faq_data.get("eyebrow") or "FREQUENTLY ASKED QUESTIONS",
        faq_data.get("heading") or "よくあるご質問",
        "建築費用・お支払いスケジュール・10名の外部建築家との進め方・OB様宅訪問会・60年サポートの条件まで、検討中のお客様から多く寄せられる12のご質問にお答えします。",
    )}
    <div class="accordion" data-accordion data-reveal>
      {"".join(accordion_items)}
    </div>
  </div>
</section>
"""

    cta_html = render_cta_band(
        page_path,
        eyebrow="CONTACT GENESIS",
        title="解決しなかったご質問は、どうぞお気軽にお尋ねください。",
        lead="吉祥寺スタジオでの対面相談・オンライン相談・メール・公式LINEのいずれからでも、担当プロデューサーが丁寧にお答えいたします。",
        primary_label="無料個別相談を予約する",
        primary_href="events/index.html#reserve",
        secondary_label="お問い合わせ・LINE窓口へ",
        secondary_href="contact/index.html#inquiry",
    )

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="会社案内・スタッフ紹介（16名）・よくあるご質問（FAQ）",
        description="株式会社ジェネシス（東京都武蔵野市吉祥寺本町・福屋ホールディングス100%グループ・二級建築士事務所）の会社概要、吉祥寺スタジオアクセス、16名のスタッフ紹介、よくあるご質問12選をご案内します。",
        body_html=header_html + profile_html + staff_html + faq_html + cta_html,
        active_nav="company",
        breadcrumbs=breadcrumbs,
        show_breadcrumb=False,
        extra_jsonld=[faq_jsonld],
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# 7. contact/index.html — 3-Tab Conversion Hub (Catalog / Inquiry / LINE)
# ---------------------------------------------------------------------------


def _render_contact(ctx: dict[str, Any]) -> None:
    page_path = "contact/index.html"
    contact = (ctx.get("pages_content") or {}).get("contact") or {}
    comp = _company(ctx)
    sns = _sns(ctx)

    breadcrumbs = [("ホーム", "index.html"), ("資料請求・お問い合わせ", None)]

    header_html = render_page_header(
        contact.get("eyebrow") or "CONTACT & CATALOG",
        "資料請求・お問い合わせ・公式LINE",
        contact.get("lead") or "",
        current_page=page_path,
        breadcrumbs=breadcrumbs,
        meta_note=f"営業時間 {comp.get('hours') or '9:00〜18:00（定休日：火・水・祝日）'}｜TEL {comp.get('tel') or '0422-21-1835'}",
    )

    reassurance_tags = "".join(
        f'<span class="tag tag--brass">{esc(pt)}</span>'
        for pt in (contact.get("reassurance_points") or [])
    )

    # Explicit Service Area Grid (warmly stated, zero hostile warning)
    area_groups = comp.get("service_area_groups") or []
    area_boxes = "".join(
        f"""
<div>
  <div style="font-family:var(--font-mincho);color:var(--color-ink);margin-bottom:4px">{esc(g.get("region"))}</div>
  <div class="text-muted">{esc("・".join(g.get("areas") or []))}</div>
</div>
""".strip()
        for g in area_groups
    )

    # Catalog checkboxes (unique IDs, popular 3-booklet set checked by default)
    cat_opts = contact.get("catalog_options") or []
    cat_checks = []
    for opt in cat_opts:
        cid = str(opt.get("id") or "cat-opt")
        checked = " checked" if opt.get("default_checked") else ""
        cat_checks.append(
            f"""
<label class="radio-card" for="{esc(cid)}">
  <input id="{esc(cid)}" type="checkbox" name="catalog_items" value="{esc(opt.get('title'))}"{checked}>
  <span>
    <span class="radio-card__title">{esc(opt.get("title"))}</span>
    <span class="radio-card__desc">{esc(opt.get("desc"))}</span>
  </span>
</label>
""".strip()
        )

    book_href = rel_url(page_path, "concept-book/index.html")
    line_id = str(sns.get("line_id") or "@mkl7580q")
    line_url = str(sns.get("line") or "https://line.me/R/ti/p/%40mkl7580q")
    line_benefits = "".join(
        f'<li style="padding:10px 0;border-bottom:var(--hairline);font-size:var(--text-sm);color:var(--color-ink)">・{esc(b)}</li>'
        for b in (contact.get("line_benefits") or [])
    )

    hub_html = f"""
<section class="section">
  <div class="container container--narrow">
    <div class="tag-list" style="margin-bottom:var(--space-6)" data-reveal>
      {reassurance_tags}
    </div>

    <div data-tabs>
      <div class="tabs-nav" role="tablist" aria-label="お問い合わせ種別">
        <button
          type="button"
          class="tab-btn is-active"
          role="tab"
          id="tab-btn-catalog"
          data-tab="catalog"
          aria-controls="catalog"
          aria-selected="true"
        >無料カタログ請求</button>
        <button
          type="button"
          class="tab-btn"
          role="tab"
          id="tab-btn-inquiry"
          data-tab="inquiry"
          aria-controls="inquiry"
          aria-selected="false"
        >お問い合わせ</button>
        <button
          type="button"
          class="tab-btn"
          role="tab"
          id="tab-btn-line"
          data-tab="line"
          aria-controls="line"
          aria-selected="false"
        >公式LINE相談</button>
      </div>

      <!-- TAB 1: 無料カタログ請求 (Print Mail vs Instant Digital Concept Book, 5 required fields) -->
      <div class="tab-panel" id="catalog" role="tabpanel" aria-labelledby="tab-btn-catalog" data-tab-panel="catalog">
        <div class="editorial-callout" style="margin-bottom:24px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px">
          <div style="max-width:46ch">
            <p class="eyebrow" style="margin-bottom:6px">INSTANT DIGITAL EDITION</p>
            <p class="editorial-callout__title" style="margin-bottom:4px">郵送を待たずに、今すぐデジタル版をご覧いただけます</p>
            <p class="text-muted" style="font-size:var(--text-xs)">
              実際の建築費内訳・4工法比較・FUKUYA土地探しフローを収録した「デジタルコンセプトブック」は登録不要で今すぐブラウザ閲覧・PDF保存が可能です。
            </p>
          </div>
          <a class="btn btn--brass btn--sm" href="{esc(book_href)}">
            デジタルコンセプトブックを開く<span class="btn__arrow" aria-hidden="true">→</span>
          </a>
        </div>

        <div style="margin-bottom:28px">
          <p class="eyebrow" style="margin-bottom:10px">SERVICE AREA GUIDE（施工対応エリアのご案内）</p>
          <div class="area-grid">
            {area_boxes}
          </div>
          <p class="form-help" style="margin-top:8px">{esc(comp.get("service_area_detail") or "")}</p>
        </div>

        <div class="card">
          <form class="form-grid form-grid--2" data-demo-form="catalog" data-book-href="{esc(book_href)}">
            <fieldset class="form-field form-field--full" style="border:0;padding:0;margin:0">
              <legend class="form-label" style="margin-bottom:8px">
                <span>お受け取り方法を選択</span>
                <span class="form-opt">郵送 または 即時PDF閲覧</span>
              </legend>
              <div class="radio-cards">
                <label class="radio-card">
                  <input type="radio" name="delivery_method" value="mail" checked>
                  <span>
                    <span class="radio-card__title">冊子をご自宅へ郵送（無料）</span>
                    <span class="radio-card__desc">2〜3営業日以内に発送いたします</span>
                  </span>
                </label>
                <label class="radio-card">
                  <input type="radio" name="delivery_method" value="pdf">
                  <span>
                    <span class="radio-card__title">今すぐ閲覧できるPDF版</span>
                    <span class="radio-card__desc">ご住所入力不要・送信後すぐ閲覧可能</span>
                  </span>
                </label>
              </div>
            </fieldset>

            <fieldset class="form-field form-field--full" style="border:0;padding:0;margin:0">
              <legend class="form-label" style="margin-bottom:8px">
                <span>ご希望のカタログ</span>
                <span class="form-opt">複数選択可</span>
              </legend>
              <div class="form-grid" style="gap:10px">
                {"".join(cat_checks)}
              </div>
            </fieldset>

            <div class="form-field">
              <label class="form-label" for="cat-name">
                <span>1. お名前</span>
                <span class="form-req">必須</span>
              </label>
              <input id="cat-name" name="name" type="text" class="form-input" autocomplete="name" placeholder="例：山田 太郎" required>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field">
              <label class="form-label" for="cat-email">
                <span>2. メールアドレス</span>
                <span class="form-req">必須</span>
              </label>
              <input id="cat-email" name="email" type="email" class="form-input" autocomplete="email" inputmode="email" placeholder="例：taro@example.com" required>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field" data-mail-only>
              <label class="form-label" for="cat-zip">
                <span>3. 郵便番号</span>
                <span class="form-req">必須</span>
              </label>
              <input id="cat-zip" name="postal_code" type="text" class="form-input" autocomplete="postal-code" inputmode="numeric" placeholder="例：180-0004" data-mail-required required>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field" data-mail-only>
              <label class="form-label" for="cat-address">
                <span>4. お届け先ご住所</span>
                <span class="form-req">必須</span>
              </label>
              <input id="cat-address" name="address" type="text" class="form-input" autocomplete="street-address" placeholder="例：東京都武蔵野市吉祥寺本町..." data-mail-required required>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field">
              <label class="form-label" for="cat-area">
                <span>5. ご建築予定エリア</span>
                <span class="form-req">必須</span>
              </label>
              <select id="cat-area" name="build_area" class="form-select" required>
                <option value="">選択してください</option>
                <option value="武蔵野市・三鷹市・西東京市・小金井市">武蔵野市・三鷹市・西東京市・小金井市</option>
                <option value="杉並区・練馬区・中野区・世田谷区">杉並区・練馬区・中野区・世田谷区</option>
                <option value="その他 東京23区">その他 東京23区</option>
                <option value="その他 東京多摩エリア">その他 東京多摩エリア</option>
                <option value="埼玉県・神奈川県の隣接エリア">埼玉県・神奈川県の隣接エリア</option>
                <option value="エリア未定（これから検討）">エリア未定（これから検討）</option>
              </select>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field">
              <label class="form-label" for="cat-tel">
                <span>電話番号</span>
                <span class="form-opt">任意</span>
              </label>
              <input id="cat-tel" name="tel" type="tel" class="form-input" autocomplete="tel" inputmode="tel" placeholder="例：090-1234-5678">
            </div>

            <div class="form-field form-field--full">
              <label class="form-label" for="cat-note">
                <span>ご質問・ご要望（気になる工法や予算感など）</span>
                <span class="form-opt">任意</span>
              </label>
              <textarea id="cat-note" name="message" class="form-textarea" placeholder="狭小地での3階建てや土地探しからの進め方など、気になることがあればお気軽にご記入ください。"></textarea>
            </div>

            <div class="form-field--full">
              <button type="submit" class="btn btn--primary btn--full">
                無料カタログを請求する<span class="btn__arrow" aria-hidden="true">→</span>
              </button>
            </div>
          </form>
        </div>
      </div>

      <!-- TAB 2: お問い合わせ (3 required fields only + warm intro + subtle B2B note) -->
      <div class="tab-panel" id="inquiry" role="tabpanel" aria-labelledby="tab-btn-inquiry" data-tab-panel="inquiry" hidden>
        <div class="editorial-callout" style="margin-bottom:24px">
          <p class="editorial-callout__title">{esc(contact.get("heading") or "まずは、静かに話してみることから。")}</p>
          <p class="text-muted" style="font-size:var(--text-sm)">
            新築注文住宅のご相談はもちろん、資金計画や土地探しの進め方、リフォーム・リノベーション、賃貸併用住宅のご質問まで幅広く承っております。3つの必須項目だけでお気軽にお送りいただけます。
          </p>
        </div>

        <div class="card">
          <form class="form-grid form-grid--2" data-demo-form="inquiry">
            <div class="form-field">
              <label class="form-label" for="inq-name">
                <span>1. お名前</span>
                <span class="form-req">必須</span>
              </label>
              <input id="inq-name" name="name" type="text" class="form-input" autocomplete="name" placeholder="例：山田 太郎" required>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field">
              <label class="form-label" for="inq-email">
                <span>2. メールアドレス</span>
                <span class="form-req">必須</span>
              </label>
              <input id="inq-email" name="email" type="email" class="form-input" autocomplete="email" inputmode="email" placeholder="例：taro@example.com" required>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field">
              <label class="form-label" for="inq-category">
                <span>ご相談種別</span>
                <span class="form-opt">任意</span>
              </label>
              <select id="inq-category" name="category" class="form-select">
                <option value="新築注文住宅のご相談">新築注文住宅のご相談</option>
                <option value="土地探し・FUKUYAグループ連携について">土地探し・FUKUYAグループ連携について</option>
                <option value="性能・4工法・60年保証について">性能・4工法・60年保証について</option>
                <option value="リフォーム・リノベーション・賃貸併用住宅">リフォーム・リノベーション・賃貸併用住宅</option>
                <option value="法人・設計事務所様・その他のお問い合わせ">法人・設計事務所様・その他のお問い合わせ</option>
              </select>
            </div>

            <div class="form-field">
              <label class="form-label" for="inq-tel">
                <span>電話番号</span>
                <span class="form-opt">任意</span>
              </label>
              <input id="inq-tel" name="tel" type="tel" class="form-input" autocomplete="tel" inputmode="tel" placeholder="例：090-1234-5678">
            </div>

            <div class="form-field form-field--full">
              <label class="form-label" for="inq-message">
                <span>3. ご相談・お問い合わせ内容</span>
                <span class="form-req">必須</span>
              </label>
              <textarea id="inq-message" name="message" class="form-textarea" placeholder="ご検討中の内容やご質問をご自由にご記入ください。" required></textarea>
              <span class="form-error" aria-live="polite"></span>
            </div>

            <div class="form-field--full">
              <button type="submit" class="btn btn--primary btn--full">
                お問い合わせを送信する<span class="btn__arrow" aria-hidden="true">→</span>
              </button>
            </div>
          </form>

          <p class="text-muted" style="margin-top:24px;padding-top:16px;border-top:var(--hairline);font-size:var(--text-xs);line-height:1.8">
            {esc(contact.get("b2b_note") or "")}
          </p>
        </div>
      </div>

      <!-- TAB 3: 公式LINE相談 (@mkl7580q) -->
      <div class="tab-panel" id="line" role="tabpanel" aria-labelledby="tab-btn-line" data-tab-panel="line" hidden>
        <div class="line-card">
          <div>
            <p class="eyebrow">OFFICIAL LINE ACCOUNT</p>
            <h2 style="margin-top:10px;font-size:var(--text-xl)">公式LINEで、気軽にプロデューサーへ相談。</h2>
            <p class="text-muted" style="margin-top:14px;font-size:var(--text-sm);line-height:1.9">
              「まだ見学や相談会の予約は早いけれど、気になる土地の相談や概算の目安だけ聞いてみたい」という方は、ジェネシス公式LINEをご活用ください。一対一のチャット形式で担当者が丁寧にお答えします。
            </p>
            <ul style="margin-top:18px;border-top:var(--hairline)">
              {line_benefits}
            </ul>
          </div>

          <div class="card--surface" style="text-align:center">
            <p class="eyebrow" style="justify-content:center">LINE ID</p>
            <p class="en-serif" style="margin-top:10px;font-size:1.75rem;letter-spacing:0.06em;color:var(--color-ink)">{esc(line_id)}</p>
            <p class="text-muted" style="margin-top:6px;font-size:var(--text-xs)">株式会社ジェネシス 公式LINEアカウント</p>
            <div style="margin-top:22px;display:grid;gap:10px">
              <a class="btn btn--primary btn--full" href="{esc(line_url)}" target="_blank" rel="noopener noreferrer">
                LINEで友だち追加する<span class="btn__arrow" aria-hidden="true">↗</span>
              </a>
              <button type="button" class="btn btn--full" data-copy-text="{esc(line_id)}">
                LINE ID（{esc(line_id)}）をコピー
              </button>
              <a class="btn btn--brass btn--sm btn--full" href="{esc(book_href)}">
                デジタルコンセプトブックを今すぐ見る
              </a>
            </div>
            <p class="text-muted" style="margin-top:14px;font-size:0.72rem">
              ※ご返信は営業時間内（9:00〜18:00／火・水・祝日定休）に順次行います。
            </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>
"""

    html_doc = ctx["render_page"](
        page_path=page_path,
        title="資料請求・お問い合わせ・公式LINE相談（@mkl7580q）",
        description="株式会社ジェネシスの無料カタログ請求（郵送・即時閲覧PDF選択可）、3項目で完了するお問い合わせ、公式LINE（@mkl7580q）相談窓口。無理な営業は一切行わず、通常1〜2営業日以内に吉祥寺スタジオよりご返信します。",
        body_html=header_html + hub_html,
        active_nav="contact",
        breadcrumbs=breadcrumbs,
        show_breadcrumb=False,
        extra_js=["assets/js/booking.js"],
        show_sticky_bar=False,
    )
    ctx["write_page"](page_path, html_doc)


# ---------------------------------------------------------------------------
# Entrypoint called by build.py
# ---------------------------------------------------------------------------


def render_subpages(ctx: dict[str, Any]) -> None:
    """Render all 7 Genesis subpages into dist/ via ctx['write_page']."""
    _render_concept(ctx)
    _render_performance(ctx)
    _render_land(ctx)
    _render_events(ctx)
    _render_voices(ctx)
    _render_company(ctx)
    _render_contact(ctx)
