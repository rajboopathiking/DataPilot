"""PyDataUI 2.24.0 Kyoto Matcha theme tokens and CSS refinements."""

from __future__ import annotations

from pydataui.styling.theme import CURATED_THEMES

_MATCHA_PRESET = CURATED_THEMES["matcha"]

MATCHA_ACCENTS: dict[str, str] = {
    "primary": _MATCHA_PRESET["primary"],          # #3D6E4C Ceremonial Matcha
    "primary_hover": _MATCHA_PRESET["primary_hover"],  # #2E583B
    "sage": _MATCHA_PRESET["accent"],              # #859D6A Bamboo Sage
    "amber": "#B87D2F",
    "rose": "#B84A39",
    "light_bg": _MATCHA_PRESET["light_bg"],        # #F6F8F3 Washi Rice Paper
    "dark_bg": _MATCHA_PRESET["dark_bg"],          # #121914 Deep Matcha Forest
}

MATCHA_CUSTOM_CSS = """
/* Kyoto Matcha refinement rules on top of PyDataUI's built-in 'matcha' theme */
.pdu-dx-shell .pdu-btn {
    border-radius: var(--radius, 0.75rem);
    font-weight: 600;
    transition: background-color 0.16s ease, border-color 0.16s ease, opacity 0.16s ease;
}

.pdu-dx-shell .pdu-btn-primary,
.pdu-dx-shell button.bg-primary,
.pdu-dx-shell a.bg-primary {
    background-color: var(--pdu-color-primary, #3D6E4C) !important;
    color: #FFFFFF !important;
    border: 1px solid transparent !important;
    box-shadow: 0 2px 8px -2px rgba(61, 110, 76, 0.25);
}

.pdu-dx-shell .pdu-btn-primary:hover:not(:disabled),
.pdu-dx-shell button.bg-primary:hover:not(:disabled),
.pdu-dx-shell a.bg-primary:hover {
    background-color: var(--pdu-color-primary-hover, #2E583B) !important;
    color: #FFFFFF !important;
}

.pdu-dx-shell .pdu-btn-secondary,
.pdu-dx-shell .pdu-btn-outline {
    background-color: var(--pdu-color-bg-secondary) !important;
    color: var(--pdu-color-text) !important;
    border: 1px solid var(--pdu-color-border) !important;
}

.pdu-dx-shell .pdu-btn-secondary:hover:not(:disabled),
.pdu-dx-shell .pdu-btn-outline:hover:not(:disabled) {
    background-color: var(--pdu-color-border) !important;
}

.pdu-dx-shell .pdu-btn-full {
    width: 100% !important;
}

.pdu-dx-shell .pdu-input,
.pdu-dx-shell input[type="text"],
.pdu-dx-shell input[type="password"],
.pdu-dx-shell input[type="search"],
.pdu-dx-shell input[type="email"],
.pdu-dx-shell textarea,
.pdu-dx-shell select {
    width: 100%;
    background-color: var(--pdu-color-input) !important;
    color: var(--pdu-color-text) !important;
    border: 1px solid var(--pdu-color-border) !important;
    border-radius: 0.65rem;
    padding: 0.55rem 0.85rem;
}

.pdu-dx-shell .pdu-input:focus,
.pdu-dx-shell input:focus,
.pdu-dx-shell textarea:focus,
.pdu-dx-shell select:focus {
    outline: none !important;
    border-color: var(--pdu-color-primary, #3D6E4C) !important;
    box-shadow: 0 0 0 2px rgba(61, 110, 76, 0.22) !important;
}

#pdu-dx-sidebar {
    background-color: var(--pdu-color-sidebar) !important;
    border-right: 1px solid var(--pdu-color-border) !important;
}

.pdu-dx-shell .pdu-card,
.pdu-dx-shell .pdu-stat-card {
    background-color: var(--pdu-color-card) !important;
    border: 1px solid var(--pdu-color-border) !important;
    color: var(--pdu-color-text) !important;
}

.pdu-dx-shell .pdu-stat-card:hover {
    border-color: rgba(61, 110, 76, 0.45) !important;
}

.pdu-dx-shell .pdu-datatable-wrapper table th {
    background-color: var(--pdu-color-bg-secondary) !important;
    color: var(--pdu-color-text) !important;
    border-bottom: 1px solid var(--pdu-color-border) !important;
}

/* Resilient fallback utilities when Tailwind CDN is unavailable */
.pdu-dx-shell .bg-primary\\/10 {
    background-color: rgba(61, 110, 76, 0.12) !important;
}
.pdu-dx-shell .text-primary {
    color: var(--pdu-color-primary, #3D6E4C) !important;
}
.pdu-dx-shell .bg-emerald-500\\/10,
.pdu-dx-shell .bg-emerald-500\\/15 {
    background-color: rgba(61, 110, 76, 0.14) !important;
}
.pdu-dx-shell .border-emerald-500\\/30,
.pdu-dx-shell .border-emerald-500\\/20 {
    border-color: rgba(61, 110, 76, 0.35) !important;
}
.pdu-dx-shell .bg-blue-500\\/10 {
    background-color: rgba(133, 157, 106, 0.14) !important;
}
.pdu-dx-shell .border-blue-500\\/30 {
    border-color: rgba(133, 157, 106, 0.38) !important;
}
.pdu-dx-shell .bg-amber-500\\/10 {
    background-color: rgba(184, 125, 47, 0.14) !important;
}
.pdu-dx-shell .border-amber-500\\/30 {
    border-color: rgba(184, 125, 47, 0.35) !important;
}
.pdu-dx-shell .bg-rose-500\\/10,
.pdu-dx-shell .bg-rose-500\\/15 {
    background-color: rgba(184, 74, 57, 0.14) !important;
}
.pdu-dx-shell .border-rose-500\\/30 {
    border-color: rgba(184, 74, 57, 0.35) !important;
}
""".strip()
