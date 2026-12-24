"""Consistent line-icon set (24px grid, 1.7px stroke) for the static showcase site.

No emoji are used anywhere in the generated site or documentation graphics; every glyph is an
inline SVG from this set (or a brand asset). Icons inherit `currentColor`.
"""
from __future__ import annotations

from typing import Final

_PATHS: Final[dict[str, str]] = {
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.6-3.6"/>',
    "leaf": '<path d="M5 19c0-8 5.2-14 14-14 0 8.8-5.8 14-14 14Z"/><path d="M5 19c3.2-5.2 7.2-8.4 11-10.4"/>',
    "bowl": '<path d="M4 12h16a8 8 0 0 1-16 0Z"/><path d="M8.5 12c.2-2.1 1.4-3.2 3.1-3.2M13.2 8.8c1.9 0 3.2-1.1 3.6-3.3"/><path d="M9 20h6"/>',
    "activity": '<path d="M3 12h4l2.2-6.5 4.2 13L15.6 12H21"/>',
    "heart": '<path d="M12 20s-7.2-4.5-7.2-10.2A4.1 4.1 0 0 1 12 7.2a4.1 4.1 0 0 1 7.2 2.6C19.2 15.5 12 20 12 20Z"/>',
    "drop": '<path d="M12 3.2s6.2 6.5 6.2 11.2a6.2 6.2 0 0 1-12.4 0C5.8 9.7 12 3.2 12 3.2Z"/><path d="M9.4 14.6a2.8 2.8 0 0 0 2.6 2.6"/>',
    "flask": '<path d="M9 3h6M10 3v6l-5.2 9.1A2 2 0 0 0 6.6 21h10.8a2 2 0 0 0 1.8-2.9L14 9V3"/><path d="M7.4 15.5h9.2"/>',
    "diamond": '<path d="M7 4h10l4 5.2L12 20.5 3 9.2 7 4Z"/><path d="M3 9.2h18M9 4l3 16.5M15 4l-3 16.5"/>',
    "feather": '<path d="M19.5 4.5c-5.2-1.3-10.4 1-13 5.6-1.2 2.1-1.7 4.6-1.7 7.4l4.8-4.8"/><path d="M19.5 4.5c1 5-1.3 10.2-5.8 12.7-2 1.1-4.3 1.6-6.9 1.6"/><path d="M8.5 15.5 7 20"/>',
    "cup": '<path d="M5 8h12v6.2A4.8 4.8 0 0 1 12.2 19h-.4A4.8 4.8 0 0 1 7 14.2V8Z"/><path d="M17 10h1.8a2.2 2.2 0 0 1 0 4.4H17M8.5 3.2v2.4M12 3.2v2.4"/>',
    "user": '<circle cx="12" cy="8" r="3.6"/><path d="M4.8 20.2c1-4.1 3.6-6.2 7.2-6.2s6.2 2.1 7.2 6.2"/>',
    "book": '<path d="M5 5.5A2.5 2.5 0 0 1 7.5 3H20v16H7.5A2.5 2.5 0 0 0 5 21.5v-16Z"/><path d="M5 19a2.5 2.5 0 0 1 2.5-2.5H20"/>',
    "book-open": '<path d="M12 6.2C10 4.6 7.8 4 5 4v14c2.8 0 5 .6 7 2.2 2-1.6 4.2-2.2 7-2.2V4c-2.8 0-5 .6-7 2.2Z"/><path d="M12 6.2v14"/>',
    "layers": '<path d="M12 3 3 7.6 12 12.2l9-4.6L12 3Z"/><path d="m3 12.2 9 4.6 9-4.6M3 16.8l9 4.6 9-4.6"/>',
    "network": '<circle cx="6" cy="12" r="2.6"/><circle cx="18" cy="6" r="2.6"/><circle cx="18" cy="18" r="2.6"/><path d="M8.3 10.8 15.7 7.2M8.3 13.2l7.4 3.6"/>',
    "shield": '<path d="M12 3 5 6v5.2c0 4.5 2.9 7.9 7 9.8 4.1-1.9 7-5.3 7-9.8V6l-7-3Z"/><path d="m9 12 2.1 2.1L15 10"/>',
    "download": '<path d="M12 4v10.5m0 0 4-4m-4 4-4-4M5 20h14"/>',
    "database": '<ellipse cx="12" cy="6" rx="7" ry="2.8"/><path d="M5 6v6c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8V6M5 12v6c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8v-6"/>',
    "code": '<path d="m9 8-4 4 4 4M15 8l4 4-4 4M13.4 5.5l-2.8 13"/>',
    "terminal": '<path d="m5 7 5 5-5 5M12.5 17H19"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/>',
    "moon": '<path d="M20.4 14.6A8.6 8.6 0 0 1 9.4 3.6a8.6 8.6 0 1 0 11 11Z"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "check": '<path d="m5 12.5 4.3 4.3L19 7"/>',
    "alert": '<path d="M12 4.2 3.2 19.5h17.6L12 4.2Z"/><path d="M12 9.5v4.4M12 16.8v.2"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.8v.2"/>',
    "external": '<path d="M14 4h6v6M20 4l-8.5 8.5M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
    "copy": '<rect x="8.5" y="8.5" width="11" height="11" rx="2"/><path d="M15.5 8.5v-2A2.5 2.5 0 0 0 13 4H6a2 2 0 0 0-2 2v7a2.5 2.5 0 0 0 2.5 2.5h2"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3A4 4 0 0 0 13 5.3l-1.4 1.4"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3A4 4 0 0 0 11 18.7l1.4-1.4"/>',
    "arrow-left": '<path d="M19 12H5m0 0 6-6m-6 6 6 6"/>',
    "arrow-right": '<path d="M5 12h14m0 0-6-6m6 6-6 6"/>',
    "chevron-left": '<path d="m14.5 6-6 6 6 6"/>',
    "chevron-right": '<path d="m9.5 6 6 6-6 6"/>',
    "chevron-down": '<path d="m6 9.5 6 6 6-6"/>',
    "home": '<path d="M4 11.2 12 4l8 7.2"/><path d="M6 9.8V20h12V9.8"/><path d="M10 20v-5.2h4V20"/>',
    "filter": '<path d="M4 5h16l-6.2 7.4V19l-3.6 1.6v-8.2L4 5Z"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.5 4 5.5 4 9s-1.4 6.5-4 9c-2.6-2.5-4-5.5-4-9s1.4-6.5 4-9Z"/>',
    "quote": '<path d="M9.5 7H5.2v5.5h4.3V17H5M19 7h-4.3v5.5H19V17h-4.3"/>',
    "scroll": '<path d="M6 4h11a2 2 0 0 1 2 2v12.5a1.5 1.5 0 0 0 1.5 1.5H8a2 2 0 0 1-2-2V4Z"/><path d="M6 4a2 2 0 0 0-2 2v2h2M9.2 9h6.6M9.2 13h6.6M9.2 17h4"/>',
    "image": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><circle cx="9" cy="10" r="1.6"/><path d="m4.5 17 4.8-4.6 3.6 3.3 2.8-2.6 3.8 3.6"/>',
    "file": '<path d="M7 3h7l4.5 4.5V21H7V3Z"/><path d="M14 3v4.5h4.5M10 12h5M10 16h5"/>',
    "tag": '<path d="M4 4h7.2l8.8 8.8-7.2 7.2L4 11.2V4Z"/><circle cx="8" cy="8" r="1.3"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.2l3.2 2"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14.5-4.2L4 8.5M4 4v4.5h4.5M4 13a8 8 0 0 0 14.5 4.2L20 15.5M20 20v-4.5h-4.5"/>',
    "scale": '<path d="M12 4v16M7 20h10M5 8h14M5 8l-2.5 6a3 3 0 0 0 6 0L6 8M19 8l-2.5 6a3 3 0 0 0 6 0L20 8"/>',
    "spark": '<path d="M12 3.5 14 9l5.5 2-5.5 2-2 5.5-2-5.5L4.5 11 10 9l2-5.5Z"/>',
    "database-off": '<path d="M4 4l16 16"/><path d="M7.5 4.6C9 4.2 10.5 4 12 4c3.9 0 7 1.2 7 2.8v3.4M5 10.4V6.2M5 12v6c0 1.4 2.3 2.5 5.4 2.8M19 12v6"/>',
    "users": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c.8-3.6 3-5.4 6-5.4s5.2 1.8 6 5.4"/><path d="M16 5.2a3 3 0 0 1 0 5.6M17.5 14.8c1.9.6 3 2.2 3.5 5.2"/>',
    "shield-alert": '<path d="M12 3 5 6v5.2c0 4.5 2.9 7.9 7 9.8 4.1-1.9 7-5.3 7-9.8V6l-7-3Z"/><path d="M12 8v4.5M12 15.8v.2"/>',
}

# Brand/type icon mapping (uses the same line-icon set).
TYPE_ICONS: Final[dict[str, str]] = {
    "plant": "leaf", "food": "bowl", "disease": "activity", "symptom": "activity",
    "body_part": "heart", "method": "shield", "mineral": "diamond", "animal": "feather",
    "oil": "drop", "substance": "flask", "beverage": "cup", "person": "user", "book": "book",
}


def icon(name: str, size: int = 18, cls: str = "", stroke: float = 1.7) -> str:
    """Return an inline SVG icon (aria-hidden decorative by default)."""
    body = _PATHS.get(name) or _PATHS["info"]
    klass = f' class="{cls}"' if cls else ""
    return (f'<svg{klass} viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" '
            f'stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true" focusable="false">{body}</svg>')


def has_icon(name: str) -> bool:
    return name in _PATHS
