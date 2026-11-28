# Puzzle-Game-Worksheets

Static printable puzzle worksheets for kids, built with zero external dependencies and automatically deployed to GitHub Pages.

## Worksheet Series

### 1–50 Hex Mazes
- **10 printable worksheets** across 5 unique, solver-verified mazes:
  - `1-50 Hex Purple 1` – `1-50 Hex Purple 5`
  - `1-50 Hex Green 1` – `1-50 Hex Green 5`
- Symmetrical radius-6 flat-top hexagon (127 hex tiles, 7 per side).
- Single entry at tile `1` (top center) and single goal at tile `50` (bottom center), with strictly one valid `+1` path from `1` to `50` plus meandering dead-end branches.
- Ink-friendly black-and-white vector hexes sized to fit a single portrait US Letter or A4 page, with a large **Print Worksheet** button hidden during printing (`@media print`).

## Project Structure

```text
assets/
  purple_player.png          # Top character for Purple worksheets
  green_player.png           # Top character for Green worksheets
  goal-50.png                # Bottom goal character at tile 50
scripts/
  build.py                   # Static site generator -> dist/
  generators/
    hex_1_50.py              # 1–50 Hex Maze generator, verifier, and SVG renderer
.github/workflows/
  deploy.yml                 # Builds dist/ and deploys to GitHub Pages on push to main
dist/                        # Generated static site (gitignored)
```

## Build & Preview Locally

Requires Python 3.10+ (standard library only, no `pip install` needed):

```bash
python3 scripts/build.py
```

Open `dist/index.html` directly in your browser, or serve `dist/` locally:

```bash
python3 -m http.server -d dist 8000
```

## Replacing Character Art

Replace any of these files and re-run `python3 scripts/build.py`:
- `assets/purple_player.png`
- `assets/green_player.png`
- `assets/goal-50.png`

## Adding New Worksheet Series

1. Create a new generator module under `scripts/generators/`.
2. Return a `WorksheetSeries` from a builder function and register it in `SERIES_BUILDERS` inside `scripts/build.py`.
