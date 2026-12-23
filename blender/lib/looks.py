"""Art-history look engine grounded in masterwork palettes, key, and substrates.

Every style is a filter on the same GNM render. The engine does not copy a
painting; it reconstructs the working method: pigment, tonal key, mark, and
the physical support (gold leaf, tesserae, lime intonaco, leaded glass,
laid paper, washi, linen).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
LOOK_SPEC = json.loads((REPO_ROOT / "schema" / "looks.json").read_text(encoding="utf-8"))

LOOKS = tuple(LOOK_SPEC["looks"])
ALIASES = dict(LOOK_SPEC["aliases"])
MATERIAL_LOOKS = set(LOOK_SPEC["material_looks"])


def canonical_look(look: str | None) -> str:
    if not look:
        return "photoreal"
    look = ALIASES.get(look, look)
    return look if look in LOOKS else "photoreal"


def needs_stylize(look: str) -> bool:
    return canonical_look(look) not in MATERIAL_LOOKS


def stylize_png(src: Path, dst: Path, look: str) -> None:
    look = canonical_look(look)
    if look in MATERIAL_LOOKS:
        if src != dst:
            dst.write_bytes(src.read_bytes())
        return
    image = _read_png(src)
    out = apply_look(image, look)
    _write_png(dst, out)


def stylize_sequence(out_dir: Path, look: str) -> None:
    if not needs_stylize(look):
        return
    for frame in sorted(out_dir.glob("frame_*.png")):
        stylize_png(frame, frame, look)


def apply_look(image: np.ndarray, look: str) -> np.ndarray:
    look = canonical_look(look)
    filters = {
        "byzantine_icon": _byzantine_icon,
        "byzantine_mosaic": _byzantine_mosaic,
        "fresco": _fresco,
        "stained_glass": _stained_glass,
        "renaissance_sanguine": lambda im: _dessin(im, tone="sanguine"),
        "renaissance_sfumato": _sfumato,
        "baroque": _baroque,
        "ukiyoe": _ukiyoe,
        "impressionism": _impressionism,
        "pointillism": _pointillism,
        "watercolor": _watercolor,
        "dessin_graphite": lambda im: _dessin(im, tone="graphite"),
        "dessin_charcoal": lambda im: _dessin(im, tone="charcoal"),
        "illustration": _illustration,
    }
    return filters.get(look, lambda im: im)(image)


def _luma(image: np.ndarray) -> np.ndarray:
    return image[..., 0] * 0.299 + image[..., 1] * 0.587 + image[..., 2] * 0.114


def _hex(value: str) -> np.ndarray:
    value = value.lstrip("#")
    return np.array([int(value[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def _ramp(gray: np.ndarray, stops: list[tuple[float, str]]) -> np.ndarray:
    colors = [(_t, _hex(c)) for _t, c in stops]
    out = np.zeros(gray.shape + (3,), dtype=np.float32)
    for i in range(len(colors) - 1):
        t0, c0 = colors[i]
        t1, c1 = colors[i + 1]
        mask = (gray >= t0) & (gray <= t1 if i == len(colors) - 2 else gray < t1)
        u = np.clip((gray - t0) / max(t1 - t0, 1e-5), 0, 1)
        mixed = c0 * (1.0 - u[..., None]) + c1 * u[..., None]
        out[mask] = mixed[mask]
    out[gray < colors[0][0]] = colors[0][1]
    out[gray > colors[-1][0]] = colors[-1][1]
    return out


def _paper(h: int, w: int, tint: tuple[float, float, float], laid: bool = True, fiber: float = 0.03) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w]
    grain = fiber * np.sin(xx * 0.37) * np.sin(yy * 0.11)
    if laid:
        # Laid lines and chain lines of handmade paper.
        grain = grain + 0.028 * np.sin(yy * 0.92) + 0.012 * np.sin(xx * 0.16)
    paper = np.zeros((h, w, 3), dtype=np.float32)
    paper[..., 0] = tint[0] + grain
    paper[..., 1] = tint[1] + grain
    paper[..., 2] = tint[2] + grain * 0.75
    return np.clip(paper, 0, 1)


def _plaster(h: int, w: int) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w]
    grit = 0.035 * np.sin(xx * 0.91 + yy * 0.17) * np.sin(yy * 0.63)
    # Intonaco is lime, sand, and marble dust. Hairline cracks stay faint.
    crack = ((np.sin(xx * 0.27 + yy * 0.13) > 0.998) | (np.sin(xx * 0.09 - yy * 0.19) > 0.9985)).astype(np.float32)
    # Giornata seams: the day's plaster join, slightly darker.
    seam = ((yy % 118) < 2).astype(np.float32) * 0.06
    plaster = _paper(h, w, (0.91, 0.87, 0.78), laid=False, fiber=0.018)
    plaster += grit[..., None]
    plaster *= 1.0 - 0.07 * crack[..., None] - seam[..., None]
    return np.clip(plaster, 0, 1)


def _washi(h: int, w: int) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w]
    # Kozo fibers run long and irregular through the sheet.
    fiber = 0.04 * np.sin(xx * 0.17 + yy * 0.03) + 0.025 * np.sin(yy * 0.48 + xx * 0.02)
    paper = np.zeros((h, w, 3), dtype=np.float32)
    paper[..., 0] = 0.95 + fiber
    paper[..., 1] = 0.91 + fiber * 0.8
    paper[..., 2] = 0.80 + fiber * 0.5
    return np.clip(paper, 0, 1)


def _gold_leaf(h: int, w: int, gray: np.ndarray) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w]
    # Burnished leaf over red bole: warm gold, faint leaf seams, no atmosphere.
    seam = 0.04 * ((xx % 47) < 1).astype(np.float32) + 0.03 * ((yy % 61) < 1).astype(np.float32)
    tone = np.clip(0.58 + 0.22 * np.sin(xx * 0.021) + 0.08 * np.sin(yy * 0.017) + 0.06 * gray, 0, 1)
    gold = _ramp(tone, [(0.0, "#6e4a12"), (0.35, "#b8860b"), (0.62, "#d4af37"), (0.84, "#f0d78c"), (1.0, "#f7ecc0")])
    gold *= 1.0 - seam[..., None]
    # Red bole shows at worn leaf edges.
    bole = _hex("#8a3a22")
    gold = gold * (1.0 - 0.18 * seam[..., None]) + bole * (0.18 * seam[..., None])
    return np.clip(gold, 0, 1)


def _edges(gray: np.ndarray) -> np.ndarray:
    edge = np.zeros_like(gray)
    edge[1:-1, 1:-1] = np.abs(gray[1:-1, 1:-1] - gray[:-2, 1:-1]) + np.abs(gray[1:-1, 1:-1] - gray[1:-1, :-2])
    return edge


def _hatch(gray: np.ndarray, spacing: int, angle: str) -> np.ndarray:
    h, w = gray.shape
    yy, xx = np.mgrid[0:h, 0:w]
    if angle == "diag":
        lines = ((xx + yy) % spacing) < 1
    elif angle == "anti":
        lines = ((xx - yy) % spacing) < 1
    elif angle == "vert":
        lines = (xx % spacing) < 1
    else:
        lines = (yy % spacing) < 1
    return lines.astype(np.float32)


def _row_background(image: np.ndarray) -> np.ndarray:
    """Estimate the studio ground on each row from the side margins.

    The floor is a vertical gradient, so one bottom median misses the lighter
    band behind the legs. Skin and cloth in the margin are ignored.
    """
    h, w, _ = image.shape
    side = max(10, w // 14)
    band = np.concatenate([image[:, :side], image[:, -side:]], axis=1)
    sat = band.max(axis=-1) - band.min(axis=-1)
    cool = band[..., 2] - band[..., 0]
    # A blue shirt is cooler than the studio gray, even in shadow. Skin is warm.
    usable = (sat < 0.12) & (cool < 0.058) & (cool > -0.02)
    rows = np.zeros((h, 3), dtype=np.float32)
    valid = np.zeros(h, dtype=bool)
    for y in range(h):
        pick = band[y][usable[y]]
        if len(pick) < 8:
            continue
        median = np.median(pick, axis=0)
        # Reject a margin median that has drifted onto cloth or skin.
        if float(median[2] - median[0]) > 0.05 or float(median.max() - median.min()) > 0.08:
            continue
        rows[y] = median
        valid[y] = True
    if not np.any(valid):
        rows[:] = np.median(image[:6].reshape(-1, 3), axis=0)
        return rows
    known = np.flatnonzero(valid)
    for y in range(h):
        if valid[y]:
            continue
        before = known[known < y]
        after = known[known > y]
        if len(before) and len(after):
            y0 = int(before[-1])
            y1 = int(after[0])
            u = (y - y0) / max(y1 - y0, 1)
            rows[y] = rows[y0] * (1.0 - u) + rows[y1] * u
        elif len(before):
            rows[y] = rows[int(before[-1])]
        else:
            rows[y] = rows[int(after[0])]
    return rows


def _figure_mask(gray: np.ndarray, image: np.ndarray | None = None) -> np.ndarray:
    """Separate the figure from the studio wall, floor gradient, and cast shadow."""
    if image is None:
        wall = float(np.median(gray[:6, :]))
        floor = float(np.median(gray[-8:, :]))
        bg = (np.abs(gray - wall) < 0.06) | (np.abs(gray - floor) < 0.07)
        return np.clip(1.0 - bg.astype(np.float32), 0, 1)
    row_bg = _row_background(image)
    delta = np.linalg.norm(image - row_bg[:, None, :], axis=-1)
    sat = image.max(axis=-1) - image.min(axis=-1)
    cool = image[..., 2] - image[..., 0]
    # Studio gray, including the floor gradient and cast shadow. A blue shirt is cooler than this family.
    luma = _luma(image)
    # Lit cloth can be as muted as the studio gray, but a chromatic shirt stays figure.
    # Gray floor, horizon, and cast shadow stay background.
    chromatic = (sat > 0.07) | (np.abs(cool) > 0.035)
    passable = (delta < 0.12) | ((~chromatic) & (sat < 0.08) & (luma < 0.5) & (delta < 0.2))
    ground = np.zeros(passable.shape, dtype=bool)
    ground[0, :] = passable[0, :]
    ground[-1, :] = passable[-1, :]
    ground[:, 0] = passable[:, 0]
    ground[:, -1] = passable[:, -1]
    # Flood only from the frame edge, so shadowed cloth inside the silhouette stays figure.
    for _ in range(max(image.shape[:2])):
        grown = ground.copy()
        grown[1:, :] |= ground[:-1, :]
        grown[:-1, :] |= ground[1:, :]
        grown[:, 1:] |= ground[:, :-1]
        grown[:, :-1] |= ground[:, 1:]
        grown &= passable
        if np.array_equal(grown, ground):
            break
        ground = grown
    figure = ~ground
    # Close small bites in the hem and between the legs without restoring the cast shadow.
    closed = figure.copy()
    for _ in range(4):
        grown = closed.copy()
        grown[1:, :] |= closed[:-1, :]
        grown[:-1, :] |= closed[1:, :]
        grown[:, 1:] |= closed[:, :-1]
        grown[:, :-1] |= closed[:, 1:]
        closed = grown
    for _ in range(4):
        shrunk = closed.copy()
        shrunk[1:, :] &= closed[:-1, :]
        shrunk[:-1, :] &= closed[1:, :]
        shrunk[:, 1:] &= closed[:, :-1]
        shrunk[:, :-1] &= closed[:, 1:]
        closed = shrunk
    return closed.astype(np.float32)


def _compose(figure_rgb: np.ndarray, ground_rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
    m = np.clip(mask, 0, 1)[..., None]
    return ground_rgb * (1.0 - m) + figure_rgb * m


def _dessin(image: np.ndarray, tone: str) -> np.ndarray:
    gray = _luma(image)
    h, w = gray.shape
    if tone == "sanguine":
        # Michelangelo, Sistine studies: hematite on beige laid paper, diagonal hatch.
        paper = _paper(h, w, (0.86, 0.76, 0.62))
        ink = _hex("#8a3324")
        dark = _hex("#4a1c14")
    elif tone == "charcoal":
        paper = _paper(h, w, (0.91, 0.89, 0.83))
        ink = _hex("#141210")
        dark = ink
    else:
        paper = _paper(h, w, (0.94, 0.92, 0.87))
        ink = _hex("#2c2c30")
        dark = ink
    shade = np.clip(1.0 - gray, 0, 1)
    figure = _figure_mask(gray, image)
    hatch = np.zeros_like(gray)
    # Bracelet hatching follows the form; denser weaves enter the shadow.
    hatch += _hatch(gray, 5, "diag") * np.clip((shade - 0.14) / 0.5, 0, 1)
    hatch += _hatch(gray, 6, "anti") * np.clip((shade - 0.34) / 0.45, 0, 1)
    hatch += _hatch(gray, 4, "vert") * np.clip((shade - 0.54) / 0.35, 0, 1)
    hatch += _hatch(gray, 4, "horiz") * np.clip((shade - 0.72) / 0.26, 0, 1)
    hatch = np.clip(hatch, 0, 1) * (0.30 + 0.70 * shade)
    contour = np.clip(_edges(gray) * 3.6, 0, 1)
    mark = np.clip(hatch * 0.84 + contour, 0, 1) * figure
    if tone == "charcoal":
        mark = np.clip(mark + shade * 0.28 * figure, 0, 1)
    if tone == "sanguine":
        # Moistened chalk fuses toward a near-black dark in the deepest shadow.
        ink_field = ink * (1.0 - shade[..., None]) + dark * shade[..., None]
    else:
        ink_field = ink
    out = paper * (1.0 - mark[..., None]) + ink_field * mark[..., None]
    # Reserved paper lights, as in academic dessin.
    lights = np.clip((gray - 0.78) / 0.18, 0, 1) * figure
    out = out * (1.0 - 0.55 * lights[..., None]) + paper * (0.55 * lights[..., None])
    return np.clip(out, 0, 1)


def _kuwahara(image: np.ndarray, radius: int = 3) -> np.ndarray:
    h, w, _ = image.shape
    out = np.zeros_like(image)
    lum = _luma(image)
    step = 2 if min(h, w) > 400 else 1
    for y in range(0, h, step):
        y0, y1 = max(0, y - radius), min(h, y + radius + 1)
        for x in range(0, w, step):
            x0, x1 = max(0, x - radius), min(w, x + radius + 1)
            best = image[y, x]
            best_var = 1e9
            for ys, ye, xs, xe in ((y0, y + 1, x0, x + 1), (y0, y + 1, x, x1), (y, y1, x0, x + 1), (y, y1, x, x1)):
                patch = lum[ys:ye, xs:xe]
                var = float(patch.var()) if patch.size else 1e9
                if var < best_var:
                    best_var = var
                    best = image[ys:ye, xs:xe].mean(axis=(0, 1))
            out[y : y + step, x : x + step] = best
    return out


def _baroque(image: np.ndarray) -> np.ndarray:
    painted = _kuwahara(image, radius=4)
    gray = _luma(painted)
    # Caravaggio, Calling of Saint Matthew: most of the field stays in shadow.
    # Palette: bone black, lead white, vermilion, yellow ochre, red lake, umber.
    lit = np.clip((gray - 0.02) / 0.62, 0, 1)
    lit = np.where(gray > 0.045, np.maximum(lit, 0.42), lit)
    flesh = _ramp(
        np.clip(gray * 1.35 + 0.12, 0, 1),
        [(0.0, "#1a100c"), (0.18, "#3a2218"), (0.40, "#6e3a28"), (0.62, "#a85a3c"), (0.82, "#d4a078"), (1.0, "#f3e0c4")],
    )
    # Keep garment hue in the midtones so a dark shirt stays readable in the shadow.
    cool = np.clip((painted[..., 2] - painted[..., 0] + 0.01) * 6.0, 0, 1)
    cloth = painted * 0.78 + flesh * 0.22
    out = (painted * 0.58 + flesh * 0.42) * (1.0 - cool[..., None]) + cloth * cool[..., None]
    out = out * (0.46 + 0.54 * lit[..., None])
    yy, xx = np.mgrid[0 : gray.shape[0], 0 : gray.shape[1]]
    # Single source high and to one side; fill stays low, but the lit face remains readable.
    key = np.clip(1.15 - ((xx / gray.shape[1] - 0.58) ** 2 + (yy / gray.shape[0] - 0.32) ** 2) * 2.2, 0.34, 1.0)
    out *= key[..., None]
    # Linen tooth and sparse impasto only in the lights.
    canvas = 0.03 * np.sin(xx * 1.7) * np.sin(yy * 1.7)
    out += canvas[..., None] * lit[..., None]
    out[..., 0] = np.clip(out[..., 0] * 1.05, 0, 1)
    out[..., 2] = np.clip(out[..., 2] * 0.78, 0, 1)
    return np.clip(out, 0, 1)


def _byzantine_icon(image: np.ndarray) -> np.ndarray:
    gray = _luma(image)
    h, w = gray.shape
    figure = _figure_mask(gray, image)
    gold = _gold_leaf(h, w, gray)
    # Flesh is built dark to light: olive sankir, then yellow ochre, then ozhyvki.
    sankir = _ramp(
        gray,
        [(0.0, "#3a3424"), (0.28, "#5c5336"), (0.52, "#8a7044"), (0.74, "#c4a05a"), (0.90, "#e2c888"), (1.0, "#f4ead0")],
    )
    # Drapery stays linear. Hue of the source chooses ultramarine, vermilion, or ochre.
    blue = _ramp(gray, [(0.0, "#142044"), (0.45, "#243f7a"), (1.0, "#8aa0c8")])
    red = _ramp(gray, [(0.0, "#4a1414"), (0.45, "#8b2a28"), (1.0, "#d8a090")])
    ochre = _ramp(gray, [(0.0, "#5a4318"), (0.5, "#c4a05a"), (1.0, "#efe0b0")])
    warmth = np.clip((image[..., 0] - image[..., 2]) * 1.6, 0, 1)
    # Local color, not the lit value: a blue shirt stays ultramarine even when the key is warm.
    blue_w = np.clip((image[..., 2] - np.maximum(image[..., 0], image[..., 1]) + 0.02) * 8.0, 0, 1)
    red_w = np.clip((image[..., 0] - np.maximum(image[..., 1], image[..., 2]) - 0.01) * 5.0, 0, 1) * (1.0 - blue_w)
    cloth = blue * blue_w[..., None] + red * red_w[..., None] + ochre * (1.0 - np.clip(blue_w + red_w, 0, 1))[..., None]
    skin = np.clip(warmth * 1.3, 0, 1) * (1.0 - blue_w)
    body = sankir * skin[..., None] + cloth * (1.0 - skin[..., None])
    contour = np.clip(_edges(gray) * 4.4, 0, 1)
    # Tempera is hatched, not blended wet-in-wet.
    hatch = _hatch(gray, 6, "diag") * np.clip(1.0 - gray, 0, 1) * 0.28
    body = body * (1.0 - 0.62 * contour[..., None]) + _hex("#2a2118") * (0.62 * contour[..., None])
    body *= 1.0 - hatch[..., None]
    # Ozhyvki: drawn lights on the highest planes, not a blended highlight.
    life = np.clip((gray - 0.72) / 0.2, 0, 1) * figure
    body = body * (1.0 - 0.35 * life[..., None]) + _hex("#f4ead0") * (0.35 * life[..., None])
    # Chrysography: thin gold striations on the lit drapery.
    chryso = _hatch(gray, 9, "anti") * np.clip((gray - 0.45) / 0.4, 0, 1) * (1.0 - warmth) * figure
    body = body * (1.0 - 0.45 * chryso[..., None]) + _hex("#e6c65a") * (0.45 * chryso[..., None])
    out = _compose(body, gold, figure)
    return np.clip(out, 0, 1)


def _byzantine_mosaic(image: np.ndarray) -> np.ndarray:
    gray = _luma(image)
    h, w = gray.shape
    cell = 7 if min(h, w) > 360 else 5
    # Ravenna smalti: gold-leaf tesserae, cobalt, copper red, copper green, marble white.
    palette = np.stack(
        [
            _hex("#d4af37"),
            _hex("#f0d78c"),
            _hex("#c9a227"),
            _hex("#1c3f8a"),
            _hex("#2a5aa8"),
            _hex("#a83228"),
            _hex("#2f6b4f"),
            _hex("#efe6d2"),
            _hex("#2a2118"),
            _hex("#6a5840"),
            _hex("#c4a574"),
            _hex("#5a3a6a"),
        ]
    )
    icon = _byzantine_icon(image)
    figure = _figure_mask(gray, image)
    out = np.zeros_like(icon)
    grout = _hex("#cfc3ae")  # lime mortar, not black leading
    yy_shift = 0
    for y in range(0, h, cell):
        row = y // cell
        x0 = (cell // 2) if row % 2 else 0
        if x0:
            out[y : y + cell, :x0] = grout
        for x in range(x0, w, cell):
            patch = icon[y : y + cell, x : x + cell]
            if patch.size == 0:
                continue
            mean = patch.mean(axis=(0, 1))
            local = figure[y : y + cell, x : x + cell]
            if local.size and float(local.mean()) < 0.35:
                color = palette[0] if ((x // cell) + row) % 3 else palette[1]
            elif mean[2] > mean[0] + 0.04 and mean[2] > mean[1]:
                color = palette[3] if mean[2] < 0.42 else palette[4]
            else:
                # Gold tesserae stay on the ground. The figure keeps smalti, marble, and ochre.
                figure_palette = palette[3:]
                dist = np.linalg.norm(figure_palette - mean[None, :], axis=1)
                color = figure_palette[int(np.argmin(dist))]
            # Each tessera is set at a slight angle, so gold catches light unevenly.
            tilt = 0.88 + 0.18 * (((x // cell) * 3 + row * 5) % 5) / 4.0
            tile = np.clip(color * tilt, 0, 1)
            out[y : y + cell, x : x + cell] = tile
            out[y : min(h, y + cell), x] = grout
            out[y, x : min(w, x + cell)] = grout
        yy_shift = row
    del yy_shift
    return np.clip(out, 0, 1)


def _fresco(image: np.ndarray) -> np.ndarray:
    gray = _luma(image)
    h, w = gray.shape
    plaster = _plaster(h, w)
    # Buon fresco palette: lime white, sinopia, terre verte, yellow ochre, umber.
    # Azurite and lead white, used a secco at the Scrovegni, stay out of the wet plaster.
    verdaccio = _ramp(
        gray,
        [
            (0.0, "#3d4a38"),
            (0.20, "#5e6a4c"),
            (0.40, "#8a4a32"),
            (0.58, "#c4a05a"),
            (0.78, "#d9c7a4"),
            (1.0, "#efe6d4"),
        ],
    )
    figure = _figure_mask(gray, image)
    warmth = np.clip((image[..., 0] - image[..., 2]) * 1.5, 0, 1)
    # Cool drapery stays terre verte. Azurite is a secco pigment and is not laid into wet plaster.
    cool = np.clip((image[..., 2] - image[..., 0] + 0.01) * 8.0, 0, 1)
    earth = _ramp(gray, [(0.0, "#3d4a38"), (0.35, "#6d7a58"), (0.62, "#a24b32"), (0.82, "#c4a05a"), (1.0, "#efe6d4")])
    verte = _ramp(gray, [(0.0, "#2c382c"), (0.4, "#5e6a4c"), (0.75, "#8d9774"), (1.0, "#d5d2bc")])
    cloth = verte * cool[..., None] + earth * (1.0 - cool[..., None])
    flesh = verdaccio
    modeled = flesh * warmth[..., None] + cloth * (1.0 - warmth[..., None])
    modeled = modeled * 0.78 + image * 0.22
    # Sinopia underdrawing shows as a warm contour, not a modern ink line.
    contour = np.clip(_edges(gray) * 2.2, 0, 1)
    sinopia = _hex("#a24b32")
    modeled = modeled * (1.0 - 0.32 * contour[..., None]) + sinopia * (0.32 * contour[..., None])
    # Matte, chalky: pigment sits in the lime, so contrast stays moderate.
    painted = modeled * 0.86 + plaster * 0.14
    painted = np.clip((painted - 0.5) * 0.92 + 0.52, 0, 1)
    return _compose(painted, plaster, figure)


def _stained_glass(image: np.ndarray) -> np.ndarray:
    gray = _luma(image)
    h, w = gray.shape
    cell = 16 if min(h, w) > 360 else 10
    # Chartres pot-metal: cobalt, copper ruby, silver-stain yellow, iron green, manganese purple.
    glasses = np.stack(
        [
            _hex("#1a3f9a"),
            _hex("#0e2a72"),
            _hex("#9b1b2e"),
            _hex("#c43a2a"),
            _hex("#e0b43a"),
            _hex("#2f7a4a"),
            _hex("#d9c2a0"),
            _hex("#4a1f6b"),
            _hex("#f2e6c4"),
        ]
    )
    # Flesh is grisaille on pale glass, not a painted portrait.
    grisaille = _ramp(gray, [(0.0, "#2a2218"), (0.4, "#6a5844"), (0.75, "#c4b49a"), (1.0, "#efe4cc")])
    warmth = np.clip((image[..., 0] - image[..., 2]) * 1.4, 0, 1)
    mixed = image * 0.2 + grisaille * 0.8
    figure = _figure_mask(gray, image)
    out = np.zeros_like(mixed)
    lead = _hex("#141210")
    yy, xx = np.mgrid[0:h, 0:w]
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            patch = mixed[y : y + cell, x : x + cell]
            mean = patch.mean(axis=(0, 1))
            local_warm = float(warmth[y : y + cell, x : x + cell].mean()) if patch.size else 0.0
            local_figure = float(figure[y : y + cell, x : x + cell].mean()) if patch.size else 0.0
            source = image[y : y + cell, x : x + cell]
            local_cool = float((source[..., 2] - source[..., 0]).mean()) if source.size else 0.0
            if local_figure < 0.35:
                color = _hex("#1a3f9a") if ((x // cell) + (y // cell)) % 4 else _hex("#4a1f6b")
            elif local_warm > 0.22:
                color = grisaille[min(h - 1, y + cell // 2), min(w - 1, x + cell // 2)]
                # Silver stain turns hair and crowns yellow without a lead line.
                if float(gray[y : y + cell, x : x + cell].mean()) > 0.55:
                    color = np.clip(color * 0.55 + _hex("#e0b43a") * 0.45, 0, 1)
            elif local_cool > 0.02:
                color = _hex("#1a3f9a")
            elif mean[0] > mean[1] + 0.08 and mean[0] > mean[2] + 0.12:
                color = _hex("#9b1b2e")
            elif mean[0] > mean[2] + 0.04:
                color = _hex("#e0b43a")
            elif mean[1] > mean[0] + 0.02:
                color = _hex("#2f7a4a")
            else:
                dist = np.linalg.norm(glasses - mean[None, :], axis=1)
                color = glasses[int(np.argmin(dist))]
            jewel = np.clip(color * 1.14 + 0.03, 0, 1)
            out[y : y + cell, x : x + cell] = jewel
    # H-section lead cames, plus vitreous trace lines on the drawing.
    lead_mask = ((xx % cell) < 2) | ((yy % cell) < 2)
    contour = _edges(gray) > 0.09
    out[lead_mask] = lead
    out[contour] = out[contour] * 0.18 + lead * 0.82
    # Transmitted light: dark surround, jewel core.
    glow = 0.10 + 0.16 * gray
    out = np.clip(out * (0.72 + glow[..., None]), 0, 1)
    return out


def _sfumato(image: np.ndarray) -> np.ndarray:
    soft = image.copy()
    for _ in range(5):
        soft[1:-1, 1:-1] = (
            soft[1:-1, 1:-1] * 0.34
            + soft[:-2, 1:-1] * 0.165
            + soft[2:, 1:-1] * 0.165
            + soft[1:-1, :-2] * 0.165
            + soft[1:-1, 2:] * 0.165
        )
    gray = _luma(soft)
    # Leonardo: umber, warm flesh, muted ultramarine, transitions without a contour.
    warm = _ramp(gray, [(0.0, "#2a2118"), (0.32, "#5c4636"), (0.62, "#a88868"), (1.0, "#e4d2b6")])
    out = soft * 0.40 + warm * 0.60
    out[..., 2] *= 0.88
    out = np.clip((out - 0.5) * 0.82 + 0.5, 0, 1)
    return out


def _ukiyoe(image: np.ndarray) -> np.ndarray:
    h, w, _ = image.shape
    gray = _luma(image)
    # Nishiki-e: sumi keyblock, ai, beni, orpiment, flat mineral bands, no cast shadow.
    mineral = _ramp(
        gray,
        [(0.0, "#1a1614"), (0.18, "#1f4e79"), (0.40, "#c45c6a"), (0.62, "#d8b15a"), (0.82, "#e7d3a1"), (1.0, "#f3ead4")],
    )
    bands = np.floor(mineral * 6.0) / 6.0
    # Bokashi: a vertical wash inside each printed band, as Hiroshige graded a sky.
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    bands = np.clip(bands * (0.92 + 0.10 * yy[..., None]), 0, 1)
    ink = np.clip(_edges(gray) * 4.6, 0, 1)
    washi = _washi(h, w)
    figure = _figure_mask(gray, image)
    printed = bands * 0.86 + washi * 0.14
    printed = printed * (1.0 - ink[..., None]) + _hex("#1a1614") * ink[..., None]
    return np.clip(_compose(printed, washi, figure), 0, 1)


def _impressionism(image: np.ndarray) -> np.ndarray:
    h, w, _ = image.shape
    out = image.copy()
    rng = np.random.default_rng(3)
    for y in range(0, h, 3):
        for x in range(0, w, 5):
            jx = int(np.clip(x + rng.integers(-2, 3), 0, w - 1))
            jy = int(np.clip(y + rng.integers(-1, 2), 0, h - 1))
            stroke = image[jy, jx].copy()
            # Broken color, high key, violet shadows, no earth black.
            stroke = np.clip(stroke * 1.10 + 0.035, 0, 1)
            if float(stroke.mean()) < 0.40:
                stroke = np.clip(stroke * 0.62 + np.array([0.30, 0.22, 0.46], dtype=np.float32) * 0.38, 0, 1)
            elif float(stroke[0]) > float(stroke[2]):
                stroke = np.clip(stroke + np.array([0.04, 0.01, -0.02], dtype=np.float32), 0, 1)
            out[y : y + 3, x : x + 5] = stroke
    yy, xx = np.mgrid[0:h, 0:w]
    linen = 0.022 * np.sin(xx * 1.4) * np.sin(yy * 1.4)
    out += linen[..., None]
    return np.clip(out, 0, 1)


def _pointillism(image: np.ndarray) -> np.ndarray:
    h, w, _ = image.shape
    paper = _paper(h, w, (0.95, 0.93, 0.88), laid=False, fiber=0.015)
    yy, xx = np.mgrid[0:h, 0:w]
    # Seurat: the canvas is covered. Local color and its complement sit in neighbouring touches.
    complement = np.clip(1.0 - image, 0, 1)
    cell = 3
    touch = ((xx // cell) + (yy // cell)) % 2 == 0
    mixed = np.where(touch[..., None], np.clip(image * 1.04, 0, 1), np.clip(image * 0.55 + complement * 0.45, 0, 1))
    gap = ((xx % cell) == cell - 1) | ((yy % cell) == cell - 1)
    out = mixed * 0.94 + paper * 0.06
    out[gap] = out[gap] * 0.78 + paper[gap] * 0.22
    return np.clip(out, 0, 1)


def _watercolor(image: np.ndarray) -> np.ndarray:
    blur = image.copy()
    for _ in range(3):
        blur[1:-1, 1:-1] = (
            blur[1:-1, 1:-1] * 0.4
            + blur[:-2, 1:-1] * 0.15
            + blur[2:, 1:-1] * 0.15
            + blur[1:-1, :-2] * 0.15
            + blur[1:-1, 2:] * 0.15
        )
    gray = _luma(blur)
    wash = blur * 0.58 + gray[..., None] * 0.14 + 0.14
    edge = _edges(gray)
    # Pigment blooms at the drying edge; paper white stays reserved.
    wash[1:-1, 1:-1] *= 1.0 - np.clip(edge[1:-1, 1:-1] * 1.7, 0, 0.34)[..., None]
    paper = _paper(image.shape[0], image.shape[1], (0.97, 0.96, 0.93), laid=False, fiber=0.028)
    granulation = 0.03 * np.sin(np.mgrid[0 : image.shape[0], 0 : image.shape[1]][0] * 0.7)
    lights = np.clip((gray - 0.8) / 0.16, 0, 1)
    mixed = wash * 0.80 + paper * 0.20 + granulation[..., None]
    mixed = mixed * (1.0 - 0.45 * lights[..., None]) + paper * (0.45 * lights[..., None])
    figure = _figure_mask(gray, image)
    # Cold-press paper stays the ground; the studio wall is not a watercolor wash.
    return np.clip(_compose(mixed, paper, figure), 0, 1)


def _illustration(image: np.ndarray) -> np.ndarray:
    gray = _luma(image)
    figure = _figure_mask(gray, image)
    levels = 4
    cel = np.floor(image * levels) / max(levels - 1, 1)
    ink = _edges(gray) > 0.10
    cel[ink] *= 0.10
    ground = np.zeros_like(image)
    ground[..., 0] = 0.96
    ground[..., 1] = 0.95
    ground[..., 2] = 0.93
    return np.clip(_compose(cel, ground, figure), 0, 1)


def _read_png(path: Path) -> np.ndarray:
    try:
        from PIL import Image

        return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0
    except Exception:
        pass
    import struct
    import zlib

    data = path.read_bytes()
    offset = 8
    width = height = 0
    color = 2
    raw = b""
    while offset < len(data):
        length = int.from_bytes(data[offset : offset + 4], "big")
        tag = data[offset + 4 : offset + 8]
        chunk = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if tag == b"IHDR":
            width, height, bit, color, *_ = struct.unpack(">IIBBBBB", chunk)
        elif tag == b"IDAT":
            raw += chunk
        elif tag == b"IEND":
            break
    recon = zlib.decompress(raw)
    channels = 4 if color == 6 else 3
    stride = width * channels
    rows = []
    prev = np.zeros(stride, dtype=np.uint8)
    cursor = 0
    for _ in range(height):
        filt = recon[cursor]
        scan = np.frombuffer(recon[cursor + 1 : cursor + 1 + stride], dtype=np.uint8).copy()
        cursor += 1 + stride
        if filt == 1:
            for i in range(stride):
                left = int(scan[i - channels]) if i >= channels else 0
                scan[i] = (int(scan[i]) + left) & 255
        elif filt == 2:
            scan = (scan.astype(np.uint16) + prev.astype(np.uint16)).astype(np.uint8)
        elif filt == 3:
            for i in range(stride):
                left = int(scan[i - channels]) if i >= channels else 0
                scan[i] = (int(scan[i]) + ((left + int(prev[i])) // 2)) & 255
        elif filt == 4:
            for i in range(stride):
                a = int(scan[i - channels]) if i >= channels else 0
                b = int(prev[i])
                c = int(prev[i - channels]) if i >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                scan[i] = (int(scan[i]) + pr) & 255
        rows.append(scan)
        prev = scan
    image = np.stack(rows).reshape(height, width, channels)[:, :, :3]
    return image.astype(np.float32) / 255.0


def _write_png(path: Path, image: np.ndarray) -> None:
    rgb = np.clip(image * 255.0, 0, 255).astype(np.uint8)
    try:
        from PIL import Image

        Image.fromarray(rgb, mode="RGB").save(path)
        return
    except Exception:
        pass
    import struct
    import zlib

    height, width, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(height))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
