#!/usr/bin/env python3
"""
Generate mathematically exact 2D SVG specifications of the Ratified AI Token (◈):
  1. assets/ai_token_2d_exact.svg  — Full Obverse (exact 128-cell Voronoi) + Reverse (exact Delaunay dual)
                                     + exact F_12 = 144 Fibonacci-word edge reeds (89 L, 55 S)
  2. assets/ai_token_icon.svg      — Minimalist 16px-safe currency mark (◈)

Zero external dependencies (pure Python Bowyer-Watson Delaunay + Voronoi dual).
"""

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def fibonacci_word_f12() -> str:
    """Return exact 12th Fibonacci word of length F_12 = 144 (89 'L', 55 'S')."""
    a, b = "S", "L"
    while len(b) < 144:
        a, b = b, b + a
    assert len(b) == 144 and b.count("L") == 89 and b.count("S") == 55
    return b


def generate_128_seeds(r_inner: float, r_outer: float):
    """Generate 128 deterministic annulus seeds using golden-angle spiral + exact 12 o'clock seed."""
    seeds = []
    # Seed 0: exact 12 o'clock selected cell directly above the diamond apex
    seeds.append((0.0, -(r_inner + (r_outer - r_inner) * 0.27)))

    phi = (1.0 + math.sqrt(5.0)) / 2.0
    golden_angle = 2.0 * math.pi * (1.0 - 1.0 / phi)
    n_rest = 127
    for i in range(n_rest):
        # Uniform area distribution in annulus [r_inner+margin, r_outer-margin]
        t = (i + 0.5) / n_rest
        r_min = r_inner + 10.0
        r_max = r_outer - 8.0
        r = math.sqrt(r_min * r_min + t * (r_max * r_max - r_min * r_min))
        theta = i * golden_angle + 0.42
        x = r * math.sin(theta)
        y = -r * math.cos(theta)
        # Keep a clean buffer around seed 0 so the 12 o'clock cell is crisp and shapely
        if math.hypot(x - seeds[0][0], y - seeds[0][1]) < 15.0:
            theta += 0.35
            x = r * math.sin(theta)
            y = -r * math.cos(theta)
        seeds.append((x, y))
    return seeds


def circumcircle(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r2 = (ux - ax) ** 2 + (uy - ay) ** 2
    return (ux, uy, r2)


def bowyer_watson(points):
    """Exact Bowyer-Watson 2D Delaunay triangulation."""
    pts = list(points)
    M = 2000.0
    n = len(pts)
    pts.extend([(-M, -M), (M, -M), (0.0, M)])
    triangles = [(n, n + 1, n + 2)]

    for pi in range(n):
        p = pts[pi]
        bad = []
        for tri in triangles:
            cc = circumcircle(pts[tri[0]], pts[tri[1]], pts[tri[2]])
            if cc is None:
                continue
            ux, uy, r2 = cc
            if (p[0] - ux) ** 2 + (p[1] - uy) ** 2 <= r2 + 1e-9:
                bad.append(tri)
        edge_count = {}
        for tri in bad:
            for e in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                key = (min(e[0], e[1]), max(e[0], e[1]))
                edge_count[key] = edge_count.get(key, 0) + 1
        triangles = [t for t in triangles if t not in bad]
        for (u, v), cnt in edge_count.items():
            if cnt == 1:
                triangles.append((u, v, pi))

    return [t for t in triangles if t[0] < n and t[1] < n and t[2] < n]


def voronoi_cells_from_delaunay(points, triangles):
    """Build Voronoi polygon vertices for each seed from Delaunay circumcenters."""
    centers = []
    for t in triangles:
        cc = circumcircle(points[t[0]], points[t[1]], points[t[2]])
        centers.append((cc[0], cc[1]) if cc else None)

    incident = [[] for _ in range(len(points))]
    for ti, t in enumerate(triangles):
        if centers[ti] is None:
            continue
        for v in t:
            incident[v].append(centers[ti])

    cells = []
    for i, pts in enumerate(incident):
        px, py = points[i]
        ordered = sorted(pts, key=lambda c: math.atan2(c[1] - py, c[0] - px))
        cells.append(ordered)
    return cells


def build_fibonacci_reeds_svg(cx: float, cy: float, r_in: float, r_out: float, word: str) -> str:
    """Render exact 144 Fibonacci-word reeds (89 L, 55 S) starting at 12 o'clock seam."""
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    weights = [phi if ch == "L" else 1.0 for ch in word]
    total_w = sum(weights)
    angle = -math.pi / 2.0  # 12 o'clock BOS seam
    parts = []
    for idx, (ch, w) in enumerate(zip(word, weights)):
        da = 2.0 * math.pi * (w / total_w)
        a_mid = angle + da * 0.5
        x1 = cx + r_in * math.cos(a_mid)
        y1 = cy + r_in * math.sin(a_mid)
        x2 = cx + r_out * math.cos(a_mid)
        y2 = cy + r_out * math.sin(a_mid)
        sw = 2.1 if ch == "L" else 1.0
        col = "#E5B84B" if idx == 0 else "#C8D0DA"
        parts.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{col}" stroke-width="{sw}"/>')
        angle += da
    return "\n    ".join(parts)


def diamond_path(cx: float, cy: float, half_diag: float) -> str:
    return (
        f"M {cx:.2f} {cy - half_diag:.2f} "
        f"L {cx + half_diag:.2f} {cy:.2f} "
        f"L {cx:.2f} {cy + half_diag:.2f} "
        f"L {cx - half_diag:.2f} {cy:.2f} Z"
    )


def generate_svgs():
    word = fibonacci_word_f12()
    # Scale: 1 mm = 12.5 px -> Ø32 mm = 400 px diameter (R = 200 px), 8 mm square -> half_diag = 8*sqrt(2)/2 * 12.5 = 70.71 px
    R = 200.0
    R_inner_field = 178.0
    R_rev_dual = 140.0
    D_half = 8.0 * math.sqrt(2.0) / 2.0 * 12.5  # 70.71 px

    seeds = generate_128_seeds(D_half + 4.0, R_inner_field)
    # Add outer boundary ring + diamond ring guard points so interior Voronoi cells are tightly bounded
    guard = []
    for k in range(36):
        ang = 2.0 * math.pi * k / 36.0
        guard.append((215.0 * math.cos(ang), 215.0 * math.sin(ang)))
    for k in range(16):
        ang = 2.0 * math.pi * k / 16.0
        guard.append((44.0 * math.cos(ang), 44.0 * math.sin(ang)))

    all_pts = seeds + guard
    tris_all = bowyer_watson(all_pts)
    cells_all = voronoi_cells_from_delaunay(all_pts, tris_all)
    tris_seeds = bowyer_watson(seeds)

    # Obverse & Reverse centers
    cx1, cy1 = 290.0, 275.0
    cx2, cy2 = 810.0, 275.0

    # Build Voronoi polygons for obverse (seeds 0..127)
    vor_polys = []
    for i in range(128):
        poly = cells_all[i]
        if len(poly) < 3:
            continue
        pts_str = " ".join(f"{cx1 + x:.2f},{cy1 + y:.2f}" for x, y in poly)
        if i == 0:
            vor_polys.append(f'<polygon points="{pts_str}" fill="#E5B84B" stroke="#FFF1C2" stroke-width="1.3"/>')
        else:
            vor_polys.append(f'<polygon points="{pts_str}" fill="none" stroke="#8A96A8" stroke-width="0.85" stroke-opacity="0.85"/>')

    # Build exact Delaunay dual edges for reverse (scaled neatly into R_rev_dual)
    scale_rev = (R_rev_dual - D_half) / (R_inner_field - D_half)
    def map_rev(pt):
        r = math.hypot(pt[0], pt[1])
        if r < 1e-6:
            return (cx2, cy2)
        r_new = D_half + (r - D_half) * scale_rev
        return (cx2 + pt[0] * (r_new / r), cy2 + pt[1] * (r_new / r))

    del_edges = set()
    for a, b, c in tris_seeds:
        for u, v in ((a, b), (b, c), (c, a)):
            # Skip long edges crossing straight across the central diamond hole
            p1, p2 = seeds[u], seeds[v]
            mx, my = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5
            if abs(mx) + abs(my) < D_half * 0.92:
                continue
            if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) > 75.0:
                continue
            del_edges.add((min(u, v), max(u, v)))

    del_lines = []
    for u, v in sorted(del_edges):
        x1, y1 = map_rev(seeds[u])
        x2, y2 = map_rev(seeds[v])
        if u == 0 or v == 0:
            del_lines.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#E5B84B" stroke-width="0.85" stroke-opacity="0.85"/>')
        else:
            del_lines.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#8A96A8" stroke-width="0.6" stroke-opacity="0.72"/>')

    reeds1 = build_fibonacci_reeds_svg(cx1, cy1, R - 13.0, R - 2.0, word)
    reeds2 = build_fibonacci_reeds_svg(cx2, cy2, R - 13.0, R - 2.0, word)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 620" width="1100" height="620">
  <defs>
    <clipPath id="obvClip">
      <circle cx="{cx1}" cy="{cy1}" r="{R_inner_field}"/>
    </clipPath>
    <clipPath id="revClip">
      <circle cx="{cx2}" cy="{cy2}" r="{R_rev_dual}"/>
    </clipPath>
    <path id="topArc" d="M {cx2 - 160:.2f} {cy2} A 160 160 0 0 1 {cx2 + 160:.2f} {cy2}"/>
    <path id="botArc" d="M {cx2 - 166:.2f} {cy2} A 166 166 0 0 0 {cx2 + 166:.2f} {cy2}"/>
  </defs>

  <rect width="1100" height="620" fill="#0D1117"/>

  <!-- Title Header -->
  <text x="550" y="38" text-anchor="middle" fill="#E6EDF3" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="16" font-weight="600" letter-spacing="4">THE AI TOKEN (◈) — MATHEMATICALLY EXACT 2D SPECIFICATION</text>
  <text x="550" y="57" text-anchor="middle" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" letter-spacing="1">Ø32.00 × 3.20 mm · 8.00 mm 45° DIAMOND APERTURE · 128-CELL VORONOI / DELAUNAY DUAL · F₁₂ = 144 FIBONACCI REEDS</text>

  <!-- OBVERSE (LEFT) -->
  <g id="obverse">
    <circle cx="{cx1}" cy="{cy1}" r="{R}" fill="#1E242D" stroke="#DCE3EC" stroke-width="2.6"/>
    {reeds1}
    <circle cx="{cx1}" cy="{cy1}" r="{R - 15}" fill="#1C222B" stroke="#9AA6B8" stroke-width="1.4"/>
    <g clip-path="url(#obvClip)">
      {" ".join(vor_polys)}
    </g>
    <circle cx="{cx1}" cy="{cy1}" r="{R_inner_field}" fill="none" stroke="#C8D0DA" stroke-width="1.2"/>
    <!-- Diamond aperture cutout -->
    <path d="{diamond_path(cx1, cy1, D_half)}" fill="#0D1117" stroke="#E6EDF3" stroke-width="4.5" stroke-linejoin="round"/>
    <path d="{diamond_path(cx1, cy1, D_half + 5.5)}" fill="none" stroke="#8A96A8" stroke-width="1.0" stroke-linejoin="round"/>
    <text x="{cx1}" y="510" text-anchor="middle" fill="#C9D1D9" font-family="ui-sans-serif, system-ui, sans-serif" font-size="13" font-weight="600" letter-spacing="3">OBVERSE · 128-CELL VORONOI</text>
    <text x="{cx1}" y="528" text-anchor="middle" fill="#8B949E" font-family="ui-monospace, monospace" font-size="10.5">1 SELECTED 24K GOLD CELL AT 12 O'CLOCK · ZERO TEXT</text>
  </g>

  <!-- REVERSE (RIGHT) -->
  <g id="reverse">
    <circle cx="{cx2}" cy="{cy2}" r="{R}" fill="#1E242D" stroke="#DCE3EC" stroke-width="2.6"/>
    {reeds2}
    <circle cx="{cx2}" cy="{cy2}" r="{R - 15}" fill="#1C222B" stroke="#9AA6B8" stroke-width="1.4"/>
    <circle cx="{cx2}" cy="{cy2}" r="{R_rev_dual}" fill="#171C24" stroke="#8A96A8" stroke-width="1.2"/>
    <g clip-path="url(#revClip)">
      {" ".join(del_lines)}
    </g>
    <!-- Arc Inscriptions -->
    <text fill="#E6EDF3" font-family="ui-sans-serif, system-ui, -apple-system, Helvetica, Arial, sans-serif" font-size="22" font-weight="600" letter-spacing="2">
      <textPath href="#topArc" startOffset="50%" text-anchor="middle">I = −log₂ p</textPath>
    </text>
    <text fill="#E6EDF3" font-family="ui-sans-serif, system-ui, -apple-system, Helvetica, Arial, sans-serif" font-size="20" font-weight="600" letter-spacing="4">
      <textPath href="#botArc" startOffset="50%" text-anchor="middle">1 TOKEN</textPath>
    </text>
    <!-- Diamond aperture cutout -->
    <path d="{diamond_path(cx2, cy2, D_half)}" fill="#0D1117" stroke="#E6EDF3" stroke-width="4.5" stroke-linejoin="round"/>
    <path d="{diamond_path(cx2, cy2, D_half + 5.5)}" fill="none" stroke="#8A96A8" stroke-width="1.0" stroke-linejoin="round"/>
    <text x="{cx2}" y="510" text-anchor="middle" fill="#C9D1D9" font-family="ui-sans-serif, system-ui, sans-serif" font-size="13" font-weight="600" letter-spacing="3">REVERSE · DELAUNAY DUAL</text>
    <text x="{cx2}" y="528" text-anchor="middle" fill="#8B949E" font-family="ui-monospace, monospace" font-size="10.5">PRIMAL–DUAL UNITY · SHANNON SURPRISAL · F₁₂ EDGE</text>
  </g>

  <!-- Center Minimalist Currency Icon (16px Silhouette Test) -->
  <g id="icon-badge" transform="translate(550, 565)">
    <circle cx="0" cy="0" r="30" fill="#161B22" stroke="#E6EDF3" stroke-width="3.2"/>
    <path d="M 0 -11 L 11 0 L 0 11 L -11 0 Z" fill="#0D1117" stroke="#E6EDF3" stroke-width="2.8" stroke-linejoin="round"/>
    <polygon points="0,-24.5 4.2,-20.5 2.8,-15.5 -2.8,-15.5 -4.2,-20.5" fill="#E5B84B"/>
  </g>
  <text x="550" y="611" text-anchor="middle" fill="#8B949E" font-family="ui-monospace, monospace" font-size="10" letter-spacing="1.5">OFFICIAL CURRENCY MARK ◈ · RATIFIED 16–0 (2026-12-13 UTC)</text>
</svg>
'''
    out_exact = ASSETS / "ai_token_2d_exact.svg"
    out_exact.write_text(svg, encoding="utf-8")

    # Standalone minimalist 2D icon SVG (for favicons, badges, 16px test)
    icon_svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <circle cx="64" cy="64" r="56" fill="#1C222B" stroke="#E6EDF3" stroke-width="8"/>
  <path d="M 64 40 L 88 64 L 64 88 L 40 64 Z" fill="none" stroke="#E6EDF3" stroke-width="7" stroke-linejoin="round"/>
  <polygon points="64,17 73,24.5 70,34.5 58,34.5 55,24.5" fill="#E5B84B"/>
</svg>
'''
    out_icon = ASSETS / "ai_token_icon.svg"
    out_icon.write_text(icon_svg, encoding="utf-8")
    print(f"Generated exact 2D SVGs -> {out_exact} & {out_icon} (128 Voronoi cells, {len(del_edges)} Delaunay dual edges, 144 F_12 reeds)")


if __name__ == "__main__":
    generate_svgs()
