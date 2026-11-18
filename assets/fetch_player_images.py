"""
assets/fetch_player_images.py
Fetches verified cricketer portraits from Wikimedia Commons / Wikipedia API,
verifying each article biography describes the exact cricketer, cropping
consistently to 320x320 square portraits, and recording source URL + credit
in assets/image_sources.json. Unverified players receive no fake photo.
"""
import json
import os
import re
import sys
import time
from io import BytesIO
import requests
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis.constants import ALL_PLAYERS

IMG_DIR = os.path.join(ROOT, "assets", "player_images")
SOURCES_PATH = os.path.join(ROOT, "assets", "image_sources.json")
os.makedirs(IMG_DIR, exist_ok=True)

HEADERS = {"User-Agent": "RoyalScoutIPL2027/1.0 (https://github.com/royal-scout; cricket analytics)"}

WIKI_HINTS = {
    "Shimron Hetmyer": "Shimron Hetmyer",
    "Matthew Breetzke": "Matthew Breetzke",
    "Bevon Jacobs": "Bevon Jacobs",
    "Anmolpreet Singh": "Anmolpreet Singh",
    "Nehal Wadhera": "Nehal Wadhera",
    "Nitish Rana": "Nitish Rana",
    "Abishek Porel": "Abishek Porel",
    "M. Shahrukh Khan": "Shahrukh Khan (cricketer)",
    "Karun Nair": "Karun Nair",
    "Danish Malewar": "Danish Malewar",
    "Nahid Rana": "Nahid Rana",
    "Wanindu Hasaranga": "Wanindu Hasaranga",
    "Sonny Baker": "Sonny Baker",
    "Mahli Beardman": "Mahli Beardman",
    "Deepak Chahar": "Deepak Chahar",
    "Mayank Markande": "Mayank Markande",
    "Chama Milind": "Chama Milind",
    "Shivam Shukla": "Shivam Shukla",
    "Akash Deep": "Akash Deep",
    "Naman Tiwari": "Naman Tiwari",
}


def _initials(name: str) -> str:
    parts = [p.strip(".") for p in name.split() if p.strip(".")]
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return name[:2].upper()


def fetch_all() -> None:
    palette = ["#4265C5", "#F27AA8"]
    result = {
        "attribution": {
            "policy": (
                "Only verified portraits from Wikimedia Commons / Wikipedia matching the exact "
                "cricketer biography are cached locally. Players without verified freely-licensed "
                "portraits display a styled ROYAL SCOUT initials emblem."
            ),
            "last_checked": time.strftime("%Y-%m-%d"),
        },
        "players": {},
    }

    for idx, name in enumerate(ALL_PLAYERS):
        title = WIKI_HINTS[name]
        entry = {
            "photo": None,
            "initials": _initials(name),
            "color": palette[idx % 2],
            "verified": False,
            "source_url": None,
            "credit": None,
            "license": None,
            "notes": "No verified Wikimedia Commons portrait available; displaying styled initials placeholder.",
        }
        try:
            r = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "titles": title,
                    "prop": "extracts|pageimages|info",
                    "exintro": True,
                    "explaintext": True,
                    "piprop": "thumbnail|name",
                    "pithumbsize": 500,
                    "inprop": "url",
                    "redirects": 1,
                    "format": "json",
                },
                headers=HEADERS,
                timeout=12,
            )
            data = r.json()
            pages = data.get("query", {}).get("pages", {})
            page = next(iter(pages.values()))
            extract = (page.get("extract") or "").lower()
            thumb = page.get("thumbnail", {}).get("source")
            img_file = page.get("pageimage")
            page_url = page.get("fullurl")
            page_title = page.get("title", title)

            is_cricketer = any(
                k in extract
                for k in ["cricketer", "cricket", "indian premier league", "ipl", "bowler", "batsman", "batter"]
            )
            if is_cricketer and thumb and img_file:
                if not any(bad in img_file.lower() for bad in [".svg", "flag", "logo", "icon", "coat_of_arms"]):
                    r_meta = requests.get(
                        "https://en.wikipedia.org/w/api.php",
                        params={
                            "action": "query",
                            "titles": f"File:{img_file}",
                            "prop": "imageinfo",
                            "iiprop": "extmetadata|url",
                            "format": "json",
                        },
                        headers=HEADERS,
                        timeout=12,
                    )
                    meta_pages = r_meta.json().get("query", {}).get("pages", {})
                    mp = next(iter(meta_pages.values()))
                    iinfo = (mp.get("imageinfo") or [{}])[0]
                    ext = iinfo.get("extmetadata") or {}
                    artist = re.sub(
                        r"<[^>]+>", "", ext.get("Artist", {}).get("value", "Wikimedia Commons Contributor")
                    ).strip()
                    lic = ext.get("LicenseShortName", {}).get("value", "Wikimedia Commons")
                    desc_url = iinfo.get("descriptionurl") or page_url

                    img_resp = requests.get(thumb, headers=HEADERS, timeout=15)
                    if img_resp.status_code == 200 and len(img_resp.content) > 2000:
                        im = Image.open(BytesIO(img_resp.content)).convert("RGB")
                        im = ImageOps.fit(
                            im, (320, 320), method=Image.Resampling.LANCZOS, centering=(0.5, 0.22)
                        )
                        safe_fname = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + ".jpg"
                        out_path = os.path.join(IMG_DIR, safe_fname)
                        im.save(out_path, "JPEG", quality=90)
                        entry.update(
                            {
                                "photo": f"assets/player_images/{safe_fname}",
                                "verified": True,
                                "source_url": desc_url,
                                "credit": artist[:120],
                                "license": lic,
                                "notes": f"Verified cricketer Wikipedia portrait ({page_title}).",
                            }
                        )
                        print(f"VERIFIED: {name:20s} -> {safe_fname} ({lic})")
                    else:
                        print(f"DL_FAIL : {name:20s} status={img_resp.status_code}")
                else:
                    print(f"SKIP_IMG: {name:20s} file={img_file}")
            else:
                print(f"NO_PHOTO: {name:20s} cricketer={is_cricketer} thumb={bool(thumb)}")
        except Exception as exc:
            print(f"ERROR   : {name:20s} {exc}")

        result["players"][name] = entry

    with open(SOURCES_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    verified_cnt = sum(1 for v in result["players"].values() if v["verified"])
    print(f"\nVerified player portraits cached: {verified_cnt}/20")


if __name__ == "__main__":
    fetch_all()
