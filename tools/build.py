"""Rebuild the site files.

1. Puts the photo list (photos/library.json) into portfolio.html, the page published on Claude.
2. Writes index.html, the standalone copy for any web host: it has the saved photo choices
   (photos.json) built in and loads photos from the individual files in photos/full.

Run from anywhere:  python3 tools/build.py
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

lib = json.load(open("photos/library.json"))
keys = ("id", "folder", "name", "w", "h", "pdf", "s", "c", "k", "y", "pw", "ph")
lib_js = json.dumps([{k: x[k] for k in keys if k in x} for x in lib], separators=(",", ":"), ensure_ascii=False)

src = open("portfolio.html", encoding="utf-8").read()
src, n = re.subn(r"/\*__LIBRARY__\*/[^\n]*", lambda m: "/*__LIBRARY__*/" + lib_js + ";", src, count=1)
assert n == 1, "photo list marker missing from portfolio.html"
open("portfolio.html", "w", encoding="utf-8").write(src)

state = "{}"
if os.path.exists("photos.json"):
    state = json.dumps(json.load(open("photos.json")), separators=(",", ":"), ensure_ascii=False)
state = state.replace("<", "\\u003c")
page = src.replace("/*__PACKS__*/true", "/*__PACKS__*/false")
page = re.sub(r"/\*__STATE__\*/[^<]*", lambda m: "/*__STATE__*/" + state, page, count=1)
head = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
i = page.index("</style>") + len("</style>")
open("index.html", "w", encoding="utf-8").write(head + page[:i] + "\n</head>\n<body>" + page[i:] + "\n</body>\n</html>\n")
print(f"photo list: {len(lib)} photos | portfolio.html {len(src) // 1024} KB | index.html rebuilt")
