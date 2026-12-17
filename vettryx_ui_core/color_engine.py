"""Motor matemático de cores e matriz tonal estilo Office da VETTRYX Tech."""

from __future__ import annotations

import colorsys
import re
from typing import Any

HEX_COLOR_RE = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

# Paleta oficial VETTRYX Tech (ordem semântica: primary, accent, secondary, surface, muted)
DEFAULT_VETTRYX_PALETTE: list[str] = [
    "#023047",  # 1. Primary (Deep Blue)
    "#39E74F",  # 2. Accent (Neon Green)
    "#00C2FF",  # 3. Secondary (Cyan)
    "#F0F8FF",  # 4. Surface (Ice White)
    "#64748B",  # 5. Muted (Slate)
]

MIN_PALETTE_COLORS = 1
MAX_PALETTE_COLORS = 20

SEMANTIC_SLOT_LABELS: tuple[str, ...] = (
    "Primária",
    "Destaque",
    "Secundária",
    "Superfície",
    "Neutra / Muted",
)

# 5 variações tonais padrão estilo Microsoft Office
STANDARD_VARIATIONS: tuple[tuple[str, str, float], ...] = (
    ("Mais claro 80%", "tint", 0.80),
    ("Mais claro 60%", "tint", 0.60),
    ("Mais claro 40%", "tint", 0.40),
    ("Mais escuro 25%", "shade", 0.25),
    ("Mais escuro 50%", "shade", 0.50),
)

# Tratamento especial para branco puro (#FFFFFF): 5 tons progressivamente mais escuros
PURE_WHITE_VARIATIONS: tuple[tuple[str, float], ...] = (
    ("Mais escuro 5%", 0.05),
    ("Mais escuro 15%", 0.15),
    ("Mais escuro 25%", 0.25),
    ("Mais escuro 35%", 0.35),
    ("Mais escuro 50%", 0.50),
)

# Tratamento especial para preto puro (#000000): 5 tons progressivamente mais claros
PURE_BLACK_VARIATIONS: tuple[tuple[str, float], ...] = (
    ("Mais claro 50%", 0.50),
    ("Mais claro 35%", 0.35),
    ("Mais claro 25%", 0.25),
    ("Mais claro 15%", 0.15),
    ("Mais claro 5%", 0.05),
)

PRESET_PALETTES: dict[str, dict[str, Any]] = {
    "vettryx": {
        "label": "VETTRYX Oficial",
        "palette": list(DEFAULT_VETTRYX_PALETTE),
    },
    "ocean": {
        "label": "Oceano Corporativo",
        "palette": ["#0F3D5E", "#14B8A6", "#0284C7", "#F1F5F9", "#475569"],
    },
    "emerald": {
        "label": "Esmeralda Tech",
        "palette": ["#064E3B", "#34D399", "#10B981", "#F3F4F6", "#4B5563"],
    },
    "crimson": {
        "label": "Rubi Executivo",
        "palette": ["#7F1D1D", "#F59E0B", "#E11D48", "#F5F5F4", "#57534E"],
    },
}


def is_valid_hex(value: Any) -> bool:
    """Retorna True se o valor representar uma cor hexadecimal válida (#RGB ou #RRGGBB)."""
    if not isinstance(value, str):
        return False
    return bool(HEX_COLOR_RE.match(value.strip()))


def normalize_hex(value: str) -> str:
    """Valida e normaliza uma cor hexadecimal para o formato '#RRGGBB' em maiúsculas."""
    if not isinstance(value, str):
        raise ValueError(f"Cor inválida: esperado str, recebido {type(value).__name__}.")
    raw = value.strip()
    if not HEX_COLOR_RE.match(raw):
        raise ValueError(f"Cor hexadecimal inválida: '{value}'.")
    digits = raw.lstrip("#")
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return f"#{digits.upper()}"


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Converte '#RRGGBB' para tupla (R, G, B) no intervalo 0..255."""
    normalized = normalize_hex(hex_color)
    return (
        int(normalized[1:3], 16),
        int(normalized[3:5], 16),
        int(normalized[5:7], 16),
    )


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """Converte inteiros R, G, B (0..255) para '#RRGGBB'."""
    clamped = [max(0, min(255, int(round(c)))) for c in (r, g, b)]
    return f"#{clamped[0]:02X}{clamped[1]:02X}{clamped[2]:02X}"


def hex_to_hsl(hex_color: str) -> tuple[float, float, float]:
    """Converte '#RRGGBB' para (H [0..360], S [0..1], L [0..1])."""
    r, g, b = hex_to_rgb(hex_color)
    h, lightness, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    return (h * 360.0, s, lightness)


def hsl_to_hex(h: float, s: float, lightness: float) -> str:
    """Converte (H [0..360], S [0..1], L [0..1]) para '#RRGGBB'."""
    h_norm = (h % 360.0) / 360.0
    s_norm = max(0.0, min(1.0, s))
    l_norm = max(0.0, min(1.0, lightness))
    r, g, b = colorsys.hls_to_rgb(h_norm, l_norm, s_norm)
    return rgb_to_hex(round(r * 255), round(g * 255), round(b * 255))


def mix_colors(color_a: str, color_b: str, weight: float = 0.5) -> str:
    """Mistura linearmente duas cores hexadecimais (weight=0 -> color_a, weight=1 -> color_b)."""
    w = max(0.0, min(1.0, float(weight)))
    ra, ga, ba = hex_to_rgb(color_a)
    rb, gb, bb = hex_to_rgb(color_b)
    return rgb_to_hex(
        round(ra + (rb - ra) * w),
        round(ga + (gb - ga) * w),
        round(ba + (bb - ba) * w),
    )


def tint(hex_color: str, factor: float) -> str:
    """Clareia uma cor misturando-a com branco (#FFFFFF)."""
    return mix_colors(hex_color, "#FFFFFF", factor)


def shade(hex_color: str, factor: float) -> str:
    """Escurece uma cor misturando-a com preto (#000000)."""
    return mix_colors(hex_color, "#000000", factor)


def _linearize_channel(channel_8bit: int) -> float:
    srgb = channel_8bit / 255.0
    if srgb <= 0.03928:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    """Calcula a luminância relativa WCAG 2.1 no intervalo [0.0, 1.0]."""
    r, g, b = hex_to_rgb(hex_color)
    return (
        0.2126 * _linearize_channel(r)
        + 0.7152 * _linearize_channel(g)
        + 0.0722 * _linearize_channel(b)
    )


def contrast_ratio(color_a: str, color_b: str) -> float:
    """Calcula a razão de contraste WCAG 2.1 entre duas cores (1.0 a 21.0)."""
    lum_a = relative_luminance(color_a)
    lum_b = relative_luminance(color_b)
    lighter = max(lum_a, lum_b)
    darker = min(lum_a, lum_b)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def pick_contrasting_fg(bg_hex: str) -> str:
    """Seleciona primeiro plano de alto contraste (#023047 ou #F8FAFC) via luminância WCAG."""
    if relative_luminance(bg_hex) > 0.30:
        return "#023047"
    return "#F8FAFC"


def best_text_color(bg_hex: str, light: str = "#F8FAFC", dark: str = "#023047") -> str:
    """Retorna a cor de texto (clara ou escura) com maior contraste WCAG sobre bg_hex."""
    if light == "#F8FAFC" and dark == "#023047":
        return pick_contrasting_fg(bg_hex)
    light_norm = normalize_hex(light)
    dark_norm = normalize_hex(dark)
    if contrast_ratio(bg_hex, light_norm) >= contrast_ratio(bg_hex, dark_norm):
        return light_norm
    return dark_norm


def adapt_for_dark_mode(
    hex_color: str,
    min_lightness: float = 0.56,
    min_luminance: float = 0.34,
) -> str:
    """Ajusta uma cor escura para manter legibilidade WCAG em superfícies Dark Mode."""
    h, s, lightness = hex_to_hsl(hex_color)
    boosted_s = min(1.0, max(s, 0.35))
    target_l = max(lightness, min_lightness)
    candidate = hsl_to_hex(h, boosted_s, target_l)
    while relative_luminance(candidate) < min_luminance and target_l < 0.90:
        target_l = min(0.90, target_l + 0.04)
        candidate = hsl_to_hex(h, boosted_s, target_l)
    return candidate


def generate_office_variations(hex_color: str) -> list[dict[str, Any]]:
    """Gera 5 variações tonais estilo Office para uma cor, tratando branco e preto puros."""
    base = normalize_hex(hex_color)
    variations: list[dict[str, Any]] = []

    if base == "#FFFFFF":
        for level, (label, factor) in enumerate(PURE_WHITE_VARIATIONS, start=1):
            swatch = shade(base, factor)
            variations.append(
                {
                    "level": level,
                    "label": label,
                    "hex": swatch,
                    "contrast_text": best_text_color(swatch),
                }
            )
        return variations

    if base == "#000000":
        for level, (label, factor) in enumerate(PURE_BLACK_VARIATIONS, start=1):
            swatch = tint(base, factor)
            variations.append(
                {
                    "level": level,
                    "label": label,
                    "hex": swatch,
                    "contrast_text": best_text_color(swatch),
                }
            )
        return variations

    for level, (label, op, factor) in enumerate(STANDARD_VARIATIONS, start=1):
        swatch = tint(base, factor) if op == "tint" else shade(base, factor)
        variations.append(
            {
                "level": level,
                "label": label,
                "hex": swatch,
                "contrast_text": best_text_color(swatch),
            }
        )
    return variations


ROLES = ("primary", "accent", "secondary", "surface", "muted")
LEVELS = ("100", "200", "300", "500", "700")


def palette_items(raw, *, strict=False):
    """Conserva IDs salvos e identifica cores legadas pelo HEX, inclusive duplicatas."""
    if isinstance(raw, dict):
        raw = [raw[k] for k in dict.fromkeys((*ROLES, *raw)) if k in raw]
    if not isinstance(raw, (list, tuple)):
        raw = []
    if strict and not MIN_PALETTE_COLORS <= len(raw) <= MAX_PALETTE_COLORS:
        raise ValueError("Informe entre 1 e 20 cores.")
    items = []
    ids = set()
    for index, value in enumerate(raw, 1):
        item = value if isinstance(value, dict) else {"hex": value}
        color = item.get("hex") or item.get("base") or item.get("color")
        if not is_valid_hex(color):
            if strict:
                raise ValueError(f"Cor inválida na posição {index}.")
            continue
        color = normalize_hex(color)
        key = item.get("id")
        name = item.get("name", "")
        if not isinstance(name, str) or len(name) > 80:
            if strict:
                raise ValueError("Nome de cor inválido.")
            name = ""
        if not isinstance(key, str) or not key.strip() or len(key) > 100 or key in ids:
            if strict and "id" in item:
                raise ValueError("Identificador de cor inválido ou repetido.")
            key = f"c-{color[1:]}"
            while key in ids:
                key += "-"
        ids.add(key)
        items.append({"id": key, "name": name.strip() or f"Cor {index}", "hex": color})
        if len(items) == MAX_PALETTE_COLORS:
            break
    return items or palette_items(DEFAULT_VETTRYX_PALETTE)


def sanitize_palette(raw_palette):
    return [item["hex"] for item in palette_items(raw_palette)]


def _preset_roles(palette):
    items = palette_items(palette)
    return {
        "primary": {"color_id": items[0]["id"], "level": "base"},
        "accent": {"color_id": items[1]["id"], "level": "base"},
        "secondary": {"color_id": items[2]["id"], "level": "700"},
        "surface": "default",
        "muted": "default",
    }


for _preset in PRESET_PALETTES.values():
    _preset["role_map"] = _preset_roles(_preset["palette"])


def validate_role_map(mapping):
    if not isinstance(mapping, dict) or not mapping.keys() <= set(ROLES):
        raise ValueError("Mapeamento de papéis inválido.")
    for ref in mapping.values():
        if ref == "default":
            continue
        if (
            not isinstance(ref, dict)
            or not ref.keys() <= {"level", "color_id"}
            or not isinstance(ref.get("color_id"), str)
            or not 1 <= len(ref["color_id"].strip()) <= 100
            or ref.get("level", "base") not in ("base", *LEVELS)
        ):
            raise ValueError("Referência de cor ou tom inválida.")
    return mapping


def build_theme_tokens(palette=None, role_map=None) -> dict[str, Any]:
    items = palette_items(palette)
    colors = [item["hex"] for item in items]
    by_id = {item["id"]: item["hex"] for item in items}
    resolved = dict(zip(ROLES, DEFAULT_VETTRYX_PALETTE, strict=True))
    mapped = set()
    if not role_map:
        resolved.update(zip(ROLES[:3], colors[:3], strict=False))
        if len(colors) < 3:
            resolved["secondary"] = tint(colors[0], 0.25)
    elif isinstance(role_map, dict):
        for role in ROLES:
            ref = role_map.get(role)
            if not isinstance(ref, dict) or not isinstance(ref.get("color_id"), str):
                continue
            color = by_id.get(ref["color_id"])
            level = ref.get("level", "base")
            if color and level in ("base", *LEVELS):
                if level != "base":
                    color = generate_office_variations(color)[LEVELS.index(level)]["hex"]
                resolved[role] = color
                mapped.add(role)
    primary, accent, secondary, surface, muted = (resolved[key] for key in ROLES)
    dark_surface = surface if "surface" in mapped else "#0A1014"
    dark_muted = muted if "muted" in mapped else "#94A3B8"

    primary_fg = pick_contrasting_fg(primary)
    accent_fg = pick_contrasting_fg(accent)
    secondary_fg = pick_contrasting_fg(secondary)
    surface_fg = pick_contrasting_fg(surface)
    muted_fg = pick_contrasting_fg(muted)

    matrix: list[dict[str, Any]] = []
    light_vars: dict[str, str] = {
        "--brand-primary": primary,
        "--brand-primary-fg": primary_fg,
        "--brand-accent": accent,
        "--brand-accent-fg": accent_fg,
        "--brand-secondary": secondary,
        "--brand-secondary-fg": secondary_fg,
        "--brand-surface": surface,
        "--brand-surface-fg": surface_fg,
        "--brand-muted": muted,
        "--brand-muted-fg": muted_fg,
        # Aliases --cli-* para retrocompatibilidade com tokens.css
        "--cli-primary": primary,
        "--cli-primary-hover": shade(primary, 0.18),
        "--cli-primary-contrast": primary_fg,
        "--cli-secondary": secondary,
        "--cli-secondary-contrast": secondary_fg,
        "--cli-accent": accent,
        "--cli-accent-contrast": accent_fg,
        "--cli-neutral": muted,
        "--cli-bg-body": surface,
        "--cli-bg-card": "#FFFFFF",
        "--cli-bg-header": "#FFFFFF",
        "--cli-bg-sidebar": primary,
        "--cli-sidebar-text": primary_fg,
        "--cli-text-main": shade(primary, 0.45) if relative_luminance(primary) > 0.2 else primary,
        "--cli-text-muted": muted,
        "--cli-border-soft": tint(muted, 0.65),
    }

    utility_classes: list[str] = []

    for idx, base_hex in enumerate(colors, start=1):
        variations = generate_office_variations(base_hex)
        base_contrast = pick_contrasting_fg(base_hex)
        label = items[idx - 1]["name"]

        light_vars[f"--brand-color-{idx}"] = base_hex
        light_vars[f"--brand-color-{idx}-fg"] = base_contrast
        utility_classes.append(
            f".bg-brand-c{idx} "
            f"{{ background-color: var(--brand-color-{idx}); "
            f"color: var(--brand-color-{idx}-fg); }}"
        )

        tonal_level_map = {1: "100", 2: "200", 3: "300", 4: "500", 5: "700"}
        for var_item in variations:
            level = var_item["level"]
            tonal_level = tonal_level_map[level]
            var_fg = pick_contrasting_fg(var_item["hex"])
            light_vars[f"--brand-color-{idx}-{level}"] = var_item["hex"]
            light_vars[f"--brand-color-{idx}-{level}-fg"] = var_fg
            light_vars[f"--brand-color-{idx}-{tonal_level}"] = var_item["hex"]
            light_vars[f"--brand-color-{idx}-{tonal_level}-fg"] = var_fg
            utility_classes.append(
                f".bg-brand-c{idx}-v{level} "
                f"{{ background-color: var(--brand-color-{idx}-{level}); "
                f"color: var(--brand-color-{idx}-{level}-fg); }}"
            )

        matrix.append(
            {
                "index": idx,
                "id": items[idx - 1]["id"],
                "label": label,
                "base": base_hex,
                "contrast_text": base_contrast,
                "bg_class": f"bg-brand-c{idx}",
                "variations": [
                    {
                        **v,
                        "bg_class": f"bg-brand-c{idx}-v{v['level']}",
                    }
                    for v in variations
                ],
            }
        )

    dark_primary = adapt_for_dark_mode(secondary, min_lightness=0.65)
    dark_secondary = adapt_for_dark_mode(primary, min_lightness=0.55)
    dark_accent = adapt_for_dark_mode(accent, min_lightness=0.55)

    # Mapeamentos não trocam primária e secundária no modo escuro.
    if role_map:
        dark_primary = adapt_for_dark_mode(primary, min_lightness=0.55)
        dark_secondary = adapt_for_dark_mode(secondary, min_lightness=0.55)

    dark_primary_fg = pick_contrasting_fg(dark_primary)
    dark_accent_fg = pick_contrasting_fg(dark_accent)
    dark_secondary_fg = pick_contrasting_fg(dark_secondary)

    dark_vars: dict[str, str] = {
        "--brand-primary": dark_primary,
        "--brand-primary-fg": dark_primary_fg,
        "--brand-accent": dark_accent,
        "--brand-accent-fg": dark_accent_fg,
        "--brand-secondary": dark_secondary,
        "--brand-secondary-fg": dark_secondary_fg,
        "--brand-surface": dark_surface,
        "--brand-surface-fg": pick_contrasting_fg(dark_surface),
        "--brand-muted": dark_muted,
        "--brand-muted-fg": pick_contrasting_fg(dark_muted),
        "--cli-dark-primary": dark_primary,
        "--cli-dark-primary-contrast": dark_primary_fg,
        "--cli-dark-secondary": dark_secondary,
        "--cli-dark-accent": dark_accent,
        "--cli-dark-bg-body": dark_surface,
        "--cli-dark-bg-card": "#15202B",
        "--cli-dark-bg-header": "#15202B",
        "--cli-dark-bg-sidebar": "#111A22",
        "--cli-dark-sidebar-text": "#E4E7EB",
        "--cli-dark-text-main": "#E4E7EB",
        "--cli-dark-text-muted": dark_muted,
        "--cli-dark-border-soft": shade(muted, 0.55) if "muted" in mapped else "#2C3E50",
    }

    return {
        "colors": colors,
        "semantic": {
            "primary": primary,
            "accent": accent,
            "secondary": secondary,
            "surface": surface,
            "muted": muted,
        },
        "matrix": matrix,
        "light_vars": light_vars,
        "dark_vars": dark_vars,
        "utility_classes": utility_classes,
    }


def audit_palette_wcag(
    palette: list[Any] | dict[str, Any] | None = None,
    role_map=None,
) -> dict[str, Any]:
    """Audita tokens semânticos da paleta segundo os critérios WCAG 2.2 AA (4.5:1 e 3.0:1)."""
    tokens = build_theme_tokens(palette, role_map)
    light = tokens["light_vars"]
    dark = tokens["dark_vars"]

    specs: list[tuple[str, str, str, str, float]] = [
        (
            "light_text_on_card",
            "Texto principal sobre card (Claro)",
            light["--cli-text-main"],
            light["--cli-bg-card"],
            4.5,
        ),
        (
            "light_text_on_surface",
            "Texto principal sobre superfície (Claro)",
            light["--cli-text-main"],
            light["--cli-bg-body"],
            4.5,
        ),
        (
            "light_muted_on_card",
            "Texto secundário sobre card (Claro)",
            light["--cli-text-muted"],
            light["--cli-bg-card"],
            4.5,
        ),
        (
            "light_primary_button",
            "Texto de contraste sobre cor primária (Claro)",
            light["--cli-primary-contrast"],
            light["--brand-primary"],
            4.5,
        ),
        (
            "light_sidebar_text",
            "Texto sobre fundo da sidebar (Claro)",
            light["--cli-sidebar-text"],
            light["--cli-bg-sidebar"],
            4.5,
        ),
        (
            "light_primary_ui_component",
            "Componente UI primário sobre card (Claro)",
            light["--brand-primary"],
            light["--cli-bg-card"],
            3.0,
        ),
        (
            "dark_text_on_card",
            "Texto principal sobre card (Escuro)",
            dark["--cli-dark-text-main"],
            dark["--cli-dark-bg-card"],
            4.5,
        ),
        (
            "dark_text_on_surface",
            "Texto principal sobre superfície (Escuro)",
            dark["--cli-dark-text-main"],
            dark["--cli-dark-bg-body"],
            4.5,
        ),
        (
            "dark_muted_on_card",
            "Texto secundário sobre card (Escuro)",
            dark["--cli-dark-text-muted"],
            dark["--cli-dark-bg-card"],
            4.5,
        ),
        (
            "dark_primary_button",
            "Texto de contraste sobre cor primária (Escuro)",
            dark["--cli-dark-primary-contrast"],
            dark["--cli-dark-primary"],
            4.5,
        ),
        (
            "dark_primary_ui_component",
            "Componente UI primário sobre card (Escuro)",
            dark["--cli-dark-primary"],
            dark["--cli-dark-bg-card"],
            3.0,
        ),
    ]

    for mode, title, variables in (("light", "Claro", light), ("dark", "Escuro", dark)):
        specs.append(
            (
                f"{mode}_primary_surface",
                f"Primária sobre superfície ({title})",
                variables["--brand-primary"],
                variables["--brand-surface"],
                3.0,
            )
        )

        for role, label in (("secondary", "Link"), ("accent", "Destaque")):
            if not isinstance(role_map, dict) or not isinstance(role_map.get(role), dict):
                continue
            color = variables[f"--brand-{role}"]
            if role == "secondary":
                specs.append(
                    (
                        f"{mode}_link_surface",
                        f"{label} sobre superfície ({title})",
                        color,
                        variables["--brand-surface"],
                        4.5,
                    )
                )
            else:
                specs.append(
                    (
                        f"{mode}_accent_text",
                        f"Texto sobre {label} ({title})",
                        variables["--brand-accent-fg"],
                        color,
                        4.5,
                    )
                )
        if isinstance(role_map, dict) and any(
            isinstance(role_map.get(key), dict) for key in ("muted", "surface")
        ):
            specs.append(
                (
                    f"{mode}_muted_surface",
                    f"Texto secundário sobre superfície ({title})",
                    variables["--brand-muted"],
                    variables["--brand-surface"],
                    4.5,
                )
            )

    checks: list[dict[str, Any]] = []
    warnings: list[str] = []

    for key, label, fg_hex, bg_hex, min_ratio in specs:
        ratio = contrast_ratio(fg_hex, bg_hex)
        ok = ratio >= min_ratio
        checks.append(
            {
                "key": key,
                "label": label,
                "fg": fg_hex,
                "bg": bg_hex,
                "ratio": ratio,
                "min_ratio": min_ratio,
                "passed": ok,
            }
        )
        if not ok:
            warnings.append(
                f"{label}: contraste {ratio:.2f}:1 abaixo do mínimo "
                f"WCAG 2.2 AA ({min_ratio:.1f}:1)."
            )

    return {
        "passed": len(warnings) == 0,
        "standard": "WCAG 2.2 AA",
        "checks": checks,
        "warnings": warnings,
    }


def render_theme_css(palette=None, role_map=None) -> str:
    """Renderiza :root, [data-theme='dark'] e classes .bg-brand-c* para /theme.css."""
    tokens = build_theme_tokens(palette, role_map)
    light_lines = [f"    {k}: {v};" for k, v in tokens["light_vars"].items()]
    dark_lines = [f"    {k}: {v};" for k, v in tokens["dark_vars"].items()]
    utility_lines = tokens["utility_classes"]

    return (
        "/* VETTRYX UI Core — Dynamic White-Label Theme */\n"
        ":root {\n"
        + "\n".join(light_lines)
        + "\n}\n\n"
        + '[data-theme="dark"] {\n'
        + "\n".join(dark_lines)
        + "\n}\n\n"
        + "/* Classes utilitárias anti-inline da matriz de cores */\n"
        + "\n".join(utility_lines)
        + "\n"
    )
