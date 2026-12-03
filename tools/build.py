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
# 3. artifact.html: the Claude editor page as a complete document (the page Claude publishes as index.html).
#    Same page as portfolio.html, wrapped in the skeleton the editor has always been served in.
skeleton = ('<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
            'html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}'
            'img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>\n')
open("artifact.html", "w", encoding="utf-8").write(skeleton + src.rstrip("\n") + "\n\n</body></html>\n")
print(f"photo list: {len(lib)} photos | portfolio.html {len(src) // 1024} KB | index.html and artifact.html rebuilt")
