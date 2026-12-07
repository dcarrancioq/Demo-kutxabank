"""Context / dependency diagrams as Mermaid source and PNG (Pillow) for embedding in DOCX."""
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _f(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


def _box(dr, xy, text, fill, outline, font, sub=None, subfont=None):
    dr.rounded_rectangle(xy, radius=10, fill=fill, outline=outline, width=2)
    x0, y0, x1, y1 = xy
    lines = _wrap(text, font, x1 - x0 - 16, dr)
    hh = sum(font.size + 4 for _ in lines) + ((subfont.size + 4) if sub else 0)
    y = (y0 + y1) / 2 - hh / 2
    for ln in lines:
        w = dr.textlength(ln, font=font)
        dr.text(((x0 + x1) / 2 - w / 2, y), ln, fill=(20, 30, 45), font=font)
        y += font.size + 4
    if sub:
        w = dr.textlength(sub, font=subfont)
        dr.text(((x0 + x1) / 2 - w / 2, y), sub, fill=(80, 90, 105), font=subfont)


def _wrap(text, font, width, dr):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if dr.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:3]


def context_png(path, center, inbound, outbound, externals, title):
    """center=(id,name); inbound/outbound=[(id,name)], externals=[(id,name)]."""
    rows = max(len(inbound), len(outbound), 1)
    W = 1600
    H = max(700, 140 + rows * 62 + 220)
    im = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    dr.text((30, 20), title, fill=(31, 58, 95), font=_f(24, True))
    f, fs = _f(14), _f(12)
    cx0, cx1 = 620, 980
    cy0 = 120 + rows * 62 / 2 - 60
    cbox = (cx0, cy0, cx1, cy0 + 120)
    dr.text((30, 70), "Consumidores internos (dependen de esta aplicación)", fill=(80, 90, 105), font=fs)
    dr.text((1180, 70), "Proveedores internos (usados por esta aplicación)", fill=(80, 90, 105), font=fs)

    def col(items, x0, x1, side):
        for i, (iid, nm) in enumerate(items[:30]):
            y = 100 + i * 62
            b = (x0, y, x1, y + 50)
            _box(dr, b, f"{iid} {nm}", (235, 242, 250), (90, 120, 160), fs)
            if side == "in":
                dr.line([(x1, y + 25), (cx0, (cbox[1] + cbox[3]) / 2)], fill=(120, 140, 170), width=1)
            else:
                dr.line([(cx1, (cbox[1] + cbox[3]) / 2), (x0, y + 25)], fill=(120, 140, 170), width=1)
                dr.polygon([(x0, y + 25), (x0 - 10, y + 20), (x0 - 10, y + 30)], fill=(120, 140, 170))
    col(inbound, 30, 420, "in")
    col(outbound, 1180, 1570, "out")
    _box(dr, cbox, f"{center[0]} {center[1]}", (255, 236, 200), (200, 130, 40), _f(16, True))
    ey = H - 150
    dr.text((30, ey - 30), "Sistemas externos y plataforma", fill=(80, 90, 105), font=fs)
    n = max(len(externals), 1)
    wbox = min(240, (W - 60) / n - 10)
    for i, (iid, nm) in enumerate(externals[:12]):
        x = 30 + i * (wbox + 10)
        b = (x, ey, x + wbox, ey + 80)
        _box(dr, b, nm, (232, 245, 233), (70, 140, 80), fs, iid, _f(10))
        dr.line([((cx0 + cx1) / 2, cbox[3]), (x + wbox / 2, ey)], fill=(110, 160, 110), width=1)
    im.save(path)


def mermaid_context(center, inbound, outbound, externals):
    def nid(x):
        return x.replace("-", "_")
    out = ["flowchart LR", f'  {nid(center[0])}["{center[0]} {center[1]}"]:::main']
    for iid, nm in inbound:
        out.append(f'  {nid(iid)}["{iid} {nm}"] --> {nid(center[0])}')
    for iid, nm in outbound:
        out.append(f'  {nid(center[0])} --> {nid(iid)}["{iid} {nm}"]')
    for iid, nm in externals:
        out.append(f'  {nid(center[0])} -.-> {nid(iid)}[("{nm}")]')
    out.append("  classDef main fill:#ffecc8,stroke:#c88228")
    return "\n".join(out) + "\n"


def mermaid_er(tables, fks):
    out = ["erDiagram"]
    for t in tables[:60]:
        cols = t.get("columns") or []
        out.append(f"  {t['name']} {{")
        for c in cols[:12]:
            typ = (c.get("type") or "unknown").split("(")[0].replace(" ", "_") or "unknown"
            out.append(f"    {typ} {c['name']}{' PK' if c.get('pk') else ''}")
        out.append("  }")
    for src, fk in fks[:150]:
        out.append(f"  {fk['ref_table']} ||--o{{ {src} : \"{fk.get('name') or 'fk'}\"")
    return "\n".join(out) + "\n"
