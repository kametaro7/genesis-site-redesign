#!/usr/bin/env python3
"""Static site build pipeline for the redesigned Genesis website.

Loads verified JSON data from $SITE_ROOT/data/, copies $SITE_ROOT/assets/ into
$SITE_ROOT/dist/assets/, invokes pages_core.render_core_pages(ctx) and
pages_sub.render_subpages(ctx), and emits sitemap.xml and robots.txt.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

SRC_DIR = Path(__file__).resolve().parent
SITE_ROOT = SRC_DIR.parent
DATA_DIR = SITE_ROOT / "data"
ASSETS_DIR = SITE_ROOT / "assets"
DIST_DIR = SITE_ROOT / "dist"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import layout  # noqa: E402


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _unwrap_list(raw: Any, *candidate_keys: str) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for key in candidate_keys:
            val = raw.get(key)
            if isinstance(val, list):
                return val
    return []


def build_context() -> dict[str, Any]:
    """Load all JSON data sources and construct the shared build context dict."""
    config = _load_json(DATA_DIR / "site_config.json", {})
    works_raw = _load_json(DATA_DIR / "works.json", [])
    architects_raw = _load_json(DATA_DIR / "architects.json", [])
    voices_raw = _load_json(DATA_DIR / "voices.json", [])
    pages_content = _load_json(DATA_DIR / "pages_content.json", {})
    media = _load_json(DATA_DIR / "media_manifest.json", {})

    written_pages: list[str] = []

    def write_page(rel_path: str, html_content: str) -> Path:
        clean_rel = rel_path.lstrip("/")
        out_path = DIST_DIR / clean_rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html_content, encoding="utf-8")
        if clean_rel not in written_pages:
            written_pages.append(clean_rel)
        return out_path

    ctx: dict[str, Any] = {
        "site_root": SITE_ROOT,
        "data_dir": DATA_DIR,
        "assets_dir": ASSETS_DIR,
        "dist_dir": DIST_DIR,
        "config": config,
        "works": _unwrap_list(works_raw, "works", "cases", "items"),
        "works_meta": works_raw if isinstance(works_raw, dict) else {},
        "architects": _unwrap_list(architects_raw, "architects", "items"),
        "voices": _unwrap_list(voices_raw, "voices", "testimonials", "items"),
        "pages_content": pages_content if isinstance(pages_content, dict) else {},
        "media": media,
        "written_pages": written_pages,
        "write_page": write_page,
    }
    ctx["render_page"] = lambda **kwargs: layout.render_page(ctx=ctx, **kwargs)
    return ctx


def _copy_assets() -> int:
    dst_assets = DIST_DIR / "assets"
    if dst_assets.exists():
        shutil.rmtree(dst_assets)
    if not ASSETS_DIR.exists():
        return 0
    shutil.copytree(ASSETS_DIR, dst_assets)
    return sum(1 for p in dst_assets.rglob("*") if p.is_file())


def _emit_sitemap_and_robots(ctx: dict[str, Any]) -> None:
    pages = sorted(ctx["written_pages"])
    urls = "\n".join(
        f"  <url><loc>{layout.esc(layout.abs_url(ctx, p))}</loc></url>"
        for p in pages
    )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n"
        "</urlset>\n"
    )
    (DIST_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    robots = (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {layout.abs_url(ctx, 'sitemap.xml')}\n"
    )
    (DIST_DIR / "robots.txt").write_text(robots, encoding="utf-8")


def main() -> int:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    asset_count = _copy_assets()
    ctx = build_context()

    # Core pages
    try:
        import pages_core

        pages_core.render_core_pages(ctx)
    except ModuleNotFoundError:
        print("[build] Notice: pages_core.py not yet present; skipping core pages.")

    # Subpages (owned by @frontend-pages)
    try:
        import pages_sub

        pages_sub.render_subpages(ctx)
    except ModuleNotFoundError:
        print("[build] Notice: pages_sub.py not yet present; skipping subpages.")

    _emit_sitemap_and_robots(ctx)

    print(
        f"[build] Done: {len(ctx['written_pages'])} HTML pages, "
        f"{asset_count} assets copied -> {DIST_DIR}"
    )
    for page in sorted(ctx["written_pages"]):
        print(f"  - {page}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
