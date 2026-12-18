#!/usr/bin/env python3
"""Static facts about a module's 2-design.html (stdlib only). Usage: inspect_design.py path/to/2-design.html
Prints JSON. These are measurements, not verdicts: the review still needs judgement."""
import json, re, sys
from html.parser import HTMLParser

VOID = {"area","base","br","col","embed","hr","img","input","link","meta","source","track","wbr"}
STATE_WORDS = {"loading":r"loading|skeleton|spinner","empty":r"\bempty\b|no (meals|results|orders|items)|nothing (here|yet)",
  "error":r"\berror\b|something went wrong|failed|couldn.t","offline":r"offline|no network|no connection",
  "sync_badge":r"saved on phone|synced|tap to retry","cutoff":r"cutoff|changes close"}
REQ_RE = re.compile(r"\b(?:REQ-[A-Z]+-\d+|[A-Z]{1,2}-\d{2})\b")

def rgb(v):
    v = v.strip().lower()
    named = {"white":(255,255,255),"black":(0,0,0)}
    if v in named: return named[v]
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3,4): h = "".join(c*2 for c in h[:3])
        if len(h) >= 6: return tuple(int(h[i:i+2],16) for i in (0,2,4))
    m = re.match(r"rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)", v)
    if m: return tuple(int(x) for x in m.groups())
    return None

def lum(c):
    f = lambda x: (x/255)/12.92 if x/255 <= 0.03928 else (((x/255)+0.055)/1.055)**2.4
    return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2])

def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return round((la+0.05)/(lb+0.05), 2)

def parse_block(text, ctx):
    out, i, n = [], 0, len(text)
    while i < n:
        j = text.find("{", i)
        if j == -1: break
        pre, depth, k = text[i:j].strip(), 1, j+1
        while k < n and depth:
            depth += (text[k] == "{") - (text[k] == "}"); k += 1
        body = text[j+1:k-1]
        if pre.startswith(("@media","@supports")): out += parse_block(body, ctx+[pre])
        elif not pre.startswith("@"): out.append((ctx, pre, body))
        i = k
    return out

def decls(body): return {m.group(1): m.group(2).strip() for m in re.finditer(r"([\w-]+)\s*:\s*([^;]+)", body)}

def resolve(v, tokens, depth=0):
    if depth > 10: return v
    def rep(m):
        name, fb = m.group(1), m.group(2)
        return resolve(tokens.get(name, fb or ""), tokens, depth+1)
    return re.sub(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^)]*))?\)", rep, v)

class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.screens, self.cur = [], {}, None
        self.f = dict(lang=False, viewport=False, title=None, headings=[], imgs_no_alt=0, buttons_no_name=[], inputs_no_label=[],
                      resource_urls=[], external_links=[], inline_style_colors=0, styles=[], scripts=[], text=[])
        self.labels_for, self.inputs, self.btn = set(), [], None
    def start(self, tag, a):
        a = dict(a)
        if tag == "html" and a.get("lang"): self.f["lang"] = True
        if tag == "meta" and a.get("name") == "viewport": self.f["viewport"] = True
        if tag in "h1 h2 h3 h4 h5 h6".split(): self.f["headings"].append(int(tag[1]))
        if tag == "img" and "alt" not in a: self.f["imgs_no_alt"] += 1
        for k in ("src","href"):
            u = a.get(k, "")
            if re.match(r"(https?:)?//", u):
                (self.f["external_links"] if tag == "a" else self.f["resource_urls"]).append(u)
        if re.search(r"#[0-9a-fA-F]{3,8}\b|rgb\(", a.get("style","")): self.f["inline_style_colors"] += 1
        if tag == "label" and a.get("for"): self.labels_for.add(a["for"])
        if tag in ("input","select","textarea") and a.get("type") not in ("hidden","submit","button"):
            self.inputs.append((a, any(t == "label" for t, _ in self.stack)))
        if tag == "button": self.btn = {"a": a, "text": ""}
        sid = a.get("id", "")
        if self.cur is None and (sid.startswith("screen-") or "data-screen" in a):
            self.cur = {"id": sid or a["data-screen"], "text": "", "attrs": "", "buttons": 0, "primary": 0}
            self.screens[self.cur["id"]] = self.cur; return "screen"
        return None
    def handle_starttag(self, tag, attrs):
        mark = self.start(tag, attrs); a = dict(attrs)
        if self.cur:
            self.cur["attrs"] += " " + " ".join(f"{k}={v}" for k, v in attrs if v)
            if tag == "button" or a.get("role") == "button":
                self.cur["buttons"] += 1
                if "primary" in (a.get("class") or ""): self.cur["primary"] += 1
        if tag not in VOID: self.stack.append((tag, mark))
    def handle_startendtag(self, tag, attrs): self.start(tag, attrs)
    def handle_endtag(self, tag):
        if tag == "button" and self.btn:
            b = self.btn; self.btn = None
            if not b["text"].strip() and not (b["a"].get("aria-label") or b["a"].get("title") or b["a"].get("aria-labelledby")):
                self.f["buttons_no_name"].append(b["a"].get("id") or b["a"].get("class") or "button")
        while self.stack:
            t, mark = self.stack.pop()
            if mark == "screen": self.cur = None
            if t == tag: break
    def handle_data(self, d):
        top = self.stack[-1][0] if self.stack else ""
        if top == "style": self.f["styles"].append(d)
        elif top == "script": self.f["scripts"].append(d)
        elif top == "title": self.f["title"] = (self.f["title"] or "") + d
        else:
            self.f["text"].append(d)
            if self.cur: self.cur["text"] += " " + d
            if self.btn is not None: self.btn["text"] += d

def main(path):
    html = open(path, encoding="utf-8").read()
    p = P(); p.feed(html); f = p.f
    for a, in_label in p.inputs:
        if not (a.get("id") in p.labels_for or a.get("aria-label") or a.get("aria-labelledby") or in_label):
            f["inputs_no_label"].append(a.get("id") or a.get("name") or a.get("type", "input"))
    css = re.sub(r"/\*.*?\*/", "", "\n".join(f["styles"]), flags=re.S)
    rules = parse_block(css, [])
    dark_re = "prefers-color-scheme: dark"
    light, dark = {}, {}
    for ctx, sel, body in rules:
        if ":root" in sel or "data-theme" in sel:
            tgt = dark if any(dark_re in c for c in ctx) or 'data-theme="dark"' in sel else light
            tgt.update({k: v for k, v in decls(body).items() if k.startswith("--")})
    themes = {"light": light, "dark": {**light, **dark}}
    contrast, hard, tap, small_fonts = [], [], [], []
    color_props = ("color","background","background-color","border-color","border","fill","stroke")
    for ctx, sel, body in rules:
        if ":root" in sel or "data-theme" in sel: continue
        d = decls(body)
        for k, v in d.items():
            if k in color_props and re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", v): hard.append(f"{sel} {{{k}: {v}}}")
            if k == "font-size":
                m = re.fullmatch(r"(\d+(?:\.\d+)?)px", v)
                if m and float(m.group(1)) < 12: small_fonts.append(f"{sel}: {v}")
            if k in ("min-height","height") and re.search(r"button|btn|tap|input|select|chip", sel):
                m = re.fullmatch(r"(\d+(?:\.\d+)?)px", v)
                if m: tap.append({"selector": sel, "property": k, "px": float(m.group(1))})
        if "color" in d and ("background" in d or "background-color" in d):
            for tname, toks in themes.items():
                fg = rgb(resolve(d["color"], toks)); bg = rgb(resolve(d.get("background-color", d.get("background", "")), toks))
                if fg and bg: contrast.append({"selector": sel, "theme": tname, "ratio": ratio(fg, bg), "fg": d["color"], "bg": d.get("background-color", d.get("background"))})
    tokens_contrast = []
    for tname, toks in themes.items():
        bgs = [(k, rgb(resolve(v, toks))) for k, v in toks.items() if re.search(r"(^--|-)(bg|background|surface)\b", k)]
        bgs = [(k, c) for k, c in bgs if c]
        for k, v in toks.items():
            if re.search(r"(^--|-)(text|muted|fg|foreground)\b", k) and bgs and rgb(resolve(v, toks)):
                tokens_contrast.append({"token": k, "theme": tname, "against": bgs[0][0], "ratio": ratio(rgb(resolve(v, toks)), bgs[0][1])})
    js = "\n".join(f["scripts"]); alltext = " ".join(f["text"])
    hs = f["headings"]; skips = [(a, b) for a, b in zip(hs, hs[1:]) if b > a + 1]
    scr = {}
    for sid, s in p.screens.items():
        blob = (s["text"] + " " + s["attrs"]).lower()
        scr[sid] = {"states": [k for k, rx in STATE_WORDS.items() if re.search(rx, blob)],
                    "requirement_ids": sorted(set(REQ_RE.findall(s["text"] + s["attrs"]))),
                    "buttons": s["buttons"], "primary_buttons": s["primary"], "words": len(s["text"].split())}
    print(json.dumps({
        "file": path, "size_kb": round(len(html)/1024, 1), "title": (f["title"] or "").strip(),
        "has_lang": f["lang"], "has_viewport": f["viewport"], "screens": scr,
        "css": {"dark_mode": dark_re in css, "tokens_light": len(light), "tokens_dark": len(dark),
                "focus_style": bool(re.search(r":focus(-visible)?", css)), "outline_removed": len(re.findall(r"outline\s*:\s*(none|0)", css)),
                "animations": bool(re.search(r"@keyframes|animation\s*:|transition\s*:", html)), "reduced_motion": "prefers-reduced-motion" in css,
                "hard_coded_colors": hard[:15], "hard_coded_count": len(hard), "inline_style_colors": f["inline_style_colors"],
                "small_fonts": small_fonts, "tap_target_heights": tap, "css_external_urls": re.findall(r"url\(\s*['\"]?(https?:[^)'\"]+)", css) + re.findall(r"@import\s+[^;]*https?:[^;]+", css)},
        "contrast_below_4_5": [c for c in contrast if c["ratio"] < 4.5], "contrast_pairs_checked": len(contrast),
        "token_contrast_below_4_5": [c for c in tokens_contrast if c["ratio"] < 4.5], "token_pairs_checked": len(tokens_contrast),
        "a11y": {"images_without_alt": f["imgs_no_alt"], "buttons_without_name": f["buttons_no_name"], "inputs_without_label": f["inputs_no_label"], "heading_skips": skips},
        "external": {"resources": f["resource_urls"], "links": f["external_links"], "js_network": re.findall(r"\b(fetch|XMLHttpRequest|WebSocket)\b", js)},
        "js": {"browser_storage": sorted(set(re.findall(r"\b(localStorage|sessionStorage|indexedDB)\b", js)))},
        "content": {"lorem_ipsum": bool(re.search(r"lorem ipsum|dolor sit amet", alltext, re.I)), "placeholder_markers": len(re.findall(r"\b(TODO|TBD|FIXME|xxx)\b", alltext)),
                    "rupee_symbol_used": "₹" in alltext}}, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit("usage: inspect_design.py path/to/2-design.html")
    main(sys.argv[1])
