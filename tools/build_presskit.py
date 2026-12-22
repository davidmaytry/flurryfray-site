"""Build presskit.zip in the site root.

    python tools/build_presskit.py

SS-1136: the kit is built here again (from SS-1023 to SS-1136 it was a copy of
the outreach kit): the logo, capsules and key art as before, the ten gallery
screenshots in full size (SHOTS in build_assets.py) and the new fact sheet.

Studio name, website and contact come from js/config.js (the one place they
live), so after changing them there, rerun this script. Sources are only read.
Pictures are saved again from pixels alone, so no EXIF or text chunks get in,
and every file carries the same neutral date.
"""
import io
import re
import zipfile
from pathlib import Path

from PIL import Image

from build_assets import SHOTS, STEAM

ROOT = Path(__file__).resolve().parent.parent
KIT = "Flurry_Fray_Press_Kit"
DATE = (2026, 12, 21, 0, 0, 0)

FILES = {
    "logo/flurry_fray_logo.png": "library_logo.png",
    "logo/flurry_fray_icon_512.png": "shortcut_icon_512x512.png",
    "capsules/header_capsule_920x430.png": "header_capsule_920x430.png",
    "capsules/main_capsule_1232x706.png": "main_capsule_1232x706.png",
    "capsules/library_capsule_600x900.png": "library_capsule_600x900.png",
    "capsules/vertical_capsule_748x896.png": "vertical_capsule_748x896.png",
}


def config():
    text = (ROOT / "js" / "config.js").read_text(encoding="utf-8")
    get = lambda key: re.search(key + r':\s*"([^"]*)"', text).group(1)
    app = re.search(r"steamAppId:\s*(\d+)", text).group(1)
    return get("studio"), get("email"), app


def factsheet(studio, email, app):
    return f"""FLURRY FRAY - FACT SHEET

Developer:            {studio}
Genre:                Team-based snowball fighting party game
Platform:             PC (Steam)
Release date:         March 9, 2027
Free demo:            February 8, 2027
Local multiplayer:    Split-screen for up to 4 players
Network multiplayer:  Online with Steam friends and LAN
Single-player:        Matches against bots
Controller support:   Full controller support
Steam Deck:           Playable on Steam Deck
Engine:               Godot
Steam App ID:         {app}

ABOUT THE GAME

Flurry Fray is a team snowball fight for up to four local players, with online
multiplayer and bots. Teams compete to decorate their Christmas tree first or
put out the opposing team's campfire. Players can steal decorations, build
snowmen, set traps and use equipment ranging from shovels to flamethrowers.

ABOUT THE TEAM

Flurry Fray is made by a two-person indie team. The developer handles
programming, and his girlfriend creates the 3D models and animations.

LINKS AND CONTACT

Website:    https://flurryfray.davidmaytry.com/
Steam:      https://store.steampowered.com/app/{app}/
Press kit:  https://flurryfray.davidmaytry.com/presskit.zip
Discord:    https://discord.gg/5TSvHTVxs7
Contact:    {email}

CONTENTS

  logo/         transparent logo, app icon
  capsules/     Steam capsule art
  key_art/      key art without text, 3840x1240
  screenshots/  1920x1080 in-game screenshots

You may use these files to write about, stream or review Flurry Fray.
"""


def png(path):
    im = Image.open(path)
    im.info.clear()
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def main():
    out = ROOT / "presskit.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        def add(name, data):
            info = zipfile.ZipInfo(f"{KIT}/{name}", DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)

        add("fact_sheet.txt", factsheet(*config()).replace("\n", "\r\n").encode("utf-8"))
        for name, src in FILES.items():
            add(name, png(STEAM / src))
        buf = io.BytesIO()
        Image.open(STEAM / "library_hero_3840x1240.png").convert("RGB").save(
            buf, "JPEG", quality=90, optimize=True)
        add("key_art/flurry_fray_key_art_3840x1240.jpg", buf.getvalue())
        for i, (name, src) in enumerate(SHOTS.items(), 1):
            title = name.split("_", 1)[1]
            add(f"screenshots/flurry_fray_{i:02d}_{title}.png", png(src))
    mb = out.stat().st_size / 1e6
    # Keep the size on the download button honest.
    page = ROOT / "index.html"
    html = page.read_text(encoding="utf-8")
    html = re.sub(r"(<span data-zip-size>)[^<]*(</span>)", rf"\g<1>{mb:.0f} MB\g<2>", html)
    page.write_text(html, encoding="utf-8", newline="\n")  # SS-612: keep LF on Windows
    print(out, round(mb, 1), "MB")


if __name__ == "__main__":
    main()
