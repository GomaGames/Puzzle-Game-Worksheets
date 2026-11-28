"""Generator, verifier, and SVG renderer for 1-50 Hex Maze worksheets."""

from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

Coord = Tuple[int, int]

RADIUS = 6
START: Coord = (3, -6)   # Exact top-edge center (x = 0)
GOAL: Coord = (-3, 6)    # Exact bottom-edge center (x = 0)
MAX_VAL = 50
MIN_REACHABLE_TILES = 65

AXIAL_DIRS: Tuple[Coord, ...] = (
    (1, 0),
    (1, -1),
    (0, -1),
    (-1, 0),
    (-1, 1),
    (0, 1),
)


@dataclass(frozen=True)
class HexMaze:
    """A verified 1-50 hex maze puzzle."""

    index: int
    seed: int
    grid: Dict[Coord, int]
    solution_path: Tuple[Coord, ...]
    reachable_count: int
    start_twos: int


def all_hex_coords(radius: int = RADIUS) -> List[Coord]:
    """Return all axial coordinates in a regular hexagon of the given radius."""
    coords: List[Coord] = []
    for r in range(-radius, radius + 1):
        q1 = max(-radius, -r - radius)
        q2 = min(radius, -r + radius)
        for q in range(q1, q2 + 1):
            coords.append((q, r))
    return coords


ALL_COORDS: Tuple[Coord, ...] = tuple(all_hex_coords(RADIUS))
COORD_SET = frozenset(ALL_COORDS)


def hex_neighbors(c: Coord) -> List[Coord]:
    """Return valid in-bounds neighboring axial coordinates."""
    q, r = c
    result: List[Coord] = []
    for dq, dr in AXIAL_DIRS:
        nb = (q + dq, r + dr)
        if nb in COORD_SET:
            result.append(nb)
    return result


NEIGHBORS: Dict[Coord, Tuple[Coord, ...]] = {
    c: tuple(hex_neighbors(c)) for c in ALL_COORDS
}


def hex_dist(a: Coord, b: Coord) -> int:
    """Axial Manhattan distance between two hexes."""
    dq = a[0] - b[0]
    dr = a[1] - b[1]
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def _can_reach_goal(
    start: Coord,
    visited: set[Coord],
    max_steps: int,
) -> bool:
    """BFS check whether GOAL is reachable within max_steps avoiding visited."""
    if hex_dist(start, GOAL) > max_steps:
        return False
    if start == GOAL:
        return True
    q = deque([(start, 0)])
    seen = {start}
    while q:
        cur, dist = q.popleft()
        if dist >= max_steps:
            continue
        for nb in NEIGHBORS[cur]:
            if nb == GOAL:
                return dist + 1 <= max_steps
            if nb not in visited and nb not in seen:
                if dist + 1 + hex_dist(nb, GOAL) <= max_steps:
                    seen.add(nb)
                    q.append((nb, dist + 1))
    return False


def _find_main_path(rng: random.Random) -> List[Coord]:
    """Find a meandering 50-tile self-avoiding path from START to GOAL."""
    for _ in range(40):
        path: List[Coord] = [START]
        visited: set[Coord] = {START}
        attempts = 0
        max_attempts = 6000

        def dfs(cur: Coord) -> bool:
            nonlocal attempts
            attempts += 1
            if attempts > max_attempts:
                return False

            step_idx = len(path)  # current tile value (1..50)
            if step_idx == MAX_VAL:
                return cur == GOAL

            remaining = MAX_VAL - step_idx
            if remaining == 1:
                if GOAL in NEIGHBORS[cur]:
                    path.append(GOAL)
                    visited.add(GOAL)
                    return True
                return False

            candidates = [
                nb
                for nb in NEIGHBORS[cur]
                if nb not in visited
                and nb != GOAL
                and hex_dist(nb, GOAL) <= remaining - 1
            ]
            if not candidates:
                return False

            # Score candidates for a lively, meandering path across the hexagon.
            scored: List[Tuple[float, Coord]] = []
            for nb in candidates:
                free_deg = sum(1 for n2 in NEIGHBORS[nb] if n2 not in visited)
                # Slight preference for keeping movement open + lateral exploration.
                x_offset = abs(nb[0] + nb[1] * 0.5)
                score = (
                    rng.random() * 2.5
                    + 0.35 * free_deg
                    + 0.15 * x_offset
                )
                scored.append((score, nb))
            scored.sort(key=lambda item: item[0], reverse=True)

            for _, nb in scored:
                visited.add(nb)
                path.append(nb)
                if _can_reach_goal(nb, visited, remaining - 1):
                    if dfs(nb):
                        return True
                path.pop()
                visited.remove(nb)
            return False

        if dfs(START):
            return path

    raise RuntimeError("Failed to find a 50-tile path from START to GOAL")


def _grow_dead_ends(
    grid: Dict[Coord, Optional[int]],
    main_path: List[Coord],
    rng: random.Random,
) -> None:
    """Grow dead-end branches from START and the main path without creating shortcuts."""

    def can_place(cell: Coord, val: int) -> bool:
        if grid[cell] is not None or not (2 <= val <= MAX_VAL - 1):
            return False
        # Never touch any already-placed tile with value val + 1 (prevents rejoining).
        return all(grid[nb] != val + 1 for nb in NEIGHBORS[cell])

    def extend_branch(start_cell: Coord, start_val: int, max_len: int) -> None:
        cur = start_cell
        val = start_val
        for _ in range(max_len):
            nxt_val = val + 1
            if nxt_val >= MAX_VAL:
                break
            cands = [nb for nb in NEIGHBORS[cur] if can_place(nb, nxt_val)]
            if not cands:
                break
            # Prefer cells with fewer occupied neighbors to wind into open regions.
            rng.shuffle(cands)
            cands.sort(
                key=lambda c: sum(1 for n2 in NEIGHBORS[c] if grid[n2] is not None)
            )
            chosen = cands[0]
            grid[chosen] = nxt_val
            cur = chosen
            val = nxt_val

    # 1. Ensure START (1) has at least one dead-end '2' branch (and optionally a second).
    start_unused = [nb for nb in NEIGHBORS[START] if can_place(nb, 2)]
    rng.shuffle(start_unused)
    for idx, nb in enumerate(start_unused):
        if idx == 0 or rng.random() < 0.5:
            grid[nb] = 2
            extend_branch(nb, 2, rng.randint(10, 22))

    # 2. Grow branches from main-path tiles (values 2..46).
    branch_parents = list(enumerate(main_path[1:-3], start=2))
    rng.shuffle(branch_parents)
    for parent_val, parent_cell in branch_parents:
        cands = [nb for nb in NEIGHBORS[parent_cell] if can_place(nb, parent_val + 1)]
        rng.shuffle(cands)
        for nb in cands:
            if can_place(nb, parent_val + 1):
                grid[nb] = parent_val + 1
                extend_branch(nb, parent_val + 1, rng.randint(5, 16))

    # 3. Iteratively grow off existing branch tiles until no more tree extensions fit.
    changed = True
    while changed:
        changed = False
        placed = [
            (c, v)
            for c, v in grid.items()
            if v is not None and 2 <= v <= MAX_VAL - 2
        ]
        rng.shuffle(placed)
        for cell, val in placed:
            cands = [nb for nb in NEIGHBORS[cell] if can_place(nb, val + 1)]
            if cands:
                chosen = rng.choice(cands)
                grid[chosen] = val + 1
                changed = True


def _fill_remaining_distractors(
    grid: Dict[Coord, Optional[int]],
    main_set: set[Coord],
    rng: random.Random,
) -> Dict[Coord, int]:
    """Fill any remaining empty hexes with safe distractor numbers (2..49)."""
    remaining = [c for c, v in grid.items() if v is None]
    rng.shuffle(remaining)

    for cell in remaining:
        neighbor_vals = {
            grid[nb] for nb in NEIGHBORS[cell] if grid[nb] is not None
        }
        # Pick a value v in 2..49 that has NO neighbor with v + 1 (cannot continue forward),
        # preferring values that look plausible near neighbors (e.g. close in range).
        safe_vals = [
            v
            for v in range(2, MAX_VAL)
            if (v + 1) not in neighbor_vals and v not in neighbor_vals
        ]
        if not safe_vals:
            safe_vals = [v for v in range(2, MAX_VAL) if (v + 1) not in neighbor_vals]
        if not safe_vals:
            # Fallback: avoid bridging any main_set/reachable tile to GOAL.
            safe_vals = [
                v
                for v in range(2, MAX_VAL)
                if not any(
                    nb in main_set and grid[nb] == v + 1 for nb in NEIGHBORS[cell]
                )
            ]
        # Prefer a number near the average of filled neighbors so it blends naturally.
        if neighbor_vals:
            avg = sum(neighbor_vals) / len(neighbor_vals)
            safe_vals.sort(key=lambda v: abs(v - avg) + rng.uniform(0, 6))
            grid[cell] = safe_vals[0]
        else:
            grid[cell] = rng.randint(2, MAX_VAL - 1)

    return {c: int(v) for c, v in grid.items() if v is not None}


def verify_maze(grid: Dict[Coord, int]) -> Tuple[int, int, int]:
    """Strictly verify maze invariants.

    Returns (path_count, reachable_count, start_twos).
    Raises AssertionError if any invariant fails.
    """
    assert len(grid) == len(ALL_COORDS), f"Expected {len(ALL_COORDS)} tiles, got {len(grid)}"
    assert set(grid.keys()) == COORD_SET, "Grid coordinates mismatch"
    assert all(isinstance(v, int) and 1 <= v <= MAX_VAL for v in grid.values()), "Invalid tile value"
    assert grid[START] == 1, "START tile must have value 1"
    assert grid[GOAL] == MAX_VAL, f"GOAL tile must have value {MAX_VAL}"
    assert sum(1 for v in grid.values() if v == 1) == 1, "Multiple 1 tiles found"
    assert sum(1 for v in grid.values() if v == MAX_VAL) == 1, f"Multiple {MAX_VAL} tiles found"

    ways: Dict[Coord, int] = {c: 0 for c in ALL_COORDS}
    ways[START] = 1
    by_val: Dict[int, List[Coord]] = {v: [] for v in range(1, MAX_VAL + 1)}
    for c, v in grid.items():
        by_val[v].append(c)

    for val in range(1, MAX_VAL):
        for u in by_val[val]:
            w = ways[u]
            if w == 0:
                continue
            for nb in NEIGHBORS[u]:
                if grid[nb] == val + 1:
                    ways[nb] += w

    path_count = ways[GOAL]
    reachable_count = sum(1 for c in ALL_COORDS if ways[c] > 0)
    start_twos = sum(1 for nb in NEIGHBORS[START] if grid[nb] == 2)

    assert path_count == 1, f"Expected exactly 1 winning path, got {path_count}"
    assert start_twos >= 2, f"Expected >= 2 '2's adjacent to START, got {start_twos}"
    assert reachable_count >= MIN_REACHABLE_TILES, (
        f"Expected >= {MIN_REACHABLE_TILES} reachable tiles, got {reachable_count}"
    )

    return path_count, reachable_count, start_twos


def generate_maze(index: int, base_seed: int) -> HexMaze:
    """Deterministically generate and verify one 1-50 Hex Maze."""
    for offset in range(100):
        seed = base_seed + offset
        rng = random.Random(seed)
        main_path = _find_main_path(rng)
        grid: Dict[Coord, Optional[int]] = {c: None for c in ALL_COORDS}
        for val, coord in enumerate(main_path, start=1):
            grid[coord] = val

        _grow_dead_ends(grid, main_path, rng)
        completed = _fill_remaining_distractors(grid, set(main_path), rng)

        try:
            _, reachable_count, start_twos = verify_maze(completed)
        except AssertionError:
            continue

        return HexMaze(
            index=index,
            seed=seed,
            grid=completed,
            solution_path=tuple(main_path),
            reachable_count=reachable_count,
            start_twos=start_twos,
        )

    raise RuntimeError(f"Could not generate valid maze #{index} from seed {base_seed}")


def generate_five_mazes() -> List[HexMaze]:
    """Generate the 5 canonical, deterministic 1-50 Hex Mazes."""
    base_seeds = (10501, 20502, 30503, 40504, 50505)
    return [generate_maze(idx, seed) for idx, seed in enumerate(base_seeds, start=1)]


def _axial_to_pixel(coord: Coord, size: float) -> Tuple[float, float]:
    q, r = coord
    x = size * math.sqrt(3.0) * (q + r / 2.0)
    y = size * 1.5 * r
    return x, y


def _hex_points(cx: float, cy: float, size: float) -> str:
    pts: List[str] = []
    for k in range(6):
        angle = math.radians(60 * k + 30)
        px = cx + size * math.cos(angle)
        py = cy + size * math.sin(angle)
        pts.append(f"{px:.2f},{py:.2f}")
    return " ".join(pts)


def render_maze_svg(
    maze: HexMaze,
    player_asset_href: str,
    goal_asset_href: str,
) -> str:
    """Render the complete 1-50 hex maze SVG with player at top and goal at bottom."""
    hex_size = 28.0
    sqrt3 = math.sqrt(3.0)

    half_grid_w = (RADIUS + 0.5) * sqrt3 * hex_size
    half_grid_h = (RADIUS * 1.5 + 1.0) * hex_size

    char_size = 96.0
    arrow_gap = 42.0
    pad_x = 24.0
    pad_y = 14.0

    view_min_x = -half_grid_w - pad_x
    view_width = (half_grid_w + pad_x) * 2.0
    view_min_y = -half_grid_h - arrow_gap - char_size - pad_y
    view_height = (half_grid_h + arrow_gap + char_size + pad_y) * 2.0

    start_cx, start_cy = _axial_to_pixel(START, hex_size)
    goal_cx, goal_cy = _axial_to_pixel(GOAL, hex_size)

    player_x = start_cx - char_size / 2.0
    player_y = start_cy - hex_size - arrow_gap - char_size
    top_arrow_y1 = player_y + char_size + 5.0
    top_arrow_y2 = start_cy - hex_size - 6.0

    bottom_arrow_y1 = goal_cy + hex_size + 6.0
    bottom_arrow_y2 = goal_cy + hex_size + arrow_gap - 5.0
    goal_x = goal_cx - char_size / 2.0
    goal_y = goal_cy + hex_size + arrow_gap

    lines: List[str] = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="{view_min_x:.1f} {view_min_y:.1f} {view_width:.1f} {view_height:.1f}" '
            f'class="maze-svg" role="img" aria-label="1 to 50 Hex Maze">'
        ),
        "  <defs>",
        '    <marker id="arrowhead" markerWidth="10" markerHeight="8" refX="7" refY="4" orient="auto">',
        '      <polygon points="0 0, 10 4, 0 8" fill="#1e293b" />',
        "    </marker>",
        "  </defs>",
        f'  <image href="{player_asset_href}" x="{player_x:.1f}" y="{player_y:.1f}" '
        f'width="{char_size:.1f}" height="{char_size:.1f}" preserveAspectRatio="xMidYMid meet" />',
        f'  <line x1="{start_cx:.1f}" y1="{top_arrow_y1:.1f}" '
        f'x2="{start_cx:.1f}" y2="{top_arrow_y2:.1f}" '
        f'stroke="#1e293b" stroke-width="4" stroke-linecap="round" marker-end="url(#arrowhead)" />',
        '  <g class="hex-grid">',
    ]

    for coord in ALL_COORDS:
        val = maze.grid[coord]
        cx, cy = _axial_to_pixel(coord, hex_size)
        outer_pts = _hex_points(cx, cy, hex_size)
        is_endpoint = coord in (START, GOAL)

        stroke_w = "2.8" if is_endpoint else "1.6"
        lines.append(
            f'    <polygon points="{outer_pts}" fill="#ffffff" '
            f'stroke="#1e293b" stroke-width="{stroke_w}" stroke-linejoin="round" />'
        )
        if is_endpoint:
            inner_pts = _hex_points(cx, cy, hex_size - 4.2)
            lines.append(
                f'    <polygon points="{inner_pts}" fill="none" '
                f'stroke="#1e293b" stroke-width="1.3" stroke-linejoin="round" />'
            )

        font_weight = "800" if is_endpoint else "700"
        font_size = "18" if is_endpoint else "16.5"
        lines.append(
            f'    <text x="{cx:.2f}" y="{cy:.2f}" text-anchor="middle" '
            f'dominant-baseline="central" font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif" '
            f'font-size="{font_size}" font-weight="{font_weight}" fill="#0f172a">{val}</text>'
        )

    lines.extend([
        "  </g>",
        f'  <line x1="{goal_cx:.1f}" y1="{bottom_arrow_y1:.1f}" '
        f'x2="{goal_cx:.1f}" y2="{bottom_arrow_y2:.1f}" '
        f'stroke="#1e293b" stroke-width="4" stroke-linecap="round" marker-end="url(#arrowhead)" />',
        f'  <image href="{goal_asset_href}" x="{goal_x:.1f}" y="{goal_y:.1f}" '
        f'width="{char_size:.1f}" height="{char_size:.1f}" preserveAspectRatio="xMidYMid meet" />',
        "</svg>",
    ])

    return "\n".join(lines)
