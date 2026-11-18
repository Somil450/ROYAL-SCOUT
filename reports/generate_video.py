"""
reports/generate_video.py
Generates a broadcast-grade 1080p 24fps Rajasthan Royals War-Room showcase video
(`reports/generated_reports/ROYAL_SCOUT_IPL2027_Journey.mp4`) with:
  - Broadcast-normalized LOUD & CRISP voiceover (-13 LUFS, normalize=0)
  - Subtle dark-synth stadium bed cleanly ducked underneath
  - Synced live captions + real verified player portraits + animated charts
  - Explicit tactical "WHY WE CHOSE EACH PLAYER" breakdowns for our IPL 2027 picks
"""
import asyncio
import math
import os
import subprocess
import sys
import tempfile
import wave
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis.pipeline import build_base_dataset

OUT_DIR = os.path.join(ROOT, "reports", "generated_reports")
OUT_MP4 = os.path.join(OUT_DIR, "ROYAL_SCOUT_IPL2027_Journey.mp4")
LOGO_PNG = os.path.join(ROOT, "assets", "logo.png")
IMG_DIR = os.path.join(ROOT, "assets", "player_images")

W, H = 1920, 1080
FPS = 24

# Rajasthan Royals Broadcast Palette (RGB)
BG_DEEP = (11, 16, 33)
CARD_BG = (19, 27, 53)
CARD_ALT = (14, 21, 43)
RR_PINK = (234, 26, 133)
RR_BLUE = (59, 130, 246)
RR_ROYAL = (37, 74, 165)
RR_GOLD = (245, 197, 66)
RR_GREEN = (16, 185, 129)
WHITE = (248, 250, 252)
SLATE = (148, 163, 184)
LIGHT = (220, 230, 246)
BORDER = (44, 62, 108)


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf", r"C:\Windows\Fonts\bahnschrift.ttf"]
        if bold
        else [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _load_circle_avatar(filename: str, initials: str, size: int, ring_rgb: Tuple[int, int, int]) -> Image.Image:
    pad = 8
    full = size + pad * 2
    out = Image.new("RGBA", (full, full), (0, 0, 0, 0))
    draw = ImageDraw.Draw(out)
    draw.ellipse((2, 2, full - 2, full - 2), fill=ring_rgb + (255,))
    draw.ellipse((pad - 1, pad - 1, full - pad + 1, full - pad + 1), fill=BG_DEEP + (255,))

    fp = os.path.join(IMG_DIR, filename) if filename else ""
    if fp and os.path.exists(fp):
        im = Image.open(fp).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
        out.paste(im, (pad, pad), mask)
    else:
        draw.ellipse((pad, pad, full - pad, full - pad), fill=RR_ROYAL + (255,))
        f_init = _font(int(size * 0.36), bold=True)
        bb = draw.textbbox((0, 0), initials, font=f_init)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        draw.text((full // 2 - tw // 2, full // 2 - th // 2 - 4), initials, font=f_init, fill=WHITE + (255,))
    return out


def _make_base_bg() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = xx / W, yy / H
    r = np.full((H, W), BG_DEEP[0], dtype=np.float32)
    g = np.full((H, W), BG_DEEP[1], dtype=np.float32)
    b = np.full((H, W), BG_DEEP[2], dtype=np.float32)

    d1 = np.exp(-(((nx - 0.90) / 0.42) ** 2 + ((ny - 0.06) / 0.45) ** 2))
    r += d1 * 72
    g += d1 * 10
    b += d1 * 52

    d2 = np.exp(-(((nx - 0.08) / 0.45) ** 2 + ((ny - 0.94) / 0.48) ** 2))
    r += d2 * 14
    g += d2 * 34
    b += d2 * 82

    d3 = np.exp(-(((nx - 0.50) / 0.35) ** 2 + ((ny - 0.0) / 0.25) ** 2))
    r += d3 * 22
    g += d3 * 18
    b += d3 * 6

    return np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _draw_card(
    d: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    accent: Tuple[int, int, int] = RR_PINK,
    top_bar: bool = True,
    fill: Tuple[int, int, int] = CARD_BG,
) -> None:
    x1, y1, x2, y2 = box
    d.rounded_rectangle(box, radius=18, fill=fill, outline=BORDER, width=2)
    if top_bar:
        d.rounded_rectangle((x1 + 2, y1 + 2, x2 - 2, y1 + 8), radius=4, fill=accent)
    else:
        d.rounded_rectangle((x1 + 2, y1 + 12, x1 + 8, y2 - 12), radius=4, fill=accent)


def _draw_chrome_and_caption(img: Image.Image, scene_tag: str, caption: str, progress: float) -> None:
    d = ImageDraw.Draw(img)
    # Top tri-band RR accent
    d.rectangle((0, 0, int(W * 0.46), 7), fill=RR_PINK)
    d.rectangle((int(W * 0.46), 0, int(W * 0.54), 7), fill=RR_GOLD)
    d.rectangle((int(W * 0.54), 0, W, 7), fill=RR_BLUE)

    # Top-left wordmark
    d.text((70, 30), "ROYAL", font=_font(30, True), fill=WHITE)
    d.text((186, 30), "SCOUT", font=_font(30, True), fill=RR_PINK)
    d.text((314, 37), "|  IPL 2027 PRESSURE INTELLIGENCE", font=_font(20, True), fill=SLATE)

    # Top-right scene tag pill
    f_tag = _font(19, True)
    tw = d.textlength(scene_tag, font=f_tag)
    px1 = int(W - 70 - tw - 36)
    d.rounded_rectangle((px1, 28, W - 70, 64), radius=18, fill=(28, 38, 74), outline=RR_PINK, width=2)
    d.text((px1 + 18, 35), scene_tag, font=f_tag, fill=WHITE)

    # Crisp live broadcast subtitle bar just above footer
    if caption:
        f_cap = _font(21, True)
        cw = min(W - 180, int(d.textlength(caption, font=f_cap) + 46))
        cx1 = W // 2 - cw // 2
        d.rounded_rectangle((cx1, H - 102, cx1 + cw, H - 62), radius=12, fill=(9, 14, 29), outline=(72, 92, 148), width=1)
        d.text((W // 2 - d.textlength(caption, font=f_cap) // 2, H - 93), caption, font=f_cap, fill=WHITE)

    # Bottom footer + progress bar
    d.line((70, H - 48, W - 70, H - 48), fill=BORDER, width=1)
    d.text((70, H - 36), "somil450-royal-scout-app-qewp7f.streamlit.app   ·   @rajasthanroyals × @unstop.world", font=_font(17, False), fill=SLATE)
    d.text((W - 355, H - 36), "200,999 REAL DELIVERIES AUDITED", font=_font(16, True), fill=RR_GOLD)

    d.rectangle((0, H - 6, W, H), fill=(20, 28, 54))
    d.rectangle((0, H - 6, int(W * max(0.0, min(1.0, progress))), H), fill=RR_PINK)


async def _gen_edge_tts(text: str, out_mp3: str) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text, voice="en-GB-RyanNeural", rate="+6%")
    await comm.save(out_mp3)


def _probe_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        text=True,
    ).strip()
    return float(out)


def _synthesize_bg_bed(total_sec: float, out_wav: str, sr: int = 44100) -> None:
    """Subtle modern broadcast synth bed cleanly ducked so voice is 100% dominant."""
    n = int(total_sec * sr)
    t = np.linspace(0, total_sec, n, endpoint=False, dtype=np.float32)

    chords = [
        (110.0, 220.0, 261.63, 329.63),
        (87.31, 174.61, 220.0, 261.63),
        (130.81, 196.0, 261.63, 329.63),
        (98.0, 196.0, 246.94, 293.66),
    ]
    pad = np.zeros(n, dtype=np.float32)
    seg_len = 8.0
    for i in range(int(math.ceil(total_sec / seg_len))):
        f_list = chords[i % len(chords)]
        i0 = int(i * seg_len * sr)
        i1 = min(n, int((i + 1) * seg_len * sr))
        tt = t[i0:i1] - i * seg_len
        env = np.clip(np.minimum(tt / 0.8, 1.0) * np.minimum((seg_len - tt) / 0.8, 1.0), 0.0, 1.0)
        sig = sum(np.sin(2 * np.pi * f * tt) * (0.26 if k == 0 else 0.12) for k, f in enumerate(f_list))
        pad[i0:i1] += sig * env

    beat_period = 60.0 / 112.0
    phase = np.mod(t, beat_period)
    pulse = np.exp(-phase * 14.0) * np.sin(2 * np.pi * 62.0 * phase) * 0.25

    fade_in = np.clip(t / 1.2, 0.0, 1.0)
    fade_out = np.clip((total_sec - t) / 1.8, 0.0, 1.0)
    mix = (pad * 0.45 + pulse * 0.45) * fade_in * fade_out * 0.08  # Ultra-clean gentle bed behind loud voice
    pcm = np.int16(np.clip(mix, -1.0, 1.0) * 32767)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def generate_video() -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    base = build_base_dataset()
    audit = base["audit"]
    res = base["default_results"]
    batters = res["batters"]
    bowlers = res["bowlers"]
    pres_sum = res["pressure_summary"]

    top6_bat = batters[batters["reliability_score"].notna()].head(6).to_dict("records")
    top6_bowl = bowlers[bowlers["reliability_score"].notna()].head(6).to_dict("records")
    b1, b2, b3, b6 = top6_bat[0], top6_bat[1], top6_bat[2], top6_bat[5]
    w1, w2, w3, w4 = top6_bowl[0], top6_bowl[1], top6_bowl[2], top6_bowl[3]
    pres_map = {r["pressure_category"]: float(r["share_pct"]) for _, r in pres_sum.iterrows()}

    # 7 Tight, High-Impact Scenes with EXPLICIT "WHY WE CHOSE EACH PLAYER" narration + synced captions
    scenes_meta = [
        (
            "01 · WAR-ROOM INTRO",
            "How do you pick Rajasthan Royals' IPL 2027 match-winners? Not from highlight reels, "
            "but from 200,999 real ball-by-ball deliveries. Welcome inside Royal Scout, our pressure performance war room.",
            [
                "Not from highlight reels — from 200,999 real IPL & T20I deliveries.",
                "Welcome inside ROYAL SCOUT — our IPL 2027 Pressure Performance War Room.",
            ],
        ),
        (
            "02 · DATA & PRESSURE ENGINE",
            f"We audited six raw competition CSVs covering {audit['total_matches_with_bbb']} IPL and T20I matches. "
            "Because needing five runs off thirty balls is not the same as fifty off eighteen, our engine scores pre-ball required run rate, "
            "wickets in hand, and collapse states — then applies Empirical Bayes shrinkage so small samples never fool the board.",
            [
                "Audited 6 raw CSVs across 867 IPL & T20I matches (200,999 real balls).",
                "5 runs off 30 balls ≠ 50 off 18 — pre-ball RRR, wickets & collapse scoring.",
                "Empirical Bayes shrinkage prevents tiny cameos from outranking proven veterans.",
            ],
        ),
        (
            "03 · WHY WE CHOSE OUR TOP BATTERS",
            f"Why did we pick {b1['player_name']} at number one with {b1['reliability_score']:.1f}? "
            f"Because he surges plus {abs(b1['pressure_vs_normal_sr_delta']):.0f} strike-rate points under pressure to {b1['pressure_sr']:.0f}, "
            "dominates both pace and spin, and saves an overseas slot with 424 senior matches. "
            f"Why {b2['player_name']} at number two? He carries the heaviest crunch workload in the entire pool — "
            f"{int(b2['pressure_balls'])} pressure balls at a lethal {b2['death_sr']:.0f} death strike rate and {b2['pace_sr']:.0f} versus pace.",
            [
                f"WHY KARUN NAIR (#1 · 64.1): Surges to {b1['pressure_sr']:.1f} Pressure SR — Indian core slot!",
                f"WHY SHIMRON HETMYER (#2 · 59.1): #1 crunch volume ({int(b2['pressure_balls'])} balls) · {b2['death_sr']:.1f} Death SR!",
                "Built to anchor & finish high-pressure chases at Sawai Mansingh Stadium.",
            ],
        ),
        (
            "04 · MIDDLE-ORDER TACTICAL X-FACTORS",
            f"Why did we back {b3['player_name']} and {b6['player_name']} to complete the batting core? "
            f"Nitish Rana brings 127 IPL matches, left-handed balance, and a blistering {b3['death_sr']:.0f} death strike rate. "
            f"Kamindu Mendis adds a {b6['successful_chase_sr']:.0f} successful chase strike rate, a 59.6 First-Class average, "
            "and rare ambidextrous spin — bowling off-break to lefties and left-arm spin to righties.",
            [
                f"WHY NITISH RANA (#3 · 57.0): 127 IPL games · {b3['death_sr']:.1f} Death SR · Dual pace/spin counter.",
                f"WHY KAMINDU MENDIS (#6 · 47.4): {b6['successful_chase_sr']:.1f} Chase SR + rare ambidextrous spin!",
                "Gives Rajasthan left-hand matchup control AND a sixth bowling option.",
            ],
        ),
        (
            "05 · WHY WE CHOSE OUR BOWLING ATTACK",
            f"With the ball, why is {w1['player_name']} our clear number one at {w1['reliability_score']:.1f}? "
            "He owns 345 T20 wickets at 7.02 economy, 79 dataset pressure wickets, and strangles right-handers at 7.64. "
            "We pair him with Deepak Chahar for Powerplay swing and Mayank Markande for Indian leg-spin control, "
            "back Sonny Baker as our high-upside pace watch at 1.88 economy versus left-handers, "
            "and honestly scout zero-delivery domestic gems like Chama Milind through verified career records.",
            [
                "WHY WANINDU HASARANGA (#1 · 67.2): 79 pressure wkts · 345 T20 wkts @ 7.02 Econ!",
                "WHY CHAHAR + MARKANDE: Powerplay swing (101 IPL wkts) + Indian middle-over spin.",
                "WHY SONNY BAKER (59.8 Prov): 1.88 Econ vs LHB — plus honest 0-BBB Chama Milind tracking.",
            ],
        ),
        (
            "06 · LIVE 7-MODULE WAR ROOM",
            "Every pick is backed inside our live Streamlit War Room: Pace-versus-Spin and RHB-versus-LHB matchups, "
            "unlimited 20-player simultaneous comparison, real strong and weak coaching work-ons, and a downloadable PDF dossier.",
            [
                "Live 7-module Streamlit platform: Matchups, Pressure Lab & All-20 Comparison.",
                "Every player includes data-backed Strong Points & Weak Points to Work On.",
            ],
        ),
        (
            "07 · HALLA BOL · LIVE NOW",
            "Verified by 22 automated tests. Loud on evidence, zero guesswork, built for crunch time. "
            "Explore Royal Scout live now. Halla Bol!",
            [
                "22/22 automated verification tests · Zero fabricated stats · Built for IPL 2027.",
                "Explore live: somil450-royal-scout-app-qewp7f.streamlit.app — HALLA BOL!",
            ],
        ),
    ]

    tmp_dir = tempfile.mkdtemp(prefix="rr_video_v2_")
    scene_audio_paths: List[str] = []
    scene_durations: List[float] = []

    print("[1/4] Generating loud, crisp broadcast voiceover clips...")
    for idx, (_, txt, _) in enumerate(scenes_meta):
        mp3_path = os.path.join(tmp_dir, f"vo_{idx}.mp3")
        try:
            asyncio.run(_gen_edge_tts(txt, mp3_path))
            tempo = 1.04
        except Exception:
            from gtts import gTTS

            gTTS(txt, lang="en", tld="co.uk").save(mp3_path)
            tempo = 1.18
        dur = _probe_duration(mp3_path) / tempo
        scene_audio_paths.append((mp3_path, tempo))
        scene_durations.append(dur + 0.70)

    total_duration = sum(scene_durations)
    print(f"[2/4] Total synced duration: {total_duration:.1f}s across 7 scenes")

    # Normalize & boost EVERY voiceover clip to broadcast loudness (-13 LUFS) BEFORE mixing
    vo_padded_wavs = []
    for idx, ((mp3_p, tempo), sc_dur) in enumerate(zip(scene_audio_paths, scene_durations)):
        wav_p = os.path.join(tmp_dir, f"vo_pad_{idx}.wav")
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", mp3_p,
                "-af",
                f"atempo={tempo:.2f},highpass=f=85,equalizer=f=3000:t=q:w=1.2:g=3,loudnorm=I=-13:TP=-1.0:LRA=7,adelay=220|220,apad=whole_dur={sc_dur:.3f}",
                "-ar", "44100", "-ac", "2", wav_p,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        vo_padded_wavs.append(wav_p)

    concat_list = os.path.join(tmp_dir, "concat.txt")
    with open(concat_list, "w", encoding="utf-8") as f:
        for wp in vo_padded_wavs:
            f.write(f"file '{wp.replace(chr(92), '/')}'\n")

    vo_full_wav = os.path.join(tmp_dir, "vo_full.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c:a", "pcm_s16le", vo_full_wav],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    bg_bed_wav = os.path.join(tmp_dir, "bg_bed.wav")
    _synthesize_bg_bed(total_duration + 0.5, bg_bed_wav)

    # CRITICAL: normalize=0 prevents FFmpeg amix from cutting voice loudness by -6dB!
    mixed_audio = os.path.join(tmp_dir, "mixed_audio.m4a")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", vo_full_wav, "-i", bg_bed_wav,
            "-filter_complex",
            "[0:a]volume=1.15[v];[1:a]volume=0.45[b];[v][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "192k", mixed_audio,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Preload assets
    base_bg = _make_base_bg()
    logo_im = Image.open(LOGO_PNG).convert("RGBA") if os.path.exists(LOGO_PNG) else None
    avatars = {
        "Karun Nair": _load_circle_avatar("karun_nair.jpg", "KN", 124, RR_GOLD),
        "Shimron Hetmyer": _load_circle_avatar("shimron_hetmyer.jpg", "SH", 124, RR_PINK),
        "Nitish Rana": _load_circle_avatar("", "NR", 124, RR_BLUE),
        "Kamindu Mendis": _load_circle_avatar("", "KM", 124, RR_GREEN),
        "Wanindu Hasaranga": _load_circle_avatar("wanindu_hasaranga.jpg", "WH", 116, RR_GOLD),
        "Deepak Chahar": _load_circle_avatar("deepak_chahar.jpg", "DC", 116, RR_BLUE),
        "Sonny Baker": _load_circle_avatar("sonny_baker.jpg", "SB", 116, RR_PINK),
    }

    f_hero = _font(84, True)
    f_h1 = _font(50, True)
    f_h2 = _font(34, True)
    f_h3 = _font(26, True)
    f_body = _font(23, False)
    f_bold = _font(23, True)
    f_sm = _font(19, False)
    f_sm_b = _font(19, True)
    f_kpi = _font(62, True)

    def _pick_caption(sc_idx: int, lt: float, sc_dur: float) -> str:
        caps = scenes_meta[sc_idx][2]
        if not caps:
            return ""
        idx_c = min(len(caps) - 1, int((lt / max(0.1, sc_dur)) * len(caps)))
        return caps[idx_c]

    def render_scene_frame(sc_idx: int, lt: float, sc_dur: float, global_prog: float) -> Image.Image:
        img = Image.fromarray(base_bg.copy(), mode="RGB")
        d = ImageDraw.Draw(img)
        _draw_chrome_and_caption(img, scenes_meta[sc_idx][0], _pick_caption(sc_idx, lt, sc_dur), global_prog)
        p = _ease_out(lt / 0.85)

        # ── SCENE 0: HERO INTRO ───────────────────────────────────────────────
        if sc_idx == 0:
            if logo_im is not None:
                lw = int(580 * (0.92 + 0.08 * p))
                lh = int(logo_im.height * (lw / logo_im.width))
                l_res = logo_im.resize((lw, lh), Image.Resampling.LANCZOS)
                img.paste(l_res, (W // 2 - lw // 2, int(130 - 20 * (1 - p))), l_res)

            t1, t2 = "PRESSURE PERFORMANCE", "SCOUTING WAR ROOM"
            y_off = int((1 - p) * 35)
            d.text((W // 2 - d.textlength(t1, font=f_hero) // 2, 340 + y_off), t1, font=f_hero, fill=WHITE)
            d.text((W // 2 - d.textlength(t2, font=f_hero) // 2, 438 + y_off), t2, font=f_hero, fill=RR_PINK)

            sub = "Auditing 200,999 Real IPL & T20I Deliveries to Pick IPL 2027's Most Reliable Match-Winners"
            d.text((W // 2 - d.textlength(sub, font=f_h3) // 2, 565), sub, font=f_h3, fill=LIGHT)

            pills = [
                ("200,999 BALLS AUDITED", RR_PINK),
                ("20 SHORTLISTED PLAYERS", RR_BLUE),
                ("HALLA BOL · IPL 2027", RR_GOLD),
            ]
            for k, (ptxt, pcol) in enumerate(pills):
                pk = _ease_out((lt - 0.6 - k * 0.2) / 0.55)
                x0 = 265 + k * 480
                y0 = 660 + int((1 - pk) * 30)
                _draw_card(d, (x0, y0, x0 + 430, y0 + 84), accent=pcol, top_bar=True)
                d.text((x0 + 215 - d.textlength(ptxt, font=f_h3) // 2, y0 + 28), ptxt, font=f_h3, fill=WHITE)

            tag_line = "@rajasthanroyals   ×   @unstop.world   ·   SupeRR Selector Scouting Journey"
            d.text((W // 2 - d.textlength(tag_line, font=f_bold) // 2, 815), tag_line, font=f_bold, fill=RR_GOLD)

        # ── SCENE 1: DATA AUDIT & PRESSURE ENGINE ─────────────────────────────
        elif sc_idx == 1:
            d.text((80, 102), "HOW WE ANALYSED THE DATA", font=f_h1, fill=WHITE)
            d.text((80, 162), "Every delivery evaluated on pre-ball match pressure + Empirical Bayes sample credibility", font=f_h3, fill=SLATE)

            kpis = [
                (audit["total_matches_with_bbb"], "MATCHES AUDITED", "883 metadata · 16 no-result", RR_PINK),
                (audit["total_deliveries"], "REAL DELIVERIES", "IPL & T20Is (2022–2026)", RR_BLUE),
                (audit["total_competitions"], "COMPETITIONS", "5 IPL + 136 T20I series", RR_GOLD),
                (20, "FIXED SHORTLIST", "10 Batters · 10 Bowlers", RR_GREEN),
            ]
            cnt_p = _ease_out((lt - 0.15) / 1.3)
            for k, (val, lbl, sub_l, col) in enumerate(kpis):
                x0 = 80 + k * 448
                _draw_card(d, (x0, 222, x0 + 422, 396), accent=col, top_bar=True)
                d.text((x0 + 26, 248), f"{int(round(val * cnt_p)):,}", font=f_kpi, fill=WHITE)
                d.text((x0 + 26, 326), lbl, font=f_sm_b, fill=col)
                d.text((x0 + 26, 354), sub_l, font=f_sm, fill=SLATE)

            _draw_card(d, (80, 430, 1020, 938), accent=RR_PINK, top_bar=False)
            d.text((114, 456), "MATCH-CONTEXT PRESSURE ENGINE", font=f_h2, fill=WHITE)
            d.text((114, 504), "5 runs off 30 balls (Normal) ≠ 50 runs off 18 balls (High Pressure)", font=f_bold, fill=RR_GOLD)

            bar_p = _ease_out((lt - 1.0) / 1.2)
            cats = [
                ("NORMAL SITUATION", pres_map.get("Normal", 40.2), RR_BLUE, "Comfortable RRR & wickets in hand"),
                ("MODERATE PRESSURE", pres_map.get("Moderate Pressure", 38.0), RR_GOLD, "Rising RRR (8–10) or early wicket wobble"),
                ("HIGH PRESSURE", pres_map.get("High Pressure", 21.8), RR_PINK, "RRR ≥ 10, collapse (≥3 down), or death crunch"),
            ]
            for k, (clbl, pct, ccol, cdesc) in enumerate(cats):
                yy = 576 + k * 112
                d.text((114, yy), clbl, font=f_bold, fill=WHITE)
                d.text((530, yy), f"{pct:.1f}% of deliveries", font=f_bold, fill=ccol)
                d.text((114, yy + 32), cdesc, font=f_sm, fill=SLATE)
                d.rounded_rectangle((114, yy + 62, 975, yy + 84), radius=9, fill=(12, 18, 38))
                fw = max(18, int((975 - 114) * (pct / 100.0) * bar_p))
                d.rounded_rectangle((114, yy + 62, 114 + fw, yy + 84), radius=9, fill=ccol)

            _draw_card(d, (1055, 430, 1840, 938), accent=RR_GOLD, top_bar=False)
            d.text((1090, 456), "ANTI-NOISE RELIABILITY MODEL", font=f_h2, fill=WHITE)
            bullets = [
                ("Exact Cricket Laws", "Wides excluded from batter balls; byes, leg-byes & run-outs excluded from bowler economy."),
                ("Empirical Bayes Shrinkage", "Credibility c = n/(n+k) stops 15-ball cameos from outranking proven veterans."),
                ("Strict Zero-Fabrication", "Zero-BBB squad players flagged honestly & scouted via verified 2026 careers."),
                ("22 / 22 Automated Tests", "Raw CSV reconciliation independently verified across batters, bowlers & shrinkage."),
            ]
            for k, (bt, btxt) in enumerate(bullets):
                yy = 526 + k * 98
                d.ellipse((1090, yy + 7, 1104, yy + 21), fill=RR_PINK if k % 2 == 0 else RR_GOLD)
                d.text((1120, yy), bt, font=f_bold, fill=WHITE)
                for li, ln in enumerate(_wrap_text(d, btxt, f_sm, 680)[:2]):
                    d.text((1120, yy + 30 + li * 25), ln, font=f_sm, fill=SLATE)

        # ── SCENE 2: TOP BATTERS + WHY WE CHOSE THEM ──────────────────────────
        elif sc_idx == 2:
            d.text((80, 100), "TOP BATTER PICKS & WHY WE CHOSE THEM", font=f_h1, fill=WHITE)
            d.text((80, 158), "Empirical 2022–2026 Pressure Reliability Index + Tactical Squad Rationale", font=f_h3, fill=SLATE)

            _draw_card(d, (80, 215, 1020, 938), accent=RR_PINK, top_bar=True)
            d.text((112, 242), "TOP 6 BATTERS — RELIABILITY INDEX", font=f_h2, fill=WHITE)
            bar_p = _ease_out((lt - 0.25) / 1.4)
            for k, row in enumerate(top6_bat):
                yy = 312 + k * 100
                sc, rk = float(row["reliability_score"]), int(row["rank"])
                col = RR_GOLD if rk == 1 else (RR_PINK if rk == 2 else (RR_BLUE if rk == 3 else (98, 130, 210)))
                d.rounded_rectangle((112, yy, 164, yy + 50), radius=12, fill=col)
                rk_s = f"#{rk}"
                d.text((138 - d.textlength(rk_s, font=f_bold) // 2, yy + 11), rk_s, font=f_bold, fill=BG_DEEP if rk == 1 else WHITE)
                d.text((182, yy - 2), row["player_name"], font=f_h3, fill=WHITE)
                ds = f" · Death SR {row['death_sr']:.1f}" if row.get("death_sr") else ""
                d.text((182, yy + 30), f"Pres SR {row['pressure_sr']:.1f} · {int(row['pressure_balls'])} pres balls{ds}", font=f_sm, fill=SLATE)
                bx0, bx1 = 182, 885
                d.rounded_rectangle((bx0, yy + 60, bx1, yy + 80), radius=8, fill=(12, 18, 38))
                bw = max(20, int((bx1 - bx0) * (sc / 100.0) * bar_p))
                d.rounded_rectangle((bx0, yy + 60, bx0 + bw, yy + 80), radius=8, fill=col)
                d.text((bx1 + 16, yy + 52), f"{sc * bar_p:.1f}", font=f_h3, fill=col)

            # Right: 2 "WHY WE CHOSE HIM" Spotlight Cards
            spot_bat = [
                (
                    b1, RR_GOLD, "#1 BATTER · INDIAN CORE SLOT",
                    f"Pres SR {b1['pressure_sr']:.1f} ({b1['pressure_vs_normal_sr_delta']:+.1f} vs Normal) · Pace {b1['pace_sr']:.1f} · Spin {b1['spin_sr']:.1f}",
                    "WHY WE CHOSE HIM: Accelerates hardest when matches tighten, destroys both pace & spin, brings 424 senior matches (9,374 FC runs @ 49.3), and costs ZERO overseas slots.",
                ),
                (
                    b2, RR_PINK, "#2 BATTER · PROVEN RR CLOSER",
                    f"935 Pres Balls (83 inn) · Death SR {b2['death_sr']:.1f} · Pace SR {b2['pace_sr']:.1f}",
                    "WHY WE CHOSE HIM: Largest pressure sample in the entire pool, 149.3 SR across 94 IPL matches & 344 T20s — battle-tested left-hand finisher built for Sawai Mansingh chases.",
                ),
            ]
            for k, (row, col, tag, stats_l, why_txt) in enumerate(spot_bat):
                kp = _ease_out((lt - 0.5 - k * 0.45) / 0.7)
                y0 = 215 + k * 370 + int((1 - kp) * 26)
                _draw_card(d, (1055, y0, 1840, y0 + 352), accent=col, top_bar=True)
                av = avatars[row["player_name"]]
                img.paste(av, (1080, y0 + 28), av)
                d.text((1242, y0 + 26), tag, font=f_sm_b, fill=col)
                d.text((1242, y0 + 54), row["player_name"], font=f_h2, fill=WHITE)
                d.text((1242, y0 + 98), f"Reliability: {row['reliability_score']:.1f}/100  ·  Reliable Sample", font=f_bold, fill=RR_GREEN)
                d.text((1080, y0 + 180), stats_l, font=f_sm_b, fill=RR_GOLD)
                d.rounded_rectangle((1080, y0 + 214, 1812, y0 + 332), radius=12, fill=(13, 20, 42), outline=col, width=1)
                for li, ln in enumerate(_wrap_text(d, why_txt, f_sm, 704)[:4]):
                    d.text((1096, y0 + 224 + li * 25), ln, font=f_sm, fill=LIGHT)

        # ── SCENE 3: MIDDLE-ORDER X-FACTORS (NITISH RANA & KAMINDU MENDIS) ────
        elif sc_idx == 3:
            d.text((80, 100), "WHY WE BACKED OUR MIDDLE-ORDER X-FACTORS", font=f_h1, fill=WHITE)
            d.text((80, 158), "Solving left-right matchup balance, spin control & sixth-bowler depth for Jaipur", font=f_h3, fill=SLATE)

            x_cards = [
                (
                    b3, RR_BLUE, "#3 BATTER · EXPERIENCED INDIAN LEFT-HANDER",
                    [
                        ("Reliability & Sample", f"{b3['reliability_score']:.1f}/100 across {int(b3['pressure_balls'])} pressure balls ({int(b3['pressure_innings'])} inn)"),
                        ("Death & Matchup Edge", f"Death SR {b3['death_sr']:.1f} · Pace SR {b3['pace_sr']:.1f} · Spin SR {b3['spin_sr']:.1f}"),
                        ("All-Format Pedigree", "360 Senior Matches · 127 IPL Games (3,078 runs) · 51 T20 Wickets"),
                    ],
                    "WHY WE CHOSE NITISH RANA: Breaks up right-hand batting clusters with proven 127-match IPL composure, attacks both spin & pace evenly, explodes at 187.7 in death overs, and adds handy part-time off-spin in an Indian slot.",
                    "COACHING FOCUS: 39/44 dataset outs are Caught — protect against short-pitched pace early.",
                ),
                (
                    b6, RR_GREEN, "#6 BATTER · RARE AMBIDEXTROUS ALL-ROUNDER",
                    [
                        ("Chase & Pressure Composure", f"{b6['successful_chase_sr']:.1f} Successful Chase SR · 61.1% Pressure Consistency (382 balls)"),
                        ("Historic Batting Pedigree", "292 Senior Matches · 59.60 First-Class Avg (19×100) · 53.66 Test Avg"),
                        ("Ambidextrous Bowling Bonus", "Bowls RA Off-Break to LHB & SLA Orthodox to RHB (30 T20w @ 8.08 Econ)"),
                    ],
                    "WHY WE CHOSE KAMINDU MENDIS: Unlocks a rare tactical advantage — composed left-hand chase anchor who finishes games at 165.8 SR AND solves any batter handedness matchup with genuine ambidextrous spin.",
                    "COACHING FOCUS: Lift middle-overs Spin SR (122.6) & cut 38.2% pressure dot balls.",
                ),
            ]
            for k, (row, col, tag, stats_list, why_t, work_t) in enumerate(x_cards):
                kp = _ease_out((lt - 0.25 - k * 0.35) / 0.7)
                x0 = 80 + k * 900
                y0 = 220 + int((1 - kp) * 30)
                _draw_card(d, (x0, y0, x0 + 860, 938), accent=col, top_bar=True)
                av = avatars[row["player_name"]]
                img.paste(av, (x0 + 30, y0 + 30), av)
                d.text((x0 + 195, y0 + 32), tag, font=f_sm_b, fill=col)
                d.text((x0 + 195, y0 + 62), row["player_name"], font=f_h1, fill=WHITE)
                d.text((x0 + 195, y0 + 124), f"Reliability Index: {row['reliability_score']:.1f} / 100", font=f_h3, fill=RR_GOLD)

                for si, (slbl, sval) in enumerate(stats_list):
                    sy = y0 + 196 + si * 82
                    d.rounded_rectangle((x0 + 30, sy, x0 + 830, sy + 70), radius=11, fill=(13, 20, 42), outline=BORDER, width=1)
                    d.text((x0 + 48, sy + 10), slbl.upper(), font=_font(15, True), fill=col)
                    d.text((x0 + 48, sy + 33), sval, font=f_sm_b, fill=WHITE)

                # WHY WE CHOSE box
                d.rounded_rectangle((x0 + 30, y0 + 455, x0 + 830, y0 + 615), radius=12, fill=(28, 18, 48), outline=RR_PINK, width=2)
                for li, ln in enumerate(_wrap_text(d, why_t, f_sm, 765)[:5]):
                    d.text((x0 + 48, y0 + 468 + li * 27), ln, font=f_sm, fill=LIGHT)

                # Weak point to work on strip
                d.rounded_rectangle((x0 + 30, y0 + 632, x0 + 830, y0 + 694), radius=10, fill=(38, 18, 32), outline=(244, 63, 94), width=1)
                for li, ln in enumerate(_wrap_text(d, work_t, _font(17, True), 765)[:2]):
                    d.text((x0 + 48, y0 + 642 + li * 22), ln, font=_font(17, True), fill=(253, 164, 175))

        # ── SCENE 4: TOP BOWLERS + WHY WE CHOSE THEM ──────────────────────────
        elif sc_idx == 4:
            d.text((80, 100), "TOP BOWLER PICKS & WHY WE CHOSE THEM", font=f_h1, fill=WHITE)
            d.text((80, 158), "Pressure containment, RHB/LHB matchup squeeze, death control & domestic depth", font=f_h3, fill=SLATE)

            _draw_card(d, (80, 215, 1020, 938), accent=RR_BLUE, top_bar=True)
            d.text((112, 242), "TOP 6 BOWLERS — RELIABILITY INDEX", font=f_h2, fill=WHITE)
            bar_p = _ease_out((lt - 0.25) / 1.4)
            for k, row in enumerate(top6_bowl):
                yy = 312 + k * 100
                sc, rk = float(row["reliability_score"]), int(row["rank"])
                col = RR_GOLD if rk == 1 else (RR_PINK if rk == 2 else (RR_BLUE if rk in (3, 4) else (98, 130, 210)))
                d.rounded_rectangle((112, yy, 164, yy + 50), radius=12, fill=col)
                rk_s = f"#{rk}"
                d.text((138 - d.textlength(rk_s, font=f_bold) // 2, yy + 11), rk_s, font=f_bold, fill=BG_DEEP if rk == 1 else WHITE)
                prov = " [Prov]" if row.get("is_provisional") else ""
                d.text((182, yy - 2), row["player_name"] + prov, font=f_h3, fill=WHITE)
                d.text((182, yy + 30), f"Pres Econ {row['pressure_econ']:.2f} · {int(row['pressure_wickets'])} wkts · {int(row['pressure_balls'])} pres balls", font=f_sm, fill=SLATE)
                bx0, bx1 = 182, 885
                d.rounded_rectangle((bx0, yy + 60, bx1, yy + 80), radius=8, fill=(12, 18, 38))
                bw = max(20, int((bx1 - bx0) * (sc / 100.0) * bar_p))
                d.rounded_rectangle((bx0, yy + 60, bx0 + bw, yy + 80), radius=8, fill=col)
                d.text((bx1 + 16, yy + 52), f"{sc * bar_p:.1f}", font=f_h3, fill=col)

            spot_bowl = [
                (
                    w1, RR_GOLD, "#1 BOWLER · 67.2 INDEX · SPIN WICKET MACHINE",
                    "WHY WE CHOSE HASARANGA: 79 pressure wickets, 7.64 Econ vs RHB, and 345 career T20 wickets @ 7.02 Econ — elite middle-overs game-breaker.",
                ),
                (
                    w4, RR_BLUE, "PROVEN INDIAN CORE · CHAHAR (51.2) + MARKANDE (52.7)",
                    "WHY WE CHOSE THEM: Deepak Chahar brings Powerplay new-ball swing (101 IPL wkts), paired with Mayank Markande's Indian leg-spin control vs RHB.",
                ),
                (
                    w2, RR_PINK, "HIGH-UPSIDE PACE WATCH · 59.8 PROVISIONAL",
                    "WHY WE CHOSE SONNY BAKER: 145+ km/h skiddy pace holding LHB to 1.88 Econ — highest raw ceiling among emerging overseas quicks.",
                ),
            ]
            for k, (row, col, tag, why_b) in enumerate(spot_bowl):
                kp = _ease_out((lt - 0.5 - k * 0.35) / 0.65)
                y0 = 215 + k * 204 + int((1 - kp) * 22)
                _draw_card(d, (1055, y0, 1840, y0 + 188), accent=col, top_bar=False)
                av = avatars[row["player_name"]]
                img.paste(av, (1076, y0 + 28), av)
                d.text((1224, y0 + 20), tag, font=_font(16, True), fill=col)
                d.text((1224, y0 + 44), row["player_name"], font=f_h2, fill=WHITE)
                for li, ln in enumerate(_wrap_text(d, why_b, _font(18, False), 592)[:3]):
                    d.text((1224, y0 + 92 + li * 25), ln, font=_font(18, False), fill=LIGHT)

            _draw_card(d, (1055, 830, 1840, 938), accent=RR_GREEN, top_bar=False, fill=CARD_ALT)
            d.text((1084, 844), "HONEST 0-BBB DOMESTIC TRANSPARENCY", font=f_sm_b, fill=RR_GREEN)
            d.text((1084, 874), "Chama Milind (121 T20w @ 7.52 Econ), Shivam Shukla & Naman Tiwari", font=f_sm, fill=LIGHT)
            d.text((1084, 902), "flagged honestly as 0-BBB & scouted via verified domestic careers.", font=f_sm, fill=SLATE)

        # ── SCENE 5: LIVE 7-MODULE WAR ROOM ───────────────────────────────────
        elif sc_idx == 5:
            d.text((80, 100), "INSIDE THE LIVE 7-MODULE WAR ROOM", font=f_h1, fill=WHITE)
            d.text((80, 158), "Interactive Python · Streamlit · Plotly · ReportLab platform deployed live on Streamlit Cloud", font=f_h3, fill=SLATE)

            modules = [
                ("01 · COMMAND CENTRE", "Executive KPIs, Reliability leaderboards, dataset audit & 20-player coverage map.", RR_PINK),
                ("02 · PACE VS SPIN & RHB/LHB", "Real ball-by-ball matchup splits mined directly from 200,999 deliveries.", RR_BLUE),
                ("03 · PRESSURE LAB", "Normal vs Pressure quadrants, RRR × Wickets heatmaps & over-by-over pressure curves.", RR_GOLD),
                ("04 · ALL-20 COMPARISON", "Compare 2 up to ALL 20 players simultaneously across Real Careers & Pressure Radars.", RR_GREEN),
                ("05 · STRONG & WEAK POINTS", "Data-backed coaching work-ons & tactical WHY WE CHOOSE blueprints for every player.", RR_PINK),
                ("06 · ONE-CLICK PDF DOSSIER", "Auto-generated 14-section competition PDF scouting report + verified CSV exports.", RR_BLUE),
            ]
            for k, (mt, md, mc) in enumerate(modules):
                kp = _ease_out((lt - 0.2 - k * 0.16) / 0.6)
                x0 = 80 + (k % 3) * 600
                y0 = 240 + (k // 3) * 345 + int((1 - kp) * 30)
                _draw_card(d, (x0, y0, x0 + 560, y0 + 305), accent=mc, top_bar=True)
                d.text((x0 + 32, y0 + 38), mt, font=f_h3, fill=mc)
                for li, ln in enumerate(_wrap_text(d, md, f_body, 495)):
                    d.text((x0 + 32, y0 + 102 + li * 34), ln, font=f_body, fill=LIGHT)
                d.rounded_rectangle((x0 + 32, y0 + 236, x0 + 245, y0 + 272), radius=10, fill=(26, 38, 76), outline=mc, width=1)
                d.text((x0 + 48, y0 + 244), "LIVE INTERACTIVE", font=f_sm_b, fill=WHITE)

        # ── SCENE 6: HALLA BOL OUTRO ──────────────────────────────────────────
        elif sc_idx == 6:
            if logo_im is not None:
                lw = 560
                lh = int(logo_im.height * (lw / logo_im.width))
                l_res = logo_im.resize((lw, lh), Image.Resampling.LANCZOS)
                img.paste(l_res, (W // 2 - lw // 2, 145), l_res)

            h1_s = "DATA-BACKED. TRANSPARENT. CRUNCH-READY."
            d.text((W // 2 - d.textlength(h1_s, font=f_h1) // 2, 365), h1_s, font=f_h1, fill=WHITE)

            _draw_card(d, (320, 470, 1600, 630), accent=RR_PINK, top_bar=True)
            lbl_u = "EXPLORE THE LIVE DASHBOARD NOW"
            d.text((W // 2 - d.textlength(lbl_u, font=f_sm_b) // 2, 498), lbl_u, font=f_sm_b, fill=RR_GOLD)
            url_s = "https://somil450-royal-scout-app-qewp7f.streamlit.app/"
            d.text((W // 2 - d.textlength(url_s, font=f_h2) // 2, 542), url_s, font=f_h2, fill=WHITE)

            hb = "HALLA BOL  ·  BUILT FOR IPL 2027"
            d.text((W // 2 - d.textlength(hb, font=f_h1) // 2, 705), hb, font=f_h1, fill=RR_PINK)

            tags = "@rajasthanroyals     ×     @unstop.world     ·     22/22 Verified Automated Tests"
            d.text((W // 2 - d.textlength(tags, font=f_h3) // 2, 800), tags, font=f_h3, fill=RR_GOLD)

        return img

    print("[3/4] Rendering 1080p 24fps motion graphics with broadcast-loud voiceover...")
    ffmpeg_log = os.path.join(tmp_dir, "ffmpeg.log")
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", mixed_audio,
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    log_fh = open(ffmpeg_log, "w", encoding="utf-8")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)

    total_frames = sum(int(round(dur * FPS)) for dur in scene_durations)
    frame_counter = 0
    fade_frames = int(0.28 * FPS)
    preview_frames: Dict[int, str] = {}

    assert proc.stdin is not None
    for sc_idx, sc_dur in enumerate(scene_durations):
        n_fr = int(round(sc_dur * FPS))
        for f_i in range(n_fr):
            lt = f_i / FPS
            g_prog = frame_counter / max(1, total_frames - 1)
            frame_im = render_scene_frame(sc_idx, lt, sc_dur, g_prog)

            if f_i == min(n_fr - 1, int(min(sc_dur * 0.65, 3.0) * FPS)) and sc_idx in (0, 2, 3, 4):
                prev_p = os.path.join(tmp_dir, f"preview_scene_{sc_idx}.png")
                frame_im.save(prev_p)
                preview_frames[sc_idx] = prev_p

            arr = np.asarray(frame_im, dtype=np.uint8)
            if f_i < fade_frames:
                arr = (arr.astype(np.float32) * ((f_i + 1) / fade_frames)).astype(np.uint8)
            elif f_i >= n_fr - fade_frames:
                arr = (arr.astype(np.float32) * ((n_fr - f_i) / fade_frames)).astype(np.uint8)

            proc.stdin.write(arr.tobytes())
            frame_counter += 1

    proc.stdin.close()
    rc = proc.wait()
    log_fh.close()
    if rc != 0:
        err = open(ffmpeg_log, "r", encoding="utf-8", errors="ignore").read()
        raise RuntimeError(f"ffmpeg failed (exit {rc}): {err[-800:]}")

    prev_out = os.path.join(OUT_DIR, "_video_previews")
    os.makedirs(prev_out, exist_ok=True)
    for k, p in preview_frames.items():
        Image.open(p).save(os.path.join(prev_out, f"scene_{k}.png"))

    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[4/4] Generated video: {OUT_MP4} ({sz_mb:.2f} MB, {total_duration:.1f}s, 1920x1080 @ {FPS}fps)")
    return OUT_MP4


if __name__ == "__main__":
    generate_video()
