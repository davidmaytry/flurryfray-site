"""Copy and optimise the site's images and clips from the game's Steam material.

Sources are only read, never changed:
  C:/Projects/Godot/Snowfolk/_context/steam/description/  (clips)
  D:/Important/Games/FlurryFray/Steam/Result_v1/png/      (owner's Steam art)
  D:/Important/Games/FlurryFray/Outreach/.../Flurry_Fray_Press_Kit/screenshots/  (gallery)

    python tools/build_assets.py                     # everything
    python tools/build_assets.py loot 01_shovel_backstab  # only these clips / shots

Needs Pillow (with webp) and ffmpeg on PATH. Rerun after the Steam art changes.
"""
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DESC = Path("C:/Projects/Godot/Snowfolk/_context/steam/description")
# SS-612: the art folder was renamed Result -> Result_v1 (Result_v2 holds clips and shots).
STEAM = Path("D:/Important/Games/FlurryFray/Steam/Result_v1/png")

IMG = ROOT / "img"
VID = ROOT / "video"

# Feature loops (and the big warming loop). Order does not matter here.
# SS-523: the page now shows video/warming_dusk.* (shot separately at dusk);
# SS-612: "warming" (the old daylight loop) is off the list, and so is "split":
# the page keeps the SS-532 dusk take, while media/split.mp4 is now the daylight
# re-shoot (SS-570). loot is the 29.10 re-shoot with the new flamethrower fire.
CLIPS = ["volley", "fire", "snowman", "tree", "loot"]
# Gallery, in display order. SS-1023: the Steam screenshots (new snow look),
# 12 of the 15 in Steam order - the grid stays even at 4, 3 and 2 columns.
# Left out as near repeats: 02 (same crowd and camera as 01), 12 (same snow-block
# wall and flamethrower as 07), 13 (reads poorly as a thumbnail; 14 is the same spot).
# Site names drop the "flurry_fray_" prefix: img/shots/01_shovel_backstab.webp.
SHOT_SRC = Path("D:/Important/Games/FlurryFray/Outreach/trailer_v6_2026-12/"
                "для_диска/Flurry_Fray_Press_Kit/screenshots")
SHOTS = ["01_shovel_backstab", "03_molotov_snowman", "04_theft_toy_knocked",
         "05_cocoa_for_toy", "06_two_roads_tree_or_fire", "07_block_wall_flamethrower",
         "08_blower_buries_fire", "09_fire_buried_blues_frozen", "10_fuel_fire_and_blower",
         "11_splitscreen_4", "14_ice_bomb", "15_customization"]


def webp(im, path, width=None, q=82):
    im = im.copy()
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=q, method=6)


def main(only=()):
    if only:
        unknown = set(only) - set(SHOTS) - set(CLIPS)
        if unknown:
            raise SystemExit(f"not in SHOTS or CLIPS: {sorted(unknown)}")
    else:
        key_art()
    for name in SHOTS:
        if only and name not in only:
            continue
        im = Image.open(SHOT_SRC / f"flurry_fray_{name}.png").convert("RGB")
        webp(im, IMG / "shots" / f"{name}.webp", 1920, 85)
        webp(im, IMG / "shots" / f"{name}-640.webp", 640, 78)

    VID.mkdir(exist_ok=True)
    for name in CLIPS:
        if only and name not in only:
            continue
        src = DESC / "media" / f"{name}.mp4"
        # Same picture, no audio track, moov atom first so it starts at once.
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c", "copy",
                        "-an", "-map_metadata", "-1", "-movflags", "+faststart",
                        str(VID / f"{name}.mp4")], check=True)
        still = Image.open(DESC / "media" / f"{name}.png").convert("RGB")
        webp(still, VID / f"{name}.webp", 1170, 76)

    print("done")


def key_art():
    hero = Image.open(STEAM / "library_hero_3840x1240.png").convert("RGB")
    webp(hero, IMG / "hero-2400.webp", 2400, 80)
    webp(hero, IMG / "hero-1280.webp", 1280, 80)
    # Phones get a taller crop around the kids instead of a thin strip.
    w, h = hero.size
    cw = h
    left = round(w * 0.45) - cw // 2
    webp(hero.crop((left, 0, left + cw, h)), IMG / "hero-mobile.webp", 900, 80)

    logo = Image.open(STEAM / "library_logo.png").convert("RGBA")
    webp(logo, IMG / "logo.webp", 900, 88)

    # Open Graph / Twitter card: 1200x630 from the main capsule.
    cap = Image.open(STEAM / "main_capsule_1232x706.png").convert("RGB")
    cap = cap.resize((1200, round(cap.height * 1200 / cap.width)), Image.LANCZOS)
    top = (cap.height - 630) // 2
    cap.crop((0, top, 1200, top + 630)).save(IMG / "og.jpg", quality=86, optimize=True)

    icon = Image.open(STEAM / "shortcut_icon_512x512.png").convert("RGBA")
    icon.resize((180, 180), Image.LANCZOS).save(IMG / "apple-touch-icon.png", optimize=True)
    icon.resize((192, 192), Image.LANCZOS).save(IMG / "icon-192.png", optimize=True)
    icon.save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
