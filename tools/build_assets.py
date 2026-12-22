"""Copy and optimise the site's images and clips from the game's Steam material.

Sources are only read, never changed:
  D:/AgentsTemp/Snowfolk/steam_v7/                            (all clips and gallery 04, 11, 13a with the ice score bar)
  D:/Important/Games/FlurryFray/Steam/Result_v3/screenshots/  (gallery 01-07, SS-1101)
  D:/AgentsTemp/Snowfolk/screenshots_new/                     (gallery 12, SS-1137)
  D:/Important/Games/FlurryFray/Steam/Result_v1/png/          (owner's Steam art)
Card clips (SS-1133) come from the game's worktrees while those exist and are
kept in D:/AgentsTemp/Snowfolk/steam_v7/mp4_nofade/ (see clip_source).

    python tools/build_assets.py                     # everything
    python tools/build_assets.py stolen_snowman blower_panic   # only these clips / shots

A clip was re-shot: run the second line with its name, nothing else to edit.
Needs Pillow (with webp) and ffmpeg on PATH. Rerun after the Steam art changes.
"""
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
# SS-612: the art folder was renamed Result -> Result_v1 (Result_v2 holds clips and shots).
STEAM = Path("D:/Important/Games/FlurryFray/Steam/Result_v1/png")
LOGO = Path("D:/Important/Games/FlurryFray/Steam/Result_v2/flurry_fray_logo_cold.png")   # cold rim, no pink light

IMG = ROOT / "img"
VID = ROOT / "video"

# Loops: site name -> source clip. SS-1136: the cards are the Steam v6 stories;
# the intro (tree_theft_cocoa) and split4_fire stay from Steam v3.
# No clip may show the snow cannon.
V7 = Path("D:/AgentsTemp/Snowfolk/steam_v7/mp4_nofade")
CLIPS = {
    "tree_theft_cocoa": V7 / "04_tree_theft_cocoa.mp4",   # intro, big
    "split4_fire": V7 / "05_split4_fire.mp4",
}
# Card clips, site name -> take name. The site loops the takes WITHOUT the dark
# edges: the "_fade" versions in steam_v6/mp4_steam are for the Steam page only.
V6 = {
    "stolen_snowman": "04_stolen_snowman",
    "flamethrower_chase": "01_flamethrower_chase",
    "star_hijack": "02_star_hijack",
    "blower_panic": "03_blower_panic",
    "wild_snowman": "05_wild_snowman",
}
V6_DIR = Path("D:/AgentsTemp/Snowfolk/steam_v7")   # reshot with the ice score bar
WORKTREES = Path("C:/Projects/Godot/Snowfolk/.claude/worktrees")

# Gallery: site name -> source, in display order. SS-1136: ten shots, the first
# two are shown large, so the grid stays even at 4 and at 2 columns.
SHOTS_V5 = Path("D:/Important/Games/FlurryFray/Steam/Result_v3/screenshots")
SHOTS_V7 = Path("D:/AgentsTemp/Snowfolk/steam_v7/screenshots")
SHOTS_NEW = Path("D:/AgentsTemp/Snowfolk/screenshots_new")
SHOTS = {
    "01_thief": SHOTS_V5 / "01_thief.png",
    "02_shovel": SHOTS_V5 / "02_shovel.png",
    "03_burning": SHOTS_V5 / "03_burning.png",
    "04_siege": SHOTS_V7 / "04_siege.png",
    "05_lineup": SHOTS_V5 / "05_lineup.png",
    "11_split4": SHOTS_V7 / "11_split4.png",
    "12_wild_snowman": SHOTS_NEW / "12_wild_snowman.png",
    "13_gift_glove": SHOTS_V7 / "13a_gift_glove.png",
    "06_cozy": SHOTS_V5 / "06_cozy.png",      # the truce and its end stay side by side
    "07_brawl": SHOTS_V5 / "07_brawl.png",
}


def clip_source(take):
    """The newest take without the fade; a worktree take is kept in V6_DIR."""
    kept = V6_DIR / "mp4_nofade" / f"{take}.mp4"
    fresh = sorted(WORKTREES.glob(f"*/artifacts/steam_v6/mp4/{take}.mp4"),
                   key=lambda p: p.stat().st_mtime)
    if fresh and (not kept.exists() or fresh[-1].stat().st_mtime > kept.stat().st_mtime + 1):
        kept.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fresh[-1], kept)
        print(f"{take}: new take from {fresh[-1]}")
    if not kept.exists():
        raise SystemExit(f"{take}: no take without the fade; put one at {kept}")
    steam = V6_DIR / "mp4_steam" / f"{take}_fade.mp4"
    if steam.exists() and not same_take(kept, steam):
        print(f"WARNING {take}: {steam} shows another take, "
              f"put the matching clip without the fade at {kept}")
    return kept


def same_take(plain, faded):
    """Compare the middle of the frame, which the dark edges do not touch."""
    log = subprocess.run(["ffmpeg", "-v", "info", "-i", str(plain), "-i", str(faded), "-lavfi",
                          "[0]scale=in_range=pc:out_range=tv,crop=900:300[a];"
                          "[1]crop=900:300[b];[a][b]psnr", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"min:([\d.]+|inf)", log)
    return bool(m) and float(m.group(1)) > 35


def webp(im, path, width=None, q=82):
    im = im.copy()
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=q, method=6)


def main(only=()):
    if only:
        unknown = set(only) - set(SHOTS) - set(CLIPS) - set(V6)
        if unknown:
            raise SystemExit(f"not a clip or a shot: {sorted(unknown)}")
    else:
        key_art()
    for name, src in SHOTS.items():
        if only and name not in only:
            continue
        im = Image.open(src).convert("RGB")
        webp(im, IMG / "shots" / f"{name}.webp", 1920, 85)
        webp(im, IMG / "shots" / f"{name}-640.webp", 640, 78)

    VID.mkdir(exist_ok=True)
    for name in [*CLIPS, *V6]:
        if only and name not in only:
            continue
        src = CLIPS[name] if name in CLIPS else clip_source(V6[name])
        # The Steam clips are full range; the web gets limited range BT.709,
        # no audio, moov atom first so it starts at once.
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an",
                        "-map_metadata", "-1",
                        "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p,setsar=1",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "25",
                        "-profile:v", "high", "-color_range", "tv",
                        "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-colorspace", "bt709", "-movflags", "+faststart",
                        str(VID / f"{name}.mp4")], check=True)
        # Poster: the clip's first frame, so nothing jumps when it starts.
        png = VID / f"{name}.poster.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(VID / f"{name}.mp4"),
                        "-frames:v", "1", str(png)], check=True)
        webp(Image.open(png).convert("RGB"), VID / f"{name}.webp", 1170, 76)
        png.unlink()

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

    logo = Image.open(LOGO).convert("RGBA")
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
