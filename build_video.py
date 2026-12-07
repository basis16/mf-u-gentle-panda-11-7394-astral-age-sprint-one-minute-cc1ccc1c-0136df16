#!/usr/bin/env python3
"""Build Astral Age Sprint — a 48 s vertical pilot (1080x1920, H.264 + AAC).

Original stills (AI-generated for this entry, consistent 80s New Age space
magic style, original hooded traveller Lyra in a violet star-embroidered
cloak) live in assets/*.webp. Each of the 8 six-second shots is a distinct
Ken Burns framing of a still — different zoom range, pan direction and crop
centre — plus its own title card text, so every sampled still is a different
frame of a shot that actually plays. Audio is an original synthesized
ambient pad (layered sine tones + filtered noise, no borrowed music).
Requires only ffmpeg/ffprobe on PATH. Usage: python3 build_video.py
"""
import subprocess, sys, os

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FPS, SHOT = 25, 6  # 8 shots x 6 s = 48 s

# (asset, zoom_start, zoom_end, pan, extra_filter, title, subtitle)
# pan: "in" (zoom to centre), "up", "down", "left", "right"
SHOTS = [
    ("a-cliff.webp", 1.00, 1.18, "up",   "", "ASTRAL AGE", "a pilot in star magic"),
    ("b-orb.webp",   1.18, 1.00, "down", "", "THE ORB WAKES", "Lyra hears the stars"),
    ("c-temple.webp", 1.00, 1.16, "up",  "", "THE STAR GATE", "a stairway between worlds"),
    ("d-forest.webp", 1.05, 1.20, "right", "", "THE MUSHROOM WOOD", "with Pip, the star-fox"),
    ("b-orb.webp",   1.35, 1.12, "left", "eq=saturation=1.15", "STAR MAGIC", "the orb answers her"),
    ("c-temple.webp", 1.30, 1.10, "down", "", "THE CRYSTAL TEMPLE", "the gate is open"),
    ("d-forest.webp", 1.25, 1.05, "up",  "", "TWO MOONS", "the wood remembers"),
    ("a-cliff.webp", 1.22, 1.02, "down", "eq=saturation=1.12:brightness=0.04", "SHE RETURNS", "ASTRAL AGE — coming soon"),
]

def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)

def esc(text):
    return text.replace("'", r"\'").replace(":", r"\:")

def shot_filter(zoom0, zoom1, pan, extra, title, sub):
    n = FPS * SHOT - 1  # last frame index
    zoom = f"{zoom0}+({zoom1}-{zoom0})*on/{n}"
    # pan: move the zoom window across the frame over the shot
    if pan == "up":
        x, y = "(iw-iw/zoom)/2", f"(ih-ih/zoom)*on/{n}"
        # note: y above pans down in image coords; for "up" use reversed below
        y = f"(ih-ih/zoom)*(1-on/{n})"
    elif pan == "down":
        x, y = "(iw-iw/zoom)/2", f"(ih-ih/zoom)*on/{n}"
    elif pan == "left":
        x, y = f"(iw-iw/zoom)*(1-on/{n})", "(ih-ih/zoom)/2"
    elif pan == "right":
        x, y = f"(iw-iw/zoom)*on/{n}", "(ih-ih/zoom)/2"
    else:
        x, y = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    zp = (f"scale=1728:3072,zoompan=z='{zoom}':x='{x}':y='{y}':"
          f"d={FPS*SHOT}:s=1080x1920:fps={FPS}")
    parts = [zp, "format=yuv420p"]
    if extra:
        parts.append(extra)
    # Title in the top third (clear of the main subject), subtitle below it.
    for i, (txt, size, yy) in enumerate([(title, 54, 150), (sub, 30, 225)]):
        parts.append(
            f"drawtext=fontfile={FONT}:text='{esc(txt)}':fontsize={size}:"
            f"fontcolor=white:x=(w-text_w)/2:y={yy}:"
            f"box=1:boxcolor=black@0.45:boxborderw=18")
    return ",".join(parts)

def main():
    tmp = os.path.join(ROOT, ".build")
    os.makedirs(tmp, exist_ok=True)
    segs = []
    for i, (asset, z0, z1, pan, extra, title, sub) in enumerate(SHOTS):
        seg = os.path.join(tmp, f"seg{i}.mp4")
        segs.append(seg)
        if os.path.exists(seg):
            continue
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i",
             os.path.join(ASSETS, asset), "-vf", shot_filter(z0, z1, pan, extra, title, sub),
             "-t", str(SHOT), "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-r", str(FPS), seg])
    # Original synthesized ambient: low sine pad (A2+E3+A3) + slow shimmer.
    audio = os.path.join(tmp, "audio.m4a")
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "sine=frequency=110:duration=48",
         "-f", "lavfi", "-i", "sine=frequency=164.81:duration=48",
         "-f", "lavfi", "-i", "sine=frequency=220:duration=48",
         "-f", "lavfi", "-i", "sine=frequency=329.63:duration=48",
         "-f", "lavfi", "-i", "anoisesrc=color=pink:duration=48",
         "-filter_complex",
         "[0]volume=0.16[a];[1]volume=0.12[b];[2]volume=0.10[c];"
         "[3]volume=0.05,tremolo=f=0.15:d=0.6[d];"
         "[4]lowpass=f=800,volume=0.03[e];"
         "[a][b][c][d][e]amix=inputs=5:normalize=0,"
         "afade=t=in:st=0:d=3,afade=t=out:st=45:d=3,volume=0.9",
         "-t", "48", "-c:a", "aac", "-b:a", "128k", audio])
    inputs, filt = [], ""
    for i, seg in enumerate(segs):
        inputs += ["-i", seg]
    inputs += ["-i", audio]
    filt = "".join(f"[{i}:v]" for i in range(8)) + f"concat=n=8:v=1:a=0[v]"
    run(["ffmpeg", "-v", "error", "-y", *inputs,
         "-filter_complex", filt, "-map", "[v]", "-map", "8:a",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
         "-t", "48", os.path.join(ROOT, "video.mp4")])
    print("Wrote video.mp4 (48 s, 1080x1920)")

if __name__ == "__main__":
    main()
