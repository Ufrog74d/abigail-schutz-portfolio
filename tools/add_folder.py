"""Add a folder of photos (and its subfolders) to the photo picker.

    python3 tools/add_folder.py "<folder>" <id-prefix> "<picker label>" [compare-folder ...]

- Each subfolder becomes its own picker folder: "<label> / <subfolder>".
- Exact copies (same file bytes) of photos in the compare folders, or of each other, are skipped.
- Photos are converted to JPEG (max 1800 px) and re-encoded with ffmpeg so the camera's
  rotation flag is baked into the pixels (otherwise photos show up sideways or stretched).
- New entries are appended to photos/library.json. Afterwards run make_sheets.py, make_packs.py, build.py.
"""
import hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
IMG = {".jpg", ".jpeg", ".png", ".heic", ".pdf", ".tif", ".tiff", ".webp"}
FIX = {"Stage Makeuo": "Stage Makeup"}

src, prefix, label, *compare = sys.argv[1:]


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def dims(p):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", p], capture_output=True, text=True).stdout
    return int(re.search(r"pixelWidth: (\d+)", out)[1]), int(re.search(r"pixelHeight: (\d+)", out)[1])


seen = set()
for top in compare:
    for root, _, files in os.walk(top):
        for f in files:
            if os.path.splitext(f)[1].lower() in IMG:
                seen.add(md5(os.path.join(root, f)))

lib = json.load(open("photos/library.json"))
ids = {x["id"] for x in lib}
added = skipped = 0
for root, dirs, files in os.walk(src):
    dirs.sort()
    sub = os.path.relpath(root, src)
    sub = "" if sub == "." else " / ".join(FIX.get(s.strip(), s.strip()) for s in sub.split(os.sep))
    folder = f"{label} / {sub}" if sub else label
    for f in sorted(files):
        ext = os.path.splitext(f)[1].lower()
        if ext not in IMG or f.startswith("."):
            continue
        p = os.path.join(root, f)
        h = md5(p)
        if h in seen:
            skipped += 1
            continue
        seen.add(h)
        base = slug(f"{prefix} {sub} {os.path.splitext(f)[0]}")
        pid, n = base, 2
        while pid in ids:
            pid, n = f"{base}-{n}", n + 1
        ids.add(pid)
        out = f"photos/full/{pid}.jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "78", "-Z", "1800", p, "--out", out],
                       check=True, capture_output=True)
        tmp = out + ".tmp.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-q:v", "2", tmp], check=True)
        os.replace(tmp, out)
        w, h2 = dims(out)
        lib.append({"id": pid, "folder": folder, "name": f, "w": w, "h": h2, "pdf": ext == ".pdf"})
        added += 1
        print(f"  {folder}: {f} -> {w}x{h2}")

json.dump(lib, open("photos/library.json", "w"), indent=0, ensure_ascii=False)
print(f"added {added}, skipped {skipped} exact copies, library now {len(lib)}")
