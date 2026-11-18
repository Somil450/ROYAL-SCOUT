"""
assets/logo.py
Crisp Rajasthan Royals-inspired Royal Crest branding for ROYAL SCOUT | IPL 2027.
Encodes the vector crest as a data-URI <img> so Streamlit's markdown sanitizer
renders it at full retina sharpness without stripping SVG elements.
(Independent competition analytics emblem — not an official franchise mark.)
"""
import base64


def render_logo(width: int = 270, height: int = 74) -> str:
    """Return a clean SVG string with the ROYAL SCOUT Royal Crest & Wordmark."""
    return f"""<svg width="{width}" height="{height}" viewBox="0 0 280 76" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="rrPinkGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FF2E93"/>
      <stop offset="55%" stop-color="#EA1A85"/>
      <stop offset="100%" stop-color="#254AA5"/>
    </linearGradient>
    <linearGradient id="rrGold" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FCD34D"/>
      <stop offset="50%" stop-color="#F5C542"/>
      <stop offset="100%" stop-color="#FDE68A"/>
    </linearGradient>
    <linearGradient id="rrShield" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#1E306E"/>
      <stop offset="100%" stop-color="#0B1021"/>
    </linearGradient>
  </defs>
  <path d="M12,18 L34,12 L56,18 L56,44 C56,57 44,66 34,70 C24,66 12,57 12,44 Z" fill="url(#rrShield)" stroke="url(#rrGold)" stroke-width="2"/>
  <path d="M14,42 L54,24 L54,36 L14,52 Z" fill="url(#rrPinkGold)" opacity="0.92"/>
  <polygon points="18,16 18,6 26,12 34,3 42,12 50,6 50,16" fill="url(#rrGold)"/>
  <circle cx="34" cy="3" r="2.3" fill="#FF2E93"/>
  <circle cx="34" cy="43" r="8.5" fill="#0B1021" stroke="#FCD34D" stroke-width="1.6"/>
  <path d="M29,37 Q34,43 29,49 M39,37 Q34,43 39,49" stroke="#FF2E93" stroke-width="1.5" fill="none"/>
  <text x="68" y="33" font-family="Arial Black, Montserrat, sans-serif" font-size="21" font-weight="900" fill="#F8FAFC" letter-spacing="1.8">ROYAL</text>
  <text x="157" y="33" font-family="Arial Black, Montserrat, sans-serif" font-size="21" font-weight="900" fill="#EA1A85" letter-spacing="1.5">SCOUT</text>
  <text x="69" y="48" font-family="Arial, sans-serif" font-size="9.2" font-weight="700" fill="#94A3B8" letter-spacing="1.6">PRESSURE INTELLIGENCE</text>
  <rect x="69" y="55" width="72" height="15" rx="4" fill="#EA1A85"/>
  <text x="105" y="65.5" text-anchor="middle" font-family="Arial, sans-serif" font-size="8.8" font-weight="800" fill="#FFFFFF" letter-spacing="1.0">IPL 2027</text>
  <rect x="146" y="55" width="90" height="15" rx="4" fill="#182756" stroke="#F5C542" stroke-width="0.9"/>
  <text x="191" y="65.5" text-anchor="middle" font-family="Arial, sans-serif" font-size="8.4" font-weight="800" fill="#FCD34D" letter-spacing="1.0">WAR ROOM</text>
</svg>"""


def render_logo_html(width: int = 248, height: int = 68) -> str:
    """Return a crisp base64 data-URI <img> so Streamlit renders the full vector crest."""
    svg_b64 = base64.b64encode(render_logo(width, height).encode("utf-8")).decode("ascii")
    return (
        f'<div class="rr-sidebar-brand">'
        f'  <img src="data:image/svg+xml;base64,{svg_b64}" alt="ROYAL SCOUT IPL 2027" '
        f'       style="width:100%;max-width:{width}px;height:auto;display:block;" />'
        f'</div>'
    )
