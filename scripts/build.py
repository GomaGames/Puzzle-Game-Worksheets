#!/usr/bin/env python3
"""Static site generator for Puzzle Game Worksheets."""

from __future__ import annotations

import html
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.generators.hex_1_50 import generate_five_mazes, render_maze_svg

ASSETS_DIR = ROOT_DIR / "assets"
DIST_DIR = ROOT_DIR / "dist"
WORKSHEETS_DIR = DIST_DIR / "worksheets"


@dataclass(frozen=True)
class WorksheetEntry:
    """Metadata and rendered SVG for a single printable worksheet."""

    worksheet_id: str
    slug: str
    variant: str
    number: int
    instructions: str
    svg_markup: str


@dataclass(frozen=True)
class WorksheetSeries:
    """A grouped set of worksheets displayed together on the main menu."""

    title: str
    subtitle: str
    goal_preview_asset: str
    variants: List[tuple[str, str, List[WorksheetEntry]]]


def build_hex_1_50_series() -> WorksheetSeries:
    """Build the 1-50 Hex Mazes series (Purple 1-5 and Green 1-5)."""
    mazes = generate_five_mazes()
    instructions = (
        "Start at 1 and follow the numbers in order (1 → 2 → 3 … → 50) to reach the goal!"
    )

    variant_configs = [
        ("Purple", "assets/purple_player.png"),
        ("Green", "assets/green_player.png"),
    ]

    variants: List[tuple[str, str, List[WorksheetEntry]]] = []
    for variant_name, asset_rel in variant_configs:
        entries: List[WorksheetEntry] = []
        for maze in mazes:
            worksheet_id = f"1-50 Hex {variant_name} {maze.index}"
            slug = f"1-50-hex-{variant_name.lower()}-{maze.index}.html"
            svg = render_maze_svg(
                maze=maze,
                player_asset_href=f"../{asset_rel}",
                goal_asset_href="../assets/goal-50.png",
            )
            entries.append(
                WorksheetEntry(
                    worksheet_id=worksheet_id,
                    slug=slug,
                    variant=variant_name,
                    number=maze.index,
                    instructions=instructions,
                    svg_markup=svg,
                )
            )
        variants.append((variant_name, asset_rel, entries))

    return WorksheetSeries(
        title="1–50 Hex Mazes",
        subtitle="Trace a continuous path from 1 at the top to 50 at the bottom (+1 per step).",
        goal_preview_asset="assets/goal-50.png",
        variants=variants,
    )


SERIES_BUILDERS: List[Callable[[], WorksheetSeries]] = [
    build_hex_1_50_series,
]


def render_worksheet_html(entry: WorksheetEntry) -> str:
    """Render a standalone printable HTML page for a worksheet."""
    title_esc = html.escape(entry.worksheet_id)
    inst_esc = html.escape(entry.instructions)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title_esc} — Printable Worksheet</title>
  <style>
    @page {{
      size: portrait;
      margin: 0.35in;
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      padding: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      color: #0f172a;
      background: #f1f5f9;
    }}

    .toolbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      max-width: 820px;
      margin: 1rem auto 0.75rem;
      padding: 0.75rem 1rem;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 12px;
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
    }}

    .back-link {{
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      color: #1e293b;
      text-decoration: none;
      font-weight: 600;
      font-size: 0.95rem;
      padding: 0.5rem 0.85rem;
      border-radius: 8px;
      border: 1px solid #cbd5e1;
      background: #f8fafc;
    }}

    .back-link:hover {{
      background: #e2e8f0;
    }}

    .print-btn {{
      appearance: none;
      border: none;
      border-radius: 10px;
      background: #1d4ed8;
      color: #ffffff;
      font-size: 1.05rem;
      font-weight: 700;
      padding: 0.7rem 1.5rem;
      cursor: pointer;
      box-shadow: 0 2px 6px rgba(29, 78, 216, 0.25);
    }}

    .print-btn:hover {{
      background: #1e40af;
    }}

    .sheet {{
      width: min(8.0in, calc(100vw - 1.5rem));
      margin: 0 auto 2rem;
      padding: 0.25in 0.3in 0.2in;
      background: #ffffff;
      border-radius: 12px;
      box-shadow: 0 4px 18px rgba(15, 23, 42, 0.08);
      display: flex;
      flex-direction: column;
      align-items: center;
    }}

    .sheet-header {{
      width: 100%;
      border-bottom: 2px solid #1e293b;
      padding-bottom: 0.45rem;
      margin-bottom: 0.45rem;
    }}

    .header-top {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 0.75rem;
      margin-bottom: 0.3rem;
    }}

    .worksheet-id {{
      margin: 0;
      font-size: 1.35rem;
      font-weight: 800;
      letter-spacing: -0.01em;
    }}

    .name-date {{
      font-size: 0.92rem;
      font-weight: 600;
      color: #334155;
      white-space: nowrap;
    }}

    .instructions {{
      margin: 0;
      font-size: 0.95rem;
      color: #1e293b;
    }}

    .puzzle-frame {{
      width: 100%;
      display: flex;
      justify-content: center;
      align-items: center;
    }}

    .maze-svg {{
      width: 100%;
      max-width: 6.9in;
      height: auto;
      max-height: 8.65in;
      display: block;
    }}

    @media print {{
      html,
      body {{
        background: #ffffff !important;
        margin: 0 !important;
        padding: 0 !important;
      }}

      .no-print {{
        display: none !important;
      }}

      .sheet {{
        width: 100% !important;
        max-width: none !important;
        height: 9.85in;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        justify-content: flex-start;
        page-break-inside: avoid;
        break-inside: avoid;
      }}

      .puzzle-frame {{
        flex: 1 1 auto;
        min-height: 0;
        width: 100%;
      }}

      .maze-svg {{
        max-width: 100%;
        max-height: 8.65in;
        width: auto;
        height: 100%;
      }}
    }}
  </style>
</head>
<body>
  <nav class="toolbar no-print" aria-label="Worksheet actions">
    <a class="back-link" href="../index.html">← Back to Menu</a>
    <button type="button" class="print-btn" onclick="window.print()">Print Worksheet</button>
  </nav>

  <main class="sheet">
    <header class="sheet-header">
      <div class="header-top">
        <h1 class="worksheet-id">{title_esc}</h1>
        <div class="name-date">Name: ________________________ &nbsp;&nbsp; Date: ____________</div>
      </div>
      <p class="instructions">{inst_esc}</p>
    </header>

    <div class="puzzle-frame">
      {entry.svg_markup}
    </div>
  </main>
</body>
</html>
"""


def render_index_html(series_list: List[WorksheetSeries]) -> str:
    """Render the main menu page grouping worksheets by series."""
    sections_html: List[str] = []
    for series in series_list:
        columns_html: List[str] = []
        for variant_name, asset_rel, entries in series.variants:
            badge_class = variant_name.lower()
            items = "\n".join(
                f'          <li><a class="sheet-link" href="worksheets/{html.escape(e.slug)}">'
                f'<span class="sheet-name">{html.escape(e.worksheet_id)}</span>'
                f'<span class="sheet-action">Open →</span></a></li>'
                for e in entries
            )
            columns_html.append(
                f"""      <div class="variant-card variant-{html.escape(badge_class)}">
        <div class="variant-header">
          <img class="char-preview" src="{html.escape(asset_rel)}" alt="{html.escape(variant_name)} player character" />
          <div>
            <h3>{html.escape(variant_name)} Edition</h3>
            <p class="variant-meta">{len(entries)} printable mazes</p>
          </div>
        </div>
        <ul class="sheet-list">
{items}
        </ul>
      </div>"""
            )

        sections_html.append(
            f"""  <section class="series-section">
    <div class="series-header">
      <div>
        <h2>{html.escape(series.title)}</h2>
        <p class="series-subtitle">{html.escape(series.subtitle)}</p>
      </div>
      <div class="goal-preview" title="Goal character at 50">
        <img src="{html.escape(series.goal_preview_asset)}" alt="Goal 50 character" />
        <span>Goal: 50</span>
      </div>
    </div>
    <div class="variants-grid">
{chr(10).join(columns_html)}
    </div>
  </section>"""
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Puzzle Game Worksheets</title>
  <style>
    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      padding: 2rem 1rem 3rem;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      color: #0f172a;
      background: #f8fafc;
      line-height: 1.5;
    }}

    .container {{
      max-width: 920px;
      margin: 0 auto;
    }}

    .page-header {{
      margin-bottom: 2rem;
      text-align: center;
    }}

    .page-header h1 {{
      margin: 0 0 0.4rem;
      font-size: 2rem;
      font-weight: 800;
      letter-spacing: -0.02em;
    }}

    .page-header p {{
      margin: 0;
      color: #475569;
      font-size: 1.05rem;
    }}

    .series-section {{
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 16px;
      padding: 1.5rem;
      margin-bottom: 1.75rem;
      box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }}

    .series-header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      flex-wrap: wrap;
      margin-bottom: 1.25rem;
      padding-bottom: 1rem;
      border-bottom: 1px solid #e2e8f0;
    }}

    .series-header h2 {{
      margin: 0 0 0.25rem;
      font-size: 1.4rem;
    }}

    .series-subtitle {{
      margin: 0;
      color: #475569;
      font-size: 0.95rem;
    }}

    .goal-preview {{
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      padding: 0.4rem 0.75rem;
      background: #fefce8;
      border: 1px solid #fde047;
      border-radius: 999px;
      font-size: 0.85rem;
      font-weight: 700;
      color: #854d0e;
    }}

    .goal-preview img {{
      width: 32px;
      height: 32px;
      object-fit: contain;
    }}

    .variants-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 1.25rem;
    }}

    .variant-card {{
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      padding: 1rem;
      background: #f8fafc;
    }}

    .variant-purple {{
      border-top: 4px solid #7e22ce;
    }}

    .variant-green {{
      border-top: 4px solid #15803d;
    }}

    .variant-header {{
      display: flex;
      align-items: center;
      gap: 0.85rem;
      margin-bottom: 0.9rem;
    }}

    .char-preview {{
      width: 56px;
      height: 56px;
      object-fit: contain;
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      padding: 4px;
    }}

    .variant-header h3 {{
      margin: 0;
      font-size: 1.1rem;
    }}

    .variant-meta {{
      margin: 0.1rem 0 0;
      font-size: 0.85rem;
      color: #64748b;
    }}

    .sheet-list {{
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
    }}

    .sheet-link {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0.65rem 0.85rem;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      text-decoration: none;
      color: #0f172a;
      font-weight: 600;
      transition: border-color 0.15s ease, transform 0.1s ease;
    }}

    .sheet-link:hover {{
      border-color: #1d4ed8;
      transform: translateY(-1px);
    }}

    .sheet-action {{
      font-size: 0.85rem;
      color: #1d4ed8;
      font-weight: 700;
    }}
  </style>
</head>
<body>
  <main class="container">
    <header class="page-header">
      <h1>Puzzle Game Worksheets</h1>
      <p>Click any worksheet below to open a clean, ink-friendly printable page.</p>
    </header>

{chr(10).join(sections_html)}
  </main>
</body>
</html>
"""


def build() -> None:
    """Build the entire static site into dist/."""
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    WORKSHEETS_DIR.mkdir(parents=True, exist_ok=True)

    # Copy character assets
    dist_assets = DIST_DIR / "assets"
    if ASSETS_DIR.exists():
        shutil.copytree(ASSETS_DIR, dist_assets)

    series_list = [builder() for builder in SERIES_BUILDERS]

    # Write individual printable worksheets
    total_written = 0
    for series in series_list:
        for _, _, entries in series.variants:
            for entry in entries:
                out_path = WORKSHEETS_DIR / entry.slug
                out_path.write_text(render_worksheet_html(entry), encoding="utf-8")
                total_written += 1

    # Write main menu
    (DIST_DIR / "index.html").write_text(render_index_html(series_list), encoding="utf-8")
    print(f"Built {total_written} worksheets into {DIST_DIR}")


if __name__ == "__main__":
    build()
