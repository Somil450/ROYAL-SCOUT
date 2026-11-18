"""
assets/logo.py
Ornate Rajasthan Royals-inspired Royal Crest SVG branding for ROYAL SCOUT | IPL 2027.
(Independent competition analytics emblem — not an official franchise mark.)
"""


def render_logo(width: int = 270, height: int = 74) -> str:
    """Return an inline SVG string with the ROYAL SCOUT Royal Crest & Wordmark."""
    return f"""
<svg width="{width}" height="{height}" viewBox="0 0 280 76"
     xmlns="http://www.w3.org/2000/svg" aria-label="ROYAL SCOUT">
  <defs>
    <linearGradient id="rrPinkGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#FF2E93;stop-opacity:1" />
      <stop offset="60%" style="stop-color:#EA1A85;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#254AA5;stop-opacity:1" />
    </linearGradient>
    <linearGradient id="rrGold" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" style="stop-color:#FFD166;stop-opacity:1" />
      <stop offset="50%" style="stop-color:#F5C542;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#FFE599;stop-opacity:1" />
    </linearGradient>
    <linearGradient id="rrShield" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" style="stop-color:#1D2E66;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#0B132B;stop-opacity:1" />
    </linearGradient>
  </defs>

  <!-- Royal Shield Emblem -->
  <path d="M12,18 L34,12 L56,18 L56,44 C56,57 44,66 34,70 C24,66 12,57 12,44 Z"
        fill="url(#rrShield)" stroke="url(#rrGold)" stroke-width="2" />
  <!-- Diagonal RR Pink Sash inside shield -->
  <path d="M14,42 L54,24 L54,36 L14,52 Z" fill="url(#rrPinkGold)" opacity="0.88" />
  <!-- Ornate Royal Crown atop shield -->
  <polygon points="18,16 18,6 26,12 34,3 42,12 50,6 50,16" fill="url(#rrGold)" />
  <circle cx="34" cy="3" r="2.2" fill="#FF2E93" />
  <!-- Cricket Seam Emblem inside shield -->
  <circle cx="34" cy="43" r="8.5" fill="#0A1128" stroke="#FFD166" stroke-width="1.6" />
  <path d="M29,37 Q34,43 29,49 M39,37 Q34,43 39,49" stroke="#FF2E93" stroke-width="1.4" fill="none" />

  <!-- ROYAL SCOUT Wordmark -->
  <text x="68" y="33" font-family="'Montserrat', 'Trebuchet MS', Arial, sans-serif"
        font-size="22" font-weight="900" fill="#FFFFFF" letter-spacing="2.8">ROYAL</text>
  <text x="163" y="33" font-family="'Montserrat', 'Trebuchet MS', Arial, sans-serif"
        font-size="22" font-weight="900" fill="#FF2E93" letter-spacing="2.2">SCOUT</text>

  <!-- Subtitle & IPL 2027 Royal Ribbon -->
  <text x="69" y="49" font-family="'Rajdhani', Arial, sans-serif"
        font-size="10.2" font-weight="700" fill="#C7D4EE" letter-spacing="1.8">PRESSURE INTELLIGENCE</text>
  <rect x="69" y="55" width="76" height="16" rx="4" fill="#EA1A85" />
  <text x="80" y="66.5" font-family="'Montserrat', Arial, sans-serif"
        font-size="9.5" font-weight="800" fill="#FFFFFF" letter-spacing="1.2">IPL 2027</text>
  <rect x="150" y="55" width="96" height="16" rx="4" fill="#1D2E66" stroke="#FFD166" stroke-width="0.9" />
  <text x="158" y="66.5" font-family="'Montserrat', Arial, sans-serif"
        font-size="8.6" font-weight="800" fill="#FFD166" letter-spacing="1.1">WAR ROOM</text>
</svg>
"""


def render_logo_html(width: int = 270, height: int = 74) -> str:
    """Return HTML-wrapped SVG for use with st.markdown(unsafe_allow_html=True)."""
    return f'<div style="margin:2px 0 8px 0;">{render_logo(width, height)}</div>'
