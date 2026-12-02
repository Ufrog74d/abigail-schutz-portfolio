"""Contact sheets for the photo picker that show each WHOLE photo (not cropped to a square).

photos/sheets/fit-N.jpg uses the same 10x10 positions as sheet-N.jpg (library "s"/"c"), but each
260px cell holds the full photo, centred on the page's light grey (--wall, #efeeeb).
Small cell images are cached in photos/thumb-fit/<id>.jpg. A sheet is rebuilt only when a cell
image is newer than it (or it is missing), and each rebuilt sheet is printed so it can be published.
Run after make_sheets_packs.py:  python3 tools/make_fit_sheets.py
"""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CELL = 260
lib = json.load(open("photos/library.json"))
os.makedirs("photos/thumb-fit", exist_ok=True)


def run(*a):
    subprocess.run(a, check=True, capture_output=True)


for s in sorted({x["s"] for x in lib}):
    members = sorted((x for x in lib if x["s"] == s), key=lambda x: x["c"])
    out = f"photos/sheets/fit-{s}.jpg"
    newest = 0
    for x in members:
        t = f"photos/thumb-fit/{x['id']}.jpg"
        if not os.path.exists(t):
            run("ffmpeg", "-v", "error", "-y", "-i", f"photos/full/{x['id']}.jpg", "-vf",
                f"scale={CELL}:{CELL}:force_original_aspect_ratio=decrease,setsar=1,"
                f"pad={CELL}:{CELL}:(ow-iw)/2:(oh-ih)/2:color=0xefeeeb", "-q:v", "3", t)
        newest = max(newest, os.path.getmtime(t))
    if os.path.exists(out) and os.path.getmtime(out) >= newest:
        continue
    args, layout = [], []
    for x in members:
        args += ["-i", f"photos/thumb-fit/{x['id']}.jpg"]
        layout.append(f"{x['c'] % 10 * CELL}_{x['c'] // 10 * CELL}")
    full = CELL * 10
    if len(members) == 1:
        vf = f"[0:v]pad={full}:{full}:0:0:0xefeeeb"
    else:
        vf = "".join(f"[{i}:v]" for i in range(len(members))) + \
             f"xstack=inputs={len(members)}:layout={'|'.join(layout)}:fill=0xefeeeb,pad={full}:{full}:0:0:0xefeeeb"
    run("ffmpeg", "-v", "error", "-y", *args, "-filter_complex", vf, "-frames:v", "1", "-q:v", "4", out)
    print(out)
