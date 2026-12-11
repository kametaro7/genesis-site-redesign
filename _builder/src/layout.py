"""Shared HTML layout, relative path resolution, SEO/JSON-LD, and UI helpers for Genesis."""

from __future__ import annotations

import html
import json
import posixpath
from pathlib import Path
from typing import Any, Iterable

SITE_URL_DEFAULT = "https://www.genesis-ltd.co.jp"
SITE_NAME = "株式会社ジェネシス"
SITE_TAGLINE = "東京・吉祥寺の建築家注文住宅"

NAV_ITEMS: list[tuple[str, str, str, str]] = [
    ("works", "施工事例", "WORKS", "works/index.html"),
    ("concept", "家づくり・建築家", "CONCEPT & ARCHITECTS", "concept/index.html"),
    ("performance", "性能・保証", "PERFORMANCE", "performance/index.html"),
    ("land", "土地探し", "LAND SOURCING", "land/index.html"),
    ("events", "見学会・相談会", "EVENTS", "events/index.html"),
    ("company", "会社案内・声", "COMPANY & VOICES", "company/index.html"),
]


def esc(value: Any) -> str:
    """HTML-escape any value safely."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def nl2br(value: Any) -> str:
    """Escape text and replace newlines with <br>."""
    return esc(value).replace("\n", "<br>")


def paragraphs(value: Any, cls: str = "") -> str:
    """Render double-newline separated text or list of strings as <p> elements."""
    if not value:
        return ""
    if isinstance(value, (list, tuple)):
        chunks = [str(x).strip() for x in value if str(x).strip()]
    else:
        chunks = [p.strip() for p in str(value).split("\n\n") if p.strip()]
    attr = f' class="{esc(cls)}"' if cls else ""
    return "\n".join(f"<p{attr}>{nl2br(chunk)}</p>" for chunk in chunks)


def rel_url(current_page: str, target: str) -> str:
    """Compute a clean relative URL from current_page (dist-relative) to target.

    Works identically from domain root (/), any subpath (/preview/), or file://.
    """
    if not target:
        return "#"
    if target.startswith(("http://", "https://", "mailto:", "tel:", "data:", "#")):
        return target

    # Split query/hash suffix
    suffix = ""
    base_target = target
    for sep in ("#", "?"):
        if sep in base_target:
            idx = base_target.index(sep)
            suffix = base_target[idx:] + suffix
            base_target = base_target[:idx]

    base_target = base_target.lstrip("/")
    if not base_target:
        base_target = "index.html"
    elif base_target.endswith("/"):
        base_target = base_target + "index.html"

    cur_dir = posixpath.dirname(current_page.lstrip("/")) or "."
    rel = posixpath.relpath(base_target, cur_dir)
    return rel + suffix


def abs_url(ctx: dict[str, Any], path: str) -> str:
    """Compute an absolute canonical/OGP URL."""
    cfg = ctx.get("config") or {}
    base = str(cfg.get("site_url") or cfg.get("url") or SITE_URL_DEFAULT).rstrip("/")
    clean = path.lstrip("/")
    if clean == "index.html":
        return f"{base}/"
    if clean.endswith("/index.html"):
        return f"{base}/{clean[:-10]}"
    return f"{base}/{clean}"


def _build_media_index(media_data: Any) -> dict[str, dict[str, Any]]:
    """Flatten arbitrary media_manifest.json structure into a path/key -> entry map."""
    index: dict[str, dict[str, Any]] = {}

    def walk(node: Any, prefix: str = "") -> None:
        if isinstance(node, dict):
            # If this dict itself looks like a media entry
            if any(k in node for k in ("path", "src", "webp", "jpg", "pc_webp", "file")):
                for field in ("path", "src", "webp", "jpg", "pc_webp", "file"):
                    val = node.get(field)
                    if isinstance(val, str) and val:
                        clean = val.lstrip("/")
                        index[clean] = node
                        index[Path(clean).name] = node
                if prefix:
                    index[prefix] = node
            for k, v in node.items():
                next_key = f"{prefix}.{k}" if prefix else str(k)
                if isinstance(v, (dict, list)):
                    walk(v, next_key)
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                walk(item, f"{prefix}[{idx}]")

    walk(media_data)
    return index


def get_media_entry(ctx: dict[str, Any], key_or_path: str) -> dict[str, Any]:
    """Look up media metadata (alt, width, height, jpg fallback) by key or path."""
    if "_media_index" not in ctx:
        ctx["_media_index"] = _build_media_index(ctx.get("media") or {})
    idx: dict[str, dict[str, Any]] = ctx["_media_index"]
    clean = key_or_path.lstrip("/")
    return idx.get(clean) or idx.get(key_or_path) or idx.get(Path(clean).name) or {}


def _asset_exists(ctx: dict[str, Any], rel_asset_path: str) -> bool:
    site_root: Path | None = ctx.get("site_root")
    if not site_root:
        return False
    clean = rel_asset_path.lstrip("/")
    return (site_root / clean).exists()


def resolve_asset_path(ctx: dict[str, Any], key_or_path: str, fallback: str = "") -> str:
    """Resolve a media manifest key or direct asset path to a dist-relative path."""
    entry = get_media_entry(ctx, key_or_path)
    for field in ("webp", "path", "src", "pc_webp", "jpg", "file"):
        val = entry.get(field)
        if isinstance(val, str) and val:
            return val.lstrip("/")
    if key_or_path and ("/" in key_or_path or "." in key_or_path):
        return key_or_path.lstrip("/")
    return fallback.lstrip("/")


def render_picture(
    current_page: str,
    src_or_key: str,
    ctx: dict[str, Any],
    *,
    alt: str = "",
    cls: str = "",
    loading: str = "lazy",
    fetchpriority: str = "",
    sizes: str = "",
    width: int | None = None,
    height: int | None = None,
    sp_src: str = "",
    fallback_alt: str = "株式会社ジェネシス 注文住宅の建築写真",
) -> str:
    """Render a responsive <picture> with WebP + JPG fallback and verified Japanese alt."""
    entry = get_media_entry(ctx, src_or_key)
    resolved = resolve_asset_path(ctx, src_or_key, src_or_key)
    final_alt = alt or str(entry.get("alt") or entry.get("caption") or fallback_alt)

    w = width or entry.get("width")
    h = height or entry.get("height")
    w_attr = f' width="{int(w)}"' if isinstance(w, (int, float)) and w else ""
    h_attr = f' height="{int(h)}"' if isinstance(h, (int, float)) and h else ""
    cls_attr = f' class="{esc(cls)}"' if cls else ""
    load_attr = f' loading="{esc(loading)}"' if loading else ""
    fp_attr = f' fetchpriority="{esc(fetchpriority)}"' if fetchpriority else ""
    sizes_attr = f' sizes="{esc(sizes)}"' if sizes else ""

    sources: list[str] = []

    # Optional dedicated mobile portrait art-direction source (e.g. Hero SP)
    if sp_src:
        sp_resolved = resolve_asset_path(ctx, sp_src, sp_src)
        if sp_resolved.endswith(".webp"):
            sources.append(
                f'<source media="(max-width: 767px)" srcset="{esc(rel_url(current_page, sp_resolved))}" type="image/webp">'
            )
            sp_jpg = sp_resolved[:-5] + ".jpg"
            if _asset_exists(ctx, sp_jpg):
                sources.append(
                    f'<source media="(max-width: 767px)" srcset="{esc(rel_url(current_page, sp_jpg))}" type="image/jpeg">'
                )
        else:
            sources.append(
                f'<source media="(max-width: 767px)" srcset="{esc(rel_url(current_page, sp_resolved))}">'
            )

    img_src = resolved
    if resolved.endswith(".webp"):
        sources.append(
            f'<source srcset="{esc(rel_url(current_page, resolved))}" type="image/webp">'
        )
        jpg_candidate = str(entry.get("jpg") or (resolved[:-5] + ".jpg")).lstrip("/")
        if _asset_exists(ctx, jpg_candidate):
            img_src = jpg_candidate

    img_tag = (
        f'<img src="{esc(rel_url(current_page, img_src))}" alt="{esc(final_alt)}"'
        f"{cls_attr}{w_attr}{h_attr}{load_attr}{fp_attr}{sizes_attr} decoding=\"async\">"
    )
    if sources:
        return f"<picture>{''.join(sources)}{img_tag}</picture>"
    return img_tag


def format_budget(value: Any) -> str:
    """Format a numeric man-yen value or string cleanly (e.g. 3400 -> 3,400万円)."""
    if value is None or value == "":
        return "ご相談ください"
    if isinstance(value, (int, float)):
        return f"{int(round(value)):,}万円"
    text = str(value).strip()
    if text.isdigit():
        return f"{int(text):,}万円"
    return text


def render_breadcrumb(
    current_page: str,
    items: list[tuple[str, str | None]],
    ctx: dict[str, Any] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Render single-line architectural breadcrumbs + BreadcrumbList JSON-LD."""
    parts: list[str] = []
    ld_items: list[dict[str, Any]] = []
    for idx, (label, target) in enumerate(items, start=1):
        if target and idx < len(items):
            href = rel_url(current_page, target)
            parts.append(f'<a href="{esc(href)}">{esc(label)}</a>')
        else:
            parts.append(f'<span aria-current="page">{esc(label)}</span>')
        if idx < len(items):
            parts.append('<span class="breadcrumb__sep" aria-hidden="true">/</span>')

        ld_entry: dict[str, Any] = {
            "@type": "ListItem",
            "position": idx,
            "name": label,
        }
        if target and ctx is not None:
            ld_entry["item"] = abs_url(ctx, target)
        elif idx == len(items) and ctx is not None:
            ld_entry["item"] = abs_url(ctx, current_page)
        ld_items.append(ld_entry)

    html_out = f'<nav class="breadcrumb" aria-label="パンくずリスト">{"".join(parts)}</nav>'
    jsonld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": ld_items,
    }
    return html_out, jsonld


def render_page_header(
    eyebrow_en: str,
    title_jp: str,
    lead: str = "",
    *,
    current_page: str = "",
    breadcrumbs: list[tuple[str, str | None]] | None = None,
    meta_note: str = "",
) -> str:
    """Render standard quiet architectural subpage header."""
    bc_html = ""
    if breadcrumbs and current_page:
        bc_html, _ = render_breadcrumb(current_page, breadcrumbs)
    lead_html = f'<p class="page-header__lead">{nl2br(lead)}</p>' if lead else ""
    meta_html = f'<p class="page-header__meta">{esc(meta_note)}</p>' if meta_note else ""
    return f"""
<header class="page-header">
  <div class="container">
    {bc_html}
    <p class="eyebrow">{esc(eyebrow_en)}</p>
    <h1 class="page-header__title">{esc(title_jp)}</h1>
    {lead_html}
    {meta_html}
  </div>
</header>
""".strip()


def render_section_head(
    eyebrow_en: str,
    title_jp: str,
    lead: str = "",
    *,
    align: str = "left",
    action_href: str = "",
    action_label: str = "",
    current_page: str = "",
) -> str:
    """Render architectural section heading with optional right-aligned link."""
    center_cls = " section-head--center" if align == "center" else ""
    lead_html = f'<p class="section-head__lead">{nl2br(lead)}</p>' if lead else ""
    action_html = ""
    if action_href and action_label:
        href = rel_url(current_page, action_href) if current_page else action_href
        action_html = (
            f'<a class="link-editorial" href="{esc(href)}">'
            f'{esc(action_label)}<span class="btn__arrow" aria-hidden="true">→</span></a>'
        )
    return f"""
<div class="section-head{center_cls}" data-reveal>
  <div>
    <p class="eyebrow">{esc(eyebrow_en)}</p>
    <h2 class="section-head__title">{esc(title_jp)}</h2>
    {lead_html}
  </div>
  {action_html}
</div>
""".strip()


def _extract_work_cover(work: dict[str, Any], ctx: dict[str, Any]) -> tuple[str, str]:
    """Return (cover_path, alt_text) for a work dict across possible schema fields."""
    work_id = str(work.get("id") or "case-01")
    title = str(work.get("title") or "施工事例")
    cover = (
        work.get("cover_image")
        or work.get("cover")
        or work.get("hero_image")
        or f"assets/images/works/{work_id}/cover.webp"
    )
    entry = get_media_entry(ctx, str(cover))
    alt = str(work.get("cover_alt") or entry.get("alt") or f"{title}（株式会社ジェネシス施工事例）")
    return str(cover), alt


def _extract_work_budget_label(work: dict[str, Any]) -> str:
    if work.get("budget_display"):
        return str(work["budget_display"])
    cb = work.get("cost_breakdown") or {}
    if cb.get("total"):
        return f"総額 {format_budget(cb['total'])}"
    if work.get("total_cost"):
        return f"総額 {format_budget(work['total_cost'])}"
    band = str(work.get("budget_band") or "")
    band_labels = {
        "-3000": "〜3,000万円台",
        "under-3000": "〜3,000万円",
        "3000-4000": "3,000万〜4,000万円台",
        "4000-5000": "4,000万〜5,000万円台",
        "5000+": "5,000万円〜",
        "5000-": "5,000万円〜",
    }
    return band_labels.get(band, band or "価格応相談")


def _extract_work_floor_label(work: dict[str, Any]) -> str:
    if work.get("floor_area_display"):
        return str(work["floor_area_display"])
    sqm = work.get("floor_area_sqm")
    tsubo = work.get("floor_area_tsubo")
    if sqm and tsubo:
        return f"延床 {sqm}㎡（{tsubo}坪）"
    if sqm:
        return f"延床 {sqm}㎡"
    if tsubo:
        return f"延床 {tsubo}坪"
    return ""


def render_work_card(
    work: dict[str, Any],
    current_page: str,
    ctx: dict[str, Any],
    *,
    show_filters_data: bool = False,
    extra_cls: str = "",
) -> str:
    """Render a consistent 3:2 editorial work card (shared across Top, Works, Land, Concept)."""
    work_id = str(work.get("id") or "case-01")
    num = work_id.replace("case-", "").upper()
    title = str(work.get("title") or "建築実例")
    area = str(work.get("area") or work.get("location") or "東京都")
    method = str(work.get("structure_method") or work.get("method") or "木造注文住宅")
    budget_label = _extract_work_budget_label(work)
    floor_label = _extract_work_floor_label(work)
    href = rel_url(current_page, f"works/{work_id}.html")

    cover_path, cover_alt = _extract_work_cover(work, ctx)
    pic = render_picture(current_page, cover_path, ctx, alt=cover_alt, loading="lazy")

    data_attrs = ""
    if show_filters_data:
        budget_band = str(work.get("budget_band") or "")
        lot_tags = work.get("lot_tags") or work.get("features") or []
        if isinstance(lot_tags, str):
            lot_tags = [lot_tags]
        method_key = str(work.get("method_key") or method)
        data_attrs = (
            f' data-work-card'
            f' data-budget="{esc(budget_band)}"'
            f' data-lots="{esc("|".join(str(t) for t in lot_tags))}"'
            f' data-method="{esc(method_key)}"'
        )

    spec_items = [x for x in (area, floor_label, method, budget_label) if x]
    specs_html = "".join(f'<span class="tnum">{esc(item)}</span>' for item in spec_items)
    cls_str = f"work-card {extra_cls}".strip()

    return f"""
<article class="{esc(cls_str)}"{data_attrs} data-reveal>
  <a class="work-card__link" href="{esc(href)}">
    <div class="work-card__media">{pic}</div>
    <div class="work-card__body">
      <div class="work-card__top">
        <span class="work-card__num">CASE {esc(num)}</span>
        <span>{esc(area)}</span>
      </div>
      <h3 class="work-card__title">{esc(title)}</h3>
      <div class="work-card__specs">{specs_html}</div>
    </div>
  </a>
</article>
""".strip()


def render_cta_band(
    current_page: str,
    *,
    eyebrow: str = "CONSULTATION & CATALOG",
    title: str = "理想の暮らしを、建築家とゼロから描く。",
    lead: str = "土地探しからの資金計画、10名の建築家との相性相談、初回プラン・お見積りまで無料で承ります。吉祥寺スタジオでの対面相談・オンライン相談ともにご予約可能です。",
    primary_label: str = "無料個別相談を予約する",
    primary_href: str = "events/index.html#reserve",
    secondary_label: str = "無料カタログ・実例集を見る",
    secondary_href: str = "contact/index.html#catalog",
    dark: bool = False,
) -> str:
    """Render quiet architectural closing CTA band."""
    band_cls = "cta-band cta-band--dark" if dark else "cta-band"
    btn1_cls = "btn btn--light-solid" if dark else "btn btn--primary"
    btn2_cls = "btn btn--light" if dark else "btn"
    return f"""
<section class="{band_cls}" aria-label="ご相談・資料請求">
  <div class="container">
    <div class="cta-band__inner" data-reveal>
      <div>
        <p class="eyebrow">{esc(eyebrow)}</p>
        <h2 class="cta-band__title">{esc(title)}</h2>
        <p class="cta-band__lead">{nl2br(lead)}</p>
      </div>
      <div class="cta-band__actions">
        <a class="{btn1_cls}" href="{esc(rel_url(current_page, primary_href))}">{esc(primary_label)}<span class="btn__arrow" aria-hidden="true">→</span></a>
        <a class="{btn2_cls}" href="{esc(rel_url(current_page, secondary_href))}">{esc(secondary_label)}</a>
      </div>
    </div>
  </div>
</section>
""".strip()


def _home_business_jsonld(ctx: dict[str, Any]) -> dict[str, Any]:
    """Generate accurate HomeAndConstructionBusiness JSON-LD from site_config.json."""
    cfg = ctx.get("config") or {}
    company = cfg.get("company") if isinstance(cfg.get("company"), dict) else cfg
    site_url = str(cfg.get("site_url") or cfg.get("url") or SITE_URL_DEFAULT).rstrip("/")
    name = str(company.get("name") or SITE_NAME)
    tel = str(company.get("tel") or company.get("phone") or "0422-21-1835")
    postal = str(company.get("postal_code") or "180-0004")
    address = str(company.get("address") or "東京都武蔵野市吉祥寺本町3-9-14")
    sns = cfg.get("sns") or {}
    same_as = [
        v for k, v in sns.items()
        if isinstance(v, str) and v.startswith("https://")
    ] if isinstance(sns, dict) else []

    data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "HomeAndConstructionBusiness",
        "@id": f"{site_url}/#organization",
        "name": name,
        "alternateName": "GENESIS",
        "url": f"{site_url}/",
        "logo": f"{site_url}/assets/logo/logo-horizontal-dark.svg",
        "image": f"{site_url}/assets/logo/ogp-default.jpg",
        "telephone": tel,
        "priceRange": "¥30,000,000 - ¥55,000,000",
        "address": {
            "@type": "PostalAddress",
            "postalCode": postal,
            "addressRegion": "東京都",
            "addressLocality": "武蔵野市",
            "streetAddress": address.replace("東京都武蔵野市", "").strip() or "吉祥寺本町3-9-14",
            "addressCountry": "JP",
        },
        "openingHoursSpecification": [
            {
                "@type": "OpeningHoursSpecification",
                "dayOfWeek": ["Monday", "Thursday", "Friday", "Saturday", "Sunday"],
                "opens": "09:00",
                "closes": "18:00",
            }
        ],
        "areaServed": ["東京都", "埼玉県", "神奈川県"],
    }
    if same_as:
        data["sameAs"] = same_as
    return data


def _dump_jsonld(obj: dict[str, Any]) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/")


def _render_header(page_path: str, active_nav: str, has_hero: bool) -> str:
    hdr_cls = "site-header site-header--transparent" if has_hero else "site-header"
    home_href = rel_url(page_path, "index.html")
    logo_dark = rel_url(page_path, "assets/logo/logo-horizontal-dark.svg")
    logo_light = rel_url(page_path, "assets/logo/logo-horizontal-light.svg")

    nav_links = []
    for key, label, _en, target in NAV_ITEMS:
        current = ' aria-current="page"' if active_nav == key else ""
        nav_links.append(
            f'<a class="site-nav__link" href="{esc(rel_url(page_path, target))}"{current}>{esc(label)}</a>'
        )

    catalog_href = rel_url(page_path, "contact/index.html#catalog")
    consult_href = rel_url(page_path, "events/index.html#reserve")

    return f"""
<header class="{hdr_cls}" data-site-header>
  <div class="site-header__inner">
    <a class="site-header__logo" href="{esc(home_href)}" aria-label="株式会社ジェネシス トップページ">
      <img class="site-header__logo-dark" src="{esc(logo_dark)}" alt="GENESIS 株式会社ジェネシス" width="163" height="34">
      <img class="site-header__logo-light" src="{esc(logo_light)}" alt="GENESIS 株式会社ジェネシス" width="163" height="34">
    </a>
    <nav class="site-nav" aria-label="メインナビゲーション">
      {"".join(nav_links)}
    </nav>
    <div class="site-header__actions">
      <a class="header-cta header-cta--outline" href="{esc(catalog_href)}">資料請求</a>
      <a class="header-cta header-cta--solid" href="{esc(consult_href)}">無料相談</a>
    </div>
    <button
      type="button"
      class="menu-toggle"
      aria-label="メニューを開く"
      aria-expanded="false"
      aria-controls="mobile-drawer"
      data-drawer-open
    >
      <span class="menu-toggle__bars" aria-hidden="true">
        <span></span><span></span><span></span>
      </span>
    </button>
  </div>
</header>
""".strip()


def _render_mobile_drawer(page_path: str, ctx: dict[str, Any]) -> str:
    cfg = ctx.get("config") or {}
    company = cfg.get("company") if isinstance(cfg.get("company"), dict) else cfg
    tel = str(company.get("tel") or company.get("phone") or "0422-21-1835")
    hours = str(company.get("hours") or "9:00〜18:00（定休日：火・水・祝日）")
    postal = str(company.get("postal_code") or "180-0004")
    address = str(company.get("address") or "東京都武蔵野市吉祥寺本町3-9-14")
    full_addr = address if address.startswith("〒") else f"〒{postal} {address}"
    logo_dark = rel_url(page_path, "assets/logo/logo-horizontal-dark.svg")

    main_links = "".join(
        f'<li><a class="mobile-drawer__link" href="{esc(rel_url(page_path, target))}">'
        f'<span>{esc(label)}</span><span class="mobile-drawer__en">{esc(en)}</span></a></li>'
        for _key, label, en, target in NAV_ITEMS
    )

    return f"""
<div id="mobile-drawer" class="mobile-drawer" role="dialog" aria-modal="true" aria-label="サイトメニュー" hidden>
  <div class="mobile-drawer__head">
    <a href="{esc(rel_url(page_path, 'index.html'))}" aria-label="株式会社ジェネシス トップページ">
      <img src="{esc(logo_dark)}" alt="GENESIS" width="150" height="27">
    </a>
    <button type="button" class="mobile-drawer__close" aria-label="メニューを閉じる" data-drawer-close>×</button>
  </div>
  <div class="mobile-drawer__body">
    <nav aria-label="モバイルナビゲーション">
      <ul class="mobile-drawer__list">
        {main_links}
      </ul>
      <div class="mobile-drawer__sub">
        <a class="mobile-drawer__sublink" href="{esc(rel_url(page_path, 'voices/index.html'))}">お客様の声・現場記録</a>
        <a class="mobile-drawer__sublink" href="{esc(rel_url(page_path, 'concept-book/index.html'))}">コンセプトブック</a>
        <a class="mobile-drawer__sublink" href="{esc(rel_url(page_path, 'brand-kit/index.html'))}">ブランド・ロゴ指針</a>
        <a class="mobile-drawer__sublink" href="{esc(rel_url(page_path, 'contact/index.html#inquiry'))}">お問い合わせ</a>
      </div>
    </nav>
    <div class="mobile-drawer__ctas">
      <a class="btn btn--primary btn--full" href="{esc(rel_url(page_path, 'events/index.html#reserve'))}">無料個別相談を予約する</a>
      <a class="btn btn--full" href="{esc(rel_url(page_path, 'contact/index.html#catalog'))}">無料カタログ・実例集を請求</a>
      <a class="btn btn--brass btn--full" href="{esc(rel_url(page_path, 'contact/index.html#line'))}">公式LINEで気軽に相談（@mkl7580q）</a>
    </div>
    <div class="mobile-drawer__meta">
      <div>株式会社ジェネシス（吉祥寺スタジオ）</div>
      <div>{esc(full_addr)}</div>
      <div>TEL: <a href="tel:{esc(tel.replace('-', ''))}">{esc(tel)}</a> / {esc(hours)}</div>
    </div>
  </div>
</div>
""".strip()


def _render_footer(page_path: str, ctx: dict[str, Any]) -> str:
    cfg = ctx.get("config") or {}
    company = cfg.get("company") if isinstance(cfg.get("company"), dict) else cfg
    postal = str(company.get("postal_code") or "180-0004")
    raw_addr = str(company.get("address") or "東京都武蔵野市吉祥寺本町3-9-14")
    address = raw_addr if raw_addr.startswith("〒") else f"〒{postal} {raw_addr}"
    tel = str(company.get("tel") or company.get("phone") or "0422-21-1835")
    hours = str(company.get("hours") or "9:00〜18:00（定休日：火・水・祝日）")
    license_text = str(
        company.get("licenses_short")
        or "一般建設業 東京都知事許可（般-6）第132653号 ／ 二級建築士事務所 東京都知事登録 第14954号 ／ 宅地建物取引業 東京都知事（5）第86271号"
    )
    sns = cfg.get("sns") if isinstance(cfg.get("sns"), dict) else {}
    logo_stacked = rel_url(page_path, "assets/logo/logo-stacked-light.svg")

    sns_defs = [
        ("Instagram", sns.get("instagram") or "https://www.instagram.com/genesis_kichijoji/"),
        ("YouTube", sns.get("youtube") or "https://www.youtube.com/@genesis_kichijoji"),
        ("Pinterest", sns.get("pinterest") or "https://www.pinterest.jp/genesis_kichijoji/"),
        ("SUUMO", sns.get("suumo") or "https://suumo.jp/chumon/koumuten/rn_genesisltd/"),
        ("LINE", rel_url(page_path, "contact/index.html#line")),
    ]
    sns_html = "".join(
        f'<a href="{esc(url)}"'
        + (' target="_blank" rel="noopener noreferrer"' if str(url).startswith("http") else "")
        + f">{esc(label)}</a>"
        for label, url in sns_defs
        if url
    )

    return f"""
<footer class="site-footer">
  <div class="container">
    <div class="site-footer__grid">
      <div>
        <a class="site-footer__logo" href="{esc(rel_url(page_path, 'index.html'))}" aria-label="株式会社ジェネシス トップページ">
          <img src="{esc(logo_stacked)}" alt="GENESIS ARCHITECTURAL CUSTOM HOMES — KICHIJOJI" width="148" height="84" loading="lazy">
        </a>
        <div class="site-footer__info">
          <div>株式会社ジェネシス（吉祥寺スタジオ）</div>
          <div>{esc(address)}</div>
          <div>TEL: <a href="tel:{esc(tel.replace('-', ''))}">{esc(tel)}</a></div>
          <div>営業時間：{esc(hours)}</div>
          <span class="site-footer__group">FUKUYA HOLDINGS GROUP</span>
        </div>
        <div class="site-footer__sns" aria-label="公式SNS・掲載媒体">
          {sns_html}
        </div>
      </div>

      <div>
        <p class="site-footer__col-title">Architecture</p>
        <ul class="site-footer__links">
          <li><a href="{esc(rel_url(page_path, 'works/index.html'))}">施工事例</a></li>
          <li><a href="{esc(rel_url(page_path, 'concept/index.html'))}">家づくり・10名の建築家</a></li>
          <li><a href="{esc(rel_url(page_path, 'performance/index.html'))}">性能・4工法・60年サポート</a></li>
          <li><a href="{esc(rel_url(page_path, 'land/index.html'))}">土地探し（福屋グループ連携）</a></li>
        </ul>
      </div>

      <div>
        <p class="site-footer__col-title">Experience</p>
        <ul class="site-footer__links">
          <li><a href="{esc(rel_url(page_path, 'events/index.html'))}">見学会・OB様宅訪問会・相談会</a></li>
          <li><a href="{esc(rel_url(page_path, 'voices/index.html'))}">お客様の声・現場の記録</a></li>
          <li><a href="{esc(rel_url(page_path, 'concept-book/index.html'))}">デジタルコンセプトブック</a></li>
          <li><a href="{esc(rel_url(page_path, 'brand-kit/index.html'))}">ブランド・撮影ガイドライン</a></li>
        </ul>
      </div>

      <div>
        <p class="site-footer__col-title">Company &amp; Contact</p>
        <ul class="site-footer__links">
          <li><a href="{esc(rel_url(page_path, 'company/index.html'))}">会社案内・スタッフ・FAQ</a></li>
          <li><a href="{esc(rel_url(page_path, 'contact/index.html#catalog'))}">無料カタログ請求</a></li>
          <li><a href="{esc(rel_url(page_path, 'events/index.html#reserve'))}">無料個別相談・オンライン予約</a></li>
          <li><a href="{esc(rel_url(page_path, 'contact/index.html#inquiry'))}">お問い合わせ（法人・リフォーム含む）</a></li>
        </ul>
      </div>
    </div>

    <div class="site-footer__bottom">
      <span>{esc(license_text)}</span>
      <span>&copy; 2007–2027 GENESIS Co., Ltd. All Rights Reserved.</span>
    </div>
  </div>
</footer>
""".strip()


def _render_sticky_bar(page_path: str) -> str:
    return f"""
<aside class="sticky-cta" aria-label="クイック相談メニュー" data-sticky-cta>
  <div class="sticky-cta__links">
    <a class="sticky-cta__item" href="{esc(rel_url(page_path, 'contact/index.html#catalog'))}">資料請求</a>
    <a class="sticky-cta__item sticky-cta__item--primary" href="{esc(rel_url(page_path, 'events/index.html#reserve'))}">無料相談</a>
    <a class="sticky-cta__item" href="{esc(rel_url(page_path, 'contact/index.html#line'))}">LINE</a>
  </div>
  <button
    type="button"
    class="sticky-cta__toggle"
    aria-expanded="true"
    aria-label="相談メニューを折りたたむ"
    data-sticky-toggle
  >
    <span class="sticky-cta__reopen-label">相談・LINE</span>
    <span class="sticky-cta__toggle-icon" aria-hidden="true">−</span>
  </button>
</aside>
""".strip()


def _render_cookie_bar() -> str:
    return """
<div class="cookie-bar" role="region" aria-label="Cookieの利用について" data-cookie-bar hidden>
  <div class="cookie-bar__inner">
    <p class="cookie-bar__text"><span class="hide-sp">当サイトは閲覧体験の向上とアクセス解析のため</span>Cookieを使用しています。</p>
    <div class="cookie-bar__actions">
      <button type="button" class="cookie-bar__btn" data-cookie-accept>同意する</button>
      <button type="button" class="cookie-bar__btn cookie-bar__btn--ghost" data-cookie-dismiss>閉じる</button>
    </div>
  </div>
</div>
""".strip()


def render_page(
    *,
    ctx: dict[str, Any],
    page_path: str,
    title: str,
    description: str,
    body_html: str,
    active_nav: str = "",
    has_hero: bool = False,
    og_image: str = "assets/logo/ogp-default.jpg",
    breadcrumbs: list[tuple[str, str | None]] | None = None,
    show_breadcrumb: bool = False,
    extra_jsonld: Iterable[dict[str, Any]] | None = None,
    extra_css: Iterable[str] | None = None,
    extra_js: Iterable[str] | None = None,
    body_class: str = "",
    full_title: bool = False,
    show_sticky_bar: bool = True,
    canonical_path: str | None = None,
) -> str:
    """Render a complete, valid, accessible HTML5 document for any Genesis page."""
    doc_title = title if full_title else f"{title}｜{SITE_NAME}（{SITE_TAGLINE}）"
    canonical = abs_url(ctx, canonical_path or page_path)
    og_img_abs = abs_url(ctx, og_image)

    jsonld_blocks: list[dict[str, Any]] = [_home_business_jsonld(ctx)]
    top_bc_html = ""
    if breadcrumbs:
        bc_html, bc_ld = render_breadcrumb(page_path, breadcrumbs, ctx)
        jsonld_blocks.append(bc_ld)
        if show_breadcrumb:
            top_bc_html = f'<div class="container" style="padding-top:20px">{bc_html}</div>'
    if extra_jsonld:
        jsonld_blocks.extend(extra_jsonld)

    jsonld_tags = "\n  ".join(
        f'<script type="application/ld+json">{_dump_jsonld(block)}</script>'
        for block in jsonld_blocks
    )

    css_files = [
        "assets/css/tokens.css",
        "assets/css/base.css",
        "assets/css/components.css",
        "assets/css/pages.css",
    ]
    if extra_css:
        css_files.extend(extra_css)
    css_tags = "\n  ".join(
        f'<link rel="stylesheet" href="{esc(rel_url(page_path, f))}">'
        for f in css_files
    )

    js_files = ["assets/js/main.js"]
    if extra_js:
        js_files.extend(extra_js)
    js_tags = "\n  ".join(
        f'<script src="{esc(rel_url(page_path, f))}" defer></script>'
        for f in js_files
    )

    classes = []
    if has_hero:
        classes.append("has-hero")
    if body_class:
        classes.append(body_class)
    body_cls_attr = f' class="{esc(" ".join(classes))}"' if classes else ""

    sticky_html = _render_sticky_bar(page_path) if show_sticky_bar else ""

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(doc_title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <meta name="theme-color" content="#F7F5F0">
  <meta property="og:type" content="{'website' if page_path == 'index.html' else 'article'}">
  <meta property="og:site_name" content="{esc(SITE_NAME)}">
  <meta property="og:locale" content="ja_JP">
  <meta property="og:title" content="{esc(doc_title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:image" content="{esc(og_img_abs)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(doc_title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(og_img_abs)}">
  <link rel="icon" href="{esc(rel_url(page_path, 'assets/logo/favicon.svg'))}" type="image/svg+xml">
  <link rel="icon" href="{esc(rel_url(page_path, 'assets/logo/favicon.ico'))}" sizes="any">
  <link rel="apple-touch-icon" href="{esc(rel_url(page_path, 'assets/logo/apple-touch-icon.png'))}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;1,300;1,400&display=swap" media="print" onload="this.media='all'">
  <noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;1,300;1,400&display=swap"></noscript>
  {css_tags}
  {jsonld_tags}
</head>
<body{body_cls_attr}>
  <a class="skip-link" href="#main">本文へスキップ</a>
  {_render_header(page_path, active_nav, has_hero)}
  {_render_mobile_drawer(page_path, ctx)}
  <main id="main">
    {top_bc_html}
    {body_html}
  </main>
  {_render_footer(page_path, ctx)}
  {sticky_html}
  {_render_cookie_bar()}
  {js_tags}
</body>
</html>
"""
