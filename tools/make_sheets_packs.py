"""Give newly added photos a thumbnail (contact sheet) and a full-size pack. Only new photos are touched.

Contact sheets: photos/sheets/sheet-N.jpg, 10x10 grid of 200px squares (cached in photos/thumb/<id>.jpg).
Packs: photos/packs/p-K.jpg, two photos of similar width stacked vertically, max side 1600.
Prints the sheet and pack files that changed, so only those need publishing.
"""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
lib = json.load(open("photos/library.json"))
even = lambda v: int(v) // 2 * 2


def run(*a):
    subprocess.run(a, check=True, capture_output=True)


# --- contact sheets ---
used = [x["s"] * 100 + x["c"] for x in lib if "s" in x]
nxt = max(used) + 1 if used else 0
sheets = set()
for x in lib:
    if "s" not in x:
        x["s"], x["c"] = divmod(nxt, 100)
        nxt += 1
        sheets.add(x["s"])
os.makedirs("photos/thumb", exist_ok=True)
for s in sorted(sheets):
    members = sorted((x for x in lib if x["s"] == s), key=lambda x: x["c"])
    for x in members:
        sq = f"photos/thumb/{x['id']}.jpg"
        if not os.path.exists(sq):
            run("ffmpeg", "-v", "error", "-y", "-i", f"photos/full/{x['id']}.jpg", "-vf",
                "scale=200:200:force_original_aspect_ratio=increase,crop=200:200", "-q:v", "3", sq)
    args, layout = [], []
    for x in members:
        args += ["-i", f"photos/thumb/{x['id']}.jpg"]
        layout.append(f"{x['c'] % 10 * 200}_{x['c'] // 10 * 200}")
    if len(members) == 1:
        vf = "[0:v]pad=2000:2000:0:0:white"
    else:
        vf = "".join(f"[{i}:v]" for i in range(len(members))) + \
             f"xstack=inputs={len(members)}:layout={'|'.join(layout)}:fill=white,pad=2000:2000:0:0:white"
    run("ffmpeg", "-v", "error", "-y", *args, "-filter_complex", vf, "-frames:v", "1", "-q:v", "3",
        f"photos/sheets/sheet-{s}.jpg")
    print(f"photos/sheets/sheet-{s}.jpg")

# --- packs ---
def fitted(x):
    sc = min(1, 1600 / max(x["w"], x["h"]))
    return x["w"] * sc, x["h"] * sc

new = sorted((x for x in lib if "k" not in x), key=lambda x: fitted(x)[0])
k = max((x["k"] for x in lib if "k" in x), default=-1) + 1
os.makedirs("photos/packs", exist_ok=True)
for i in range(0, len(new), 2):
    pair = new[i:i + 2]
    W = even(min(fitted(x)[0] for x in pair))
    y, chains, ins = 0, [], []
    for j, x in enumerate(pair):
        h = even(W * x["h"] / x["w"])
        x.update(k=k, y=y, pw=W, ph=h)
        y += h
        ins += ["-i", f"photos/full/{x['id']}.jpg"]
        chains.append(f"[{j}:v]scale={W}:{h},setsar=1[v{j}]")
    vf = ";".join(chains) + (";[v0][v1]vstack=inputs=2" if len(pair) == 2 else "")
    if len(pair) == 1:
        vf = vf.replace("[v0]", "")
    run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", vf, "-frames:v", "1", "-q:v", "4",
        f"photos/packs/p-{k}.jpg")
    print(f"photos/packs/p-{k}.jpg")
    k += 1

json.dump(lib, open("photos/library.json", "w"), indent=0, ensure_ascii=False)
