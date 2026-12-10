"""Tema DOCX profesional para los SDD: portada y contraportada, partes, índice con páginas,
cabeceras y pies, tablas con estilo, fichas de requisito, KPIs, avisos, gráficos (matplotlib) y esquemas (Graphviz)."""
import re
import subprocess
from pathlib import Path

from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFilter

from docx_builder import Doc, clean

NAVY, NAVY2, INK, GREY, LIGHT, LINE = "0B1F3A", "132C52", "1A2233", "5E6B7F", "F3F5F9", "D9DEE7"
TEAL, BLUE, VIOLET, AMBER, CORAL, GREEN = "00A89D", "1E7BD8", "6E5BD6", "F2A900", "E84E3C", "86BC25"
PALETTE = [TEAL, BLUE, VIOLET, AMBER, CORAL, GREEN, "3FA7D6", "9B8AE6"]
FONT = "Calibri"
CARLITO = "/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf"
CARLITO_B = "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf"
A4 = (Cm(21.0), Cm(29.7))


def rgb(h):
    return RGBColor.from_string(h)


def tint(h, f):
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "".join(f"{int(c + (255 - c) * f):02X}" for c in (r, g, b))


# ---------------------------------------------------------------- XML helpers
def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    for e in tcPr.findall(qn("w:shd")):
        tcPr.remove(e)
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), fill)
    tcPr.append(s)


def cell_border(cell, **sides):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for side, (sz, color) in sides.items():
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single" if sz else "nil")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)


def table_borders(t, color=LINE, sz=4, inside=True, outer=True):
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        on = (inside if side.startswith("inside") else outer) and not (side in ("left", "right", "insideV") and inside == "h")
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single" if on else "nil")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def cell_margins(t, top=60, bottom=60, left=100, right=100):
    tblPr = t._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tblPr.append(m)


def para_border(p, side="bottom", sz=12, color=TEAL, space=4):
    pPr = p._p.get_or_add_pPr()
    b = pPr.find(qn("w:pBdr"))
    if b is None:
        b = OxmlElement("w:pBdr")
        pPr.append(b)
    e = OxmlElement(f"w:{side}")
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), str(space))
    e.set(qn("w:color"), color)
    b.append(e)


def style_border(style, side="bottom", sz=12, color=TEAL, space=4):
    pPr = style.element.get_or_add_pPr()
    b = OxmlElement("w:pBdr")
    e = OxmlElement(f"w:{side}")
    for k, v in (("val", "single"), ("sz", sz), ("space", space), ("color", color)):
        e.set(qn(f"w:{k}"), str(v))
    b.append(e)
    pPr.append(b)


def field(run, code):
    for kind, txt in (("begin", None), (None, code), ("separate", None), (None, "1"), ("end", None)):
        if kind:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
        elif txt == code:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = f" {code} "
        else:
            e = OxmlElement("w:t")
            e.text = txt
        run._r.append(e)


def keep_with_next(p):
    p.paragraph_format.keep_with_next = True


def no_split_rows(t):
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        e = OxmlElement("w:cantSplit")
        e.set(qn("w:val"), "true")
        trPr.append(e)


def set_widths(t, widths_cm):
    t.autofit = False
    tblPr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    tw = tblPr.find(qn("w:tblW"))
    if tw is None:
        tw = OxmlElement("w:tblW")
        tblPr.append(tw)
    tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
    tw.set(qn("w:type"), "dxa")
    grid = t._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths_cm):
        gc.set(qn("w:w"), str(int(w * 567)))
    for row in t.rows:
        tcs = row._tr.findall(qn("w:tc"))
        if len(tcs) != len(widths_cm):
            continue
        for tc, w in zip(tcs, widths_cm):
            tcPr = tc.get_or_add_tcPr()
            e = tcPr.find(qn("w:tcW"))
            if e is None:
                e = OxmlElement("w:tcW")
                tcPr.insert(0, e)
            e.set(qn("w:w"), str(int(w * 567)))
            e.set(qn("w:type"), "dxa")


def auto_widths(headers, rows, total):
    n = len(headers)
    sample = rows[:200]
    lens = []
    for i in range(n):
        vals = [len(clean(r[i])) for r in sample if i < len(r)] or [0]
        avg = sum(vals) / len(vals)
        lens.append(max(len(clean(headers[i])) * 0.8, min(avg, 90), 6))
    tot = sum(lens)
    return [total * x / tot for x in lens]


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader")
    e.set(qn("w:val"), "true")
    trPr.append(e)


def background(paragraph, path, w=A4[0], h=A4[1]):
    """Imagen a página completa detrás del texto (wp:anchor behindDoc)."""
    run = paragraph.add_run()
    shp = run.add_picture(str(path), width=w, height=h)
    inline = shp._inline
    pid = inline.docPr.get("id")
    anchor = parse_xml(
        '<wp:anchor xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" distT="0" distB="0" distL="0" distR="0" '
        'simplePos="0" relativeHeight="0" behindDoc="1" locked="1" layoutInCell="1" allowOverlap="1">'
        '<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionH>'
        '<wp:positionV relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionV>'
        f'<wp:extent cx="{int(w)}" cy="{int(h)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/>'
        f'<wp:docPr id="{pid}" name="Fondo {pid}"/><wp:cNvGraphicFramePr/></wp:anchor>')
    anchor.append(inline.graphic)
    inline.getparent().replace(inline, anchor)


# ---------------------------------------------------------------- artwork (PIL)
def _hex(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def cover_art(path, accent, dark=True, seed=7, mode="cover"):
    import random
    W, H = 1240, 1754
    rnd = random.Random(seed)
    base = Image.new("RGBA", (W, H), _hex(NAVY if dark else "FFFFFF"))
    if dark:
        g = Image.new("RGBA", (W, H))
        dg = ImageDraw.Draw(g)
        for y in range(H):
            t = y / H
            dg.line([(0, y), (W, y)], fill=(int(11 + 8 * t), int(31 + 14 * t), int(58 + 24 * t), 255))
        base = g
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = (W * 0.82, H * 0.2) if mode != "back" else (W * 0.2, H * 0.78)
    for i, r in enumerate((520, 400, 290, 190)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=_hex(accent if i % 2 == 0 else TEAL, 70 if dark else 90), width=3)
    nodes = [(rnd.uniform(W * 0.45, W * 0.98) if mode != "back" else rnd.uniform(0, W * 0.6), rnd.uniform(H * 0.02, H * 0.42) if mode != "back" else rnd.uniform(H * 0.55, H)) for _ in range(34)]
    for i, (x, y) in enumerate(nodes):
        for x2, y2 in nodes[i + 1:i + 4]:
            if abs(x - x2) + abs(y - y2) < 330:
                d.line([(x, y), (x2, y2)], fill=_hex("FFFFFF" if dark else NAVY, 38), width=2)
    for i, (x, y) in enumerate(nodes):
        r = rnd.choice((5, 7, 9, 12))
        d.ellipse([x - r, y - r, x + r, y + r], fill=_hex(PALETTE[i % 6], 200))
    if mode == "cover":
        d.polygon([(0, H * 0.9), (W, H * 0.84), (W, H), (0, H)], fill=_hex(accent, 255))
        d.polygon([(0, H * 0.885), (W, H * 0.825), (W, H * 0.835), (0, H * 0.895)], fill=_hex(TEAL, 255))
    elif mode == "part":
        d.rectangle([0, 0, 34, H], fill=_hex(accent, 255))
    else:
        d.polygon([(0, 0), (W, 0), (W, H * 0.06), (0, H * 0.1)], fill=_hex(accent, 255))
    img = Image.alpha_composite(base, lay.filter(ImageFilter.GaussianBlur(0.6)))
    img.convert("RGB").save(path, quality=92)
    return path


# ---------------------------------------------------------------- charts & diagrams
def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in (CARLITO, CARLITO_B):
        if Path(f).exists():
            font_manager.fontManager.addfont(f)
    plt.rcParams.update({"font.family": "Carlito", "font.size": 10, "axes.edgecolor": "#" + LINE, "axes.labelcolor": "#" + INK,
                         "xtick.color": "#" + GREY, "ytick.color": "#" + INK, "axes.spines.top": False, "axes.spines.right": False})
    return plt


def bar_h(path, items, color=TEAL, title=None, highlight=None, width=7.2, unit=""):
    plt = _mpl()
    labels, vals = [k for k, _ in items], [v for _, v in items]
    fig, ax = plt.subplots(figsize=(width, 0.32 * len(items) + 0.7), dpi=200)
    cols = ["#" + (CORAL if highlight and k in highlight else color) for k in labels]
    bars = ax.barh(labels, vals, color=cols, height=0.66)
    ax.invert_yaxis()
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    m = max(vals) if vals else 1
    for b, v in zip(bars, vals):
        ax.text(b.get_width() + m * 0.01, b.get_y() + b.get_height() / 2, f"{v:,}".replace(",", ".") + unit, va="center", fontsize=9, color="#" + INK)
    ax.set_xlim(0, m * 1.15)
    if title:
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#" + NAVY)
    fig.tight_layout()
    fig.savefig(path, transparent=False, facecolor="white")
    plt.close(fig)
    return path


def donut(path, items, title=None, center=None, colors=None):
    plt = _mpl()
    fig, ax = plt.subplots(figsize=(4.2, 3.2), dpi=200)
    colors = ["#" + c for c in (colors or PALETTE)]
    w, _ = ax.pie([v for _, v in items], colors=colors[:len(items)], startangle=90, counterclock=False, wedgeprops=dict(width=0.34, edgecolor="white", linewidth=2))
    if center:
        ax.text(0, 0.08, center[0], ha="center", va="center", fontsize=20, fontweight="bold", color="#" + NAVY)
        ax.text(0, -0.2, center[1], ha="center", va="center", fontsize=9, color="#" + GREY)
    tot = sum(v for _, v in items) or 1
    ax.legend(w, [f"{k}  {v:,} ({v / tot:.0%})".replace(",", ".") for k, v in items], loc="center left", bbox_to_anchor=(0.95, 0.5), frameon=False, fontsize=9)
    if title:
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#" + NAVY)
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return path


def stacked_h(path, cats, series, title=None, width=7.2):
    plt = _mpl()
    fig, ax = plt.subplots(figsize=(width, 0.42 * len(cats) + 1.0), dpi=200)
    left = [0] * len(cats)
    for i, (name, vals) in enumerate(series):
        ax.barh(cats, vals, left=left, color="#" + PALETTE[i], height=0.62, label=name)
        for j, v in enumerate(vals):
            if v:
                ax.text(left[j] + v / 2, j, str(v), va="center", ha="center", fontsize=8.5, color="white", fontweight="bold")
        left = [a + b for a, b in zip(left, vals)]
    ax.invert_yaxis()
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=9, ncol=len(series))
    if title:
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#" + NAVY)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


def esc(s):
    return clean(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def dot(path, src):
    subprocess.run(["dot", "-Tpng", "-Gdpi=200", "-o", str(path)], input=src.encode(), check=True)
    return path


GV_HEAD = 'graph [fontname="Carlito" bgcolor="white" pad="0.25" nodesep="0.25" ranksep="0.55"]; node [fontname="Carlito" fontsize=11 shape=box style="rounded,filled" color="#{line}" fillcolor="#{light}" fontcolor="#{ink}" penwidth=1.2]; edge [fontname="Carlito" fontsize=9 color="#{grey}" fontcolor="#{grey}" arrowsize=0.7];'.format(
    line=LINE, light=LIGHT, ink=INK, grey=GREY)


# ---------------------------------------------------------------- document
class PremiumDoc(Doc):
    def __init__(self, title, subtitle, meta, *, code, name, kind, accent=TEAL, workdir, toc_pages=None, tagline="", status="PROPOSED",
                 footer="Apache Fineract → dominios TO-BE inspirados en BIAN · generado por Devin a partir de evidencias del código", plan=None):
        self.footer_text = footer
        self.plan, self._marks, self._done = plan, [], False
        self.code, self.name, self.kind, self.accent, self.status = code, name, kind, accent, status
        self.work = Path(workdir)
        self.work.mkdir(parents=True, exist_ok=True)
        self.toc_pages = toc_pages or {}
        self.fig_n = 0
        self.tab_n = 0
        self.tagline = tagline
        self.headings = []
        self.usable = 17.0
        self.after_break = False
        super().__init__(title, subtitle, meta)

    # --- setup
    def _styles(self):
        st = self.d.styles
        n = st["Normal"]
        n.font.name, n.font.size, n.font.color.rgb = FONT, Pt(10), rgb(INK)
        n.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        n.paragraph_format.space_after = Pt(5)
        n.paragraph_format.line_spacing = 1.12
        for lvl, size, color, before, after in ((1, 20, NAVY, 20, 8), (2, 14, self.accent, 14, 5), (3, 11.5, NAVY, 10, 4)):
            h = st[f"Heading {lvl}"]
            h.font.name, h.font.size, h.font.bold, h.font.italic = FONT, Pt(size), True, False
            h.font.color.rgb = rgb(color)
            rf = h.element.rPr.rFonts
            for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rf.set(qn(k), FONT)
            for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if rf.get(qn(k)) is not None:
                    del rf.attrib[qn(k)]
            h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)
            h.paragraph_format.keep_with_next = True
        style_border(st["Heading 1"], "bottom", 12, self.accent, 6)
        lb = st["List Bullet"]
        lb.font.name, lb.font.size = FONT, Pt(10)
        lb.paragraph_format.space_after = Pt(2)

    def _cover(self, title, subtitle, meta):
        self._styles()
        s = self.d.sections[0]
        s.page_width, s.page_height = A4
        s.left_margin = s.right_margin = Cm(2)
        s.top_margin, s.bottom_margin = Cm(2.2), Cm(2)
        s.header_distance = s.footer_distance = Cm(1)
        s.different_first_page_header_footer = True
        self._header_footer(s)
        art = cover_art(self.work / "cover.png", self.accent, mode="cover")
        p = self.d.add_paragraph()
        background(p, art)
        p.paragraph_format.space_after = Pt(0)
        for _ in range(9):
            self.d.add_paragraph().paragraph_format.space_after = Pt(6)
        self._run(self.d.add_paragraph(), self.kind.upper(), 12, self.accent, True)
        self._run(self.d.add_paragraph(), self.name, 40, "FFFFFF", True).paragraph_format.space_after = Pt(0)
        p = self.d.add_paragraph()
        self._run(p, self.code, 22, tint(self.accent, 0.35), True)
        self._run(p, f"   {self.status}", 12, AMBER, True)
        self._run(self.d.add_paragraph(), clean(subtitle), 13, "C9D3E3")
        if self.tagline:
            self._run(self.d.add_paragraph(), self.tagline, 11, "A9B8CF")
        self.d.add_paragraph()
        t = self.d.add_table(rows=0, cols=4)
        table_borders(t, inside=False, outer=False)
        keep = [m for m in meta if m[0] not in ("Documento", "Autor")][:8]
        for i in range(0, len(keep), 2):
            cells = t.add_row().cells
            for j, (k, v) in enumerate(keep[i:i + 2]):
                c1, c2 = cells[j * 2], cells[j * 2 + 1]
                c1.text = ""
                self._run(c1.paragraphs[0], clean(k).upper(), 7.5, "8FA3C0", True)
                c2.text = ""
                self._run(c2.paragraphs[0], clean(v, 70), 9, "FFFFFF")
        set_widths(t, [3.2, 5.3, 3.2, 5.3])
        self.d.add_page_break()
        self.meta = meta

    def _run(self, p, text, size, color, bold=False, italic=False):
        r = p.add_run(text)
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(size), bold, italic, FONT
        r.font.color.rgb = rgb(color)
        return p

    def _header_footer(self, s):
        h = s.header
        h.is_linked_to_previous = False
        p = h.paragraphs[0]
        p.text = ""
        p.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT)
        self._run(p, f"{self.code}  ", 8.5, self.accent, True)
        self._run(p, f"{self.name} · {self.kind}", 8.5, GREY)
        self._run(p, f"\t{self.status}", 8.5, AMBER, True)
        para_border(p, "bottom", 4, LINE, 4)
        f = s.footer
        f.is_linked_to_previous = False
        p = f.paragraphs[0]
        p.text = ""
        p.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT)
        self._run(p, self.footer_text, 8, GREY)
        r = p.add_run("\tPágina ")
        r.font.size, r.font.color.rgb = Pt(8), rgb(GREY)
        r = p.add_run()
        r.font.size, r.font.bold, r.font.color.rgb = Pt(8), True, rgb(NAVY)
        field(r, "PAGE")
        r = p.add_run(" de ")
        r.font.size, r.font.color.rgb = Pt(8), rgb(GREY)
        r = p.add_run()
        r.font.size, r.font.color.rgb = Pt(8), rgb(GREY)
        field(r, "NUMPAGES")

    # --- TOC (prefilled with page numbers from a previous render; still a Word TOC field)
    def toc(self, levels=2):
        p = self.d.add_paragraph()
        self._run(p, "Índice", 26, NAVY, True)
        para_border(p, "bottom", 12, self.accent, 6)
        entries = self.toc_pages.get("__entries__") or [(1, "Actualice el índice (F9) al abrir el documento.", "")]
        first = True
        for lvl, text, page in entries:
            p = self.d.add_paragraph()
            pf = p.paragraph_format
            pf.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            pf.space_after = Pt(1 if lvl > 1 else 3)
            pf.space_before = Pt(0 if lvl > 1 else 4)
            pf.left_indent = Cm(0 if lvl == 1 else (0.7 if lvl == 2 else 0))
            if first:
                r = p.add_run()
                for kind, txt in (("begin", None), (None, f'TOC \\o "1-{levels}" \\h \\z \\u'), ("separate", None)):
                    if kind:
                        e = OxmlElement("w:fldChar")
                        e.set(qn("w:fldCharType"), kind)
                    else:
                        e = OxmlElement("w:instrText")
                        e.set(qn("xml:space"), "preserve")
                        e.text = txt
                    r._r.append(e)
                first = False
            if lvl == 0:
                self._run(p, text.upper(), 9.5, self.accent, True)
                pf.space_before = Pt(10)
            else:
                self._run(p, text, 10.5 if lvl == 1 else 9.5, NAVY if lvl == 1 else GREY, lvl == 1)
            self._run(p, f"\t{page}", 10 if lvl == 1 else 9, NAVY if lvl == 1 else GREY, lvl == 1)
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), "end")
        p.add_run()._r.append(e)
        self.d.add_page_break()
        self.after_break = True

    def _toc(self):
        pass

    # --- headings
    def h1(self, text):
        if self.plan is not None:
            self._marks.append((1, clean(text), self.d.add_heading(clean(text), level=1)._p))
            return
        self.n = [self.n[0] + 1, 0, 0]
        h = self.d.add_heading("", level=1)
        r = h.add_run(f"{self.n[0]:02d}  ")
        r.font.color.rgb = rgb(self.accent)
        h.add_run(clean(text))
        self.headings.append((1, f"{self.n[0]:02d}  {clean(text)}"))

    def h2(self, text):
        if self.plan is not None:
            self._marks.append((2, clean(text), self.d.add_heading(clean(text), level=2)._p))
            return
        self.n[1] += 1
        self.d.add_heading(f"{self.n[0]}.{self.n[1]}  {clean(text)}", level=2)
        self.headings.append((2, f"{self.n[0]}.{self.n[1]}  {clean(text)}"))

    def h3(self, text, rid=None):
        h = self.d.add_heading("", level=3)
        if rid:
            r = h.add_run(f"{rid}  ")
            r.font.color.rgb = rgb(self.accent)
            h.add_run(clean(text))
        else:
            h.add_run(clean(text))

    def part(self, num, title, desc, chapters):
        if self.plan is not None:
            return
        self._separator(num, f"PARTE {num}", title, desc, chapters)
        self.headings.append((0, f"Parte {num} · {title}"))

    def _separator(self, seed, label, title, desc, chapters):
        if not self.after_break:
            self.d.add_page_break()
        self.after_break = False
        p = self.d.add_paragraph()
        background(p, cover_art(self.work / f"part{seed}.png", self.accent, dark=False, seed=seed * 3, mode="part"))
        for _ in range(10):
            self.d.add_paragraph()
        self._run(self.d.add_paragraph(), label, 14, self.accent, True)
        p = self._run(self.d.add_paragraph(), title, 34, NAVY, True)
        para_border(p, "bottom", 18, self.accent, 8)
        self._run(self.d.add_paragraph(), desc, 12, GREY)
        self.d.add_paragraph()
        for c in chapters:
            p = self.d.add_paragraph()
            self._run(p, "›  ", 11, self.accent, True)
            self._run(p, c, 11, INK)
            p.paragraph_format.space_after = Pt(2)
        self.d.add_page_break()

    # --- reestructuración por plan: partes y capítulos agrupados sin cambiar el contenido
    def _restructure(self):
        """Reordena los capítulos generados según self.plan.

        plan = {"pre": [capítulo], "parts": [(título, descripción, [(capítulo nuevo, [fuentes])])], "annex": (título, descripción, [(anexo, [fuentes])])}.
        Una fuente es el título de un capítulo generado o (capítulo, subcapítulo). Un capítulo nuevo con una sola fuente conserva sus
        subcapítulos; con varias, cada fuente pasa a subcapítulo y sus subcapítulos a tercer nivel. Todo capítulo generado debe aparecer en el plan.
        """
        if self.plan is None or self._done:
            return
        self._done = True
        from docx.text.paragraph import Paragraph
        body = self.d.element.body
        sect = body[-1]
        mk = {id(m[2]): m for m in self._marks}
        kids = list(body)
        first = next(m[2] for m in self._marks if m[0] == 1)
        flow = kids[kids.index(first):-1]
        chunks, order, cur = {}, [], None
        for el in flow:
            body.remove(el)
            m = mk.get(id(el))
            if m and m[0] == 1:
                assert m[1] not in chunks, f"capítulo duplicado: {m[1]}"
                cur = chunks[m[1]] = []
                order.append(m[1])
                continue
            cur.append(el)
        is_break = lambda el: el.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None
        breaks = []
        for t in order[:-1]:
            breaks += [el for el in chunks[t] if is_break(el)]
            chunks[t] = [el for el in chunks[t] if not is_break(el)]
        subs = {}

        def take(src):
            if isinstance(src, str):
                return src, chunks.pop(src)
            ch, sub = src
            if ch not in subs:
                parts, k = {None: []}, None
                for el in chunks.pop(ch):
                    m = mk.get(id(el))
                    if m and m[0] == 2:
                        k = m[1]
                        parts[k] = []
                        continue
                    parts[k].append(el)
                subs[ch] = parts
            body_ = subs[ch].pop(sub)
            lead = subs[ch].pop(None, [])
            return sub, lead + body_

        def heading(level, num, text):
            h = self.d.add_heading("", level=level)
            if level == 1 and num:
                r = h.add_run(f"{num}  ")
                r.font.color.rgb = rgb(self.accent)
                h.add_run(clean(text))
            else:
                h.add_run(f"{num}  {clean(text)}" if num else clean(text))
            heads.append((level, f"{num}  {clean(text)}" if num else clean(text)))

        def retitle(el, level, text):
            for r in el.findall(qn("w:r")):
                el.remove(r)
            para = Paragraph(el, self.d._body)
            para.style = self.d.styles[f"Heading {level}"]
            para.add_run(text)
            if level <= 2:
                heads.append((level, text))

        def emit(els, prefix, level):
            k = 0
            for el in els:
                m = mk.get(id(el))
                if m and m[0] == 2:
                    k += 1
                    retitle(el, level, f"{prefix}.{k}  {m[1]}" if prefix else m[1])
                sect.addprevious(el)

        def chapter(num, sub, title, sources):
            heading(1, num, title)
            got = [take(s) for s in sources]
            if len(got) == 1:
                emit(got[0][1], sub, 2)
                return
            for k, (t, els) in enumerate(got, 1):
                heading(2, f"{sub}.{k}", t)
                emit(els, f"{sub}.{k}", 3)

        heads = []
        for t in self.plan.get("pre", []):
            heading(1, "", t)
            emit(chunks.pop(t), "", 2)
        n = 0
        roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
        for i, (title, desc, chs) in enumerate(self.plan["parts"]):
            labels = [f"{n + j + 1:02d} · {c[0]}" for j, c in enumerate(chs)]
            self._separator(i + 1, f"PARTE {roman[i]}", title, desc, labels)
            heads.append((0, f"Parte {roman[i]} · {title}"))
            for c, srcs in chs:
                n += 1
                chapter(f"{n:02d}", str(n), c, srcs)
        if self.plan.get("annex"):
            title, desc, chs = self.plan["annex"]
            letters = "ABCDEFGHIJ"
            self._separator(9, "ANEXOS", title, desc, [f"{letters[j]} · {c[0]}" for j, c in enumerate(chs)])
            heads.append((0, f"Anexos · {title}"))
            for el in breaks:
                sect.addprevious(el)
            breaks = []
            for j, (c, srcs) in enumerate(chs):
                chapter(f"Anexo {letters[j]}", letters[j], c, srcs)
        for el in breaks:
            sect.addprevious(el)
        left = list(chunks) + [f"{c} / {k}" for c, d in subs.items() for k, v in d.items() if v or k]
        assert not left, f"capítulos sin ubicar en el plan: {left}"
        fig = 0
        for t in body.iter(qn("w:t")):
            if re.fullmatch(r"Figura \d+\. ", t.text or ""):
                fig += 1
                t.text = f"Figura {fig}. "
        self.headings = heads

    # --- blocks
    def p(self, text, bold=False, italic=False):
        para = self.d.add_paragraph()
        r = para.add_run(clean(text))
        r.bold, r.italic = bold, italic
        if italic:
            r.font.color.rgb = rgb(GREY)
        return para

    def lead(self, text):
        p = self.d.add_paragraph()
        self._run(p, clean(text), 12, NAVY2)
        p.paragraph_format.space_after = Pt(10)
        return p

    def table(self, headers, rows, widths=None, limit=None, font=8, accent=None):
        if not rows:
            self.callout("Sin elementos para esta sección según la evidencia disponible.", "info")
            return
        acc = accent or NAVY
        t = self.d.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_borders(t, color=LINE, sz=4, inside="h")
        cell_margins(t, 50, 50, 90, 90)
        hdr = t.rows[0].cells
        for i, h in enumerate(headers):
            hdr[i].text = ""
            self._run(hdr[i].paragraphs[0], clean(h), font + 0.5, "FFFFFF", True)
            shade(hdr[i], acc)
        repeat_header(t.rows[0])
        for n, row in enumerate(rows):
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = clean(v, limit)
                for pp in cells[i].paragraphs:
                    pp.paragraph_format.space_after = Pt(0)
                    for r in pp.runs:
                        r.font.size = Pt(font)
                if n % 2:
                    shade(cells[i], LIGHT)
        ws = widths if widths and len(widths) == len(headers) else auto_widths(headers, rows, self.usable)
        f = self.usable / sum(ws)
        set_widths(t, [w * f for w in ws])
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def kv(self, rows):
        t = self.d.add_table(rows=0, cols=2)
        table_borders(t, color=LINE, sz=4, inside="h")
        cell_margins(t, 60, 60, 110, 110)
        for k, v in rows:
            c = t.add_row().cells
            c[0].text = ""
            self._run(c[0].paragraphs[0], clean(k), 9, NAVY, True)
            shade(c[0], tint(self.accent, 0.88))
            c[1].text = clean(v)
        set_widths(t, [5, self.usable - 5])
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def card(self, rows, tags=()):
        """Ficha de requisito: fila de etiquetas + atributos con columna de rótulo sombreada."""
        t = self.d.add_table(rows=0, cols=2)
        table_borders(t, color=tint(self.accent, 0.55), sz=6, inside="h")
        cell_margins(t, 55, 55, 110, 110)
        if tags:
            c = t.add_row().cells
            m = c[0].merge(c[1])
            m.text = ""
            pp = m.paragraphs[0]
            for i, (k, v) in enumerate(tags):
                self._run(pp, f"{k} ", 7.5, GREY, True)
                self._run(pp, f"{v}" + ("     " if i < len(tags) - 1 else ""), 8.5, NAVY, True)
            shade(m, tint(self.accent, 0.85))
        for k, v in rows:
            c = t.add_row().cells
            c[0].text = ""
            self._run(c[0].paragraphs[0], clean(k), 8, NAVY, True)
            shade(c[0], LIGHT)
            c[1].text = clean(v)
            for pp in c[1].paragraphs:
                pp.paragraph_format.space_after = Pt(0)
                for r in pp.runs:
                    r.font.size = Pt(8.5)
        set_widths(t, [3.9, self.usable - 3.9])
        self.d.add_paragraph().paragraph_format.space_after = Pt(4)

    def callout(self, text, kind="info", title=None):
        color = {"info": BLUE, "warn": AMBER, "ok": GREEN, "key": self.accent}[kind]
        t = self.d.add_table(rows=1, cols=1)
        table_borders(t, inside=False, outer=False)
        cell_margins(t, 110, 110, 180, 160)
        c = t.rows[0].cells[0]
        shade(c, tint(color, 0.9))
        cell_border(c, left=(36, color))
        c.text = ""
        p = c.paragraphs[0]
        if title:
            self._run(p, title + "  ", 10, color if kind != "warn" else "9A6B00", True)
        self._run(p, clean(text), 9.5, INK)
        set_widths(t, [self.usable])
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def kpis(self, items, cols=4):
        t = self.d.add_table(rows=0, cols=cols)
        table_borders(t, inside=False, outer=False)
        cell_margins(t, 90, 90, 140, 100)
        for i in range(0, len(items), cols):
            cells = t.add_row().cells
            for c, it in zip(cells, items[i:i + cols]):
                v, label, color = it
                shade(c, tint(color, 0.9))
                cell_border(c, left=(30, color), top=(12, "FFFFFF"), bottom=(12, "FFFFFF"), right=(24, "FFFFFF"))
                c.text = ""
                self._run(c.paragraphs[0], str(v), 22, color, True).paragraph_format.space_after = Pt(0)
                self._run(c.add_paragraph(), label, 8.5, GREY).paragraph_format.space_after = Pt(0)
        no_split_rows(t)
        set_widths(t, [self.usable / cols] * cols)
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def figure(self, path, caption, width_cm=17):
        path = optimize_png(path)
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        keep_with_next(p)
        with Image.open(path) as im:
            ratio = im.height / im.width
        w = Cm(min(width_cm, 23.5 / ratio)) if ratio * width_cm > 23.5 else Cm(width_cm)
        p.add_run().add_picture(str(path), width=w)
        self.fig_n += 1
        c = self.d.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._run(c, f"Figura {self.fig_n}. ", 8.5, self.accent, True)
        self._run(c, caption, 8.5, GREY, italic=True)

    def image(self, path, width_cm=16, caption=None):
        self.figure(path, caption or "", width_cm)

    def landscape(self):
        s = self.d.add_section()
        s.orientation = WD_ORIENT.LANDSCAPE
        s.page_width, s.page_height = A4[1], A4[0]
        self.usable = 25.7
        for p in (s.header.paragraphs[0], s.footer.paragraphs[0]):
            p.paragraph_format.tab_stops.add_tab_stop(Cm(25.7), WD_TAB_ALIGNMENT.RIGHT)

    def perm_table(self, perms):
        """Permisos ACCIÓN_ENTIDAD[_CHECKER] agrupados por entidad."""
        import collections
        g = collections.defaultdict(lambda: [set(), set()])
        for p_ in perms:
            chk = p_.endswith("_CHECKER")
            base = p_[:-8] if chk else p_
            a, _, e = base.partition("_")
            g[e or a][1 if chk else 0].add(a)
        rows = [[e, ", ".join(sorted(v[0])), ", ".join(sorted(v[1])) or "—"] for e, v in sorted(g.items())]
        self.table(["Entidad", "Acciones con permiso", "Acciones con maker-checker (_CHECKER)"], rows, widths=[5, 7, 5], font=7.5)

    def flow(self, path, steps, title=None):
        """Proceso como cadena de chevrons (matplotlib)."""
        import textwrap
        from matplotlib.patches import Polygon
        plt = _mpl()
        n = len(steps)
        fig, ax = plt.subplots(figsize=(6.7, 1.15), dpi=300)
        w, gap = 10 / n, 0.06
        for i, (name, rid) in enumerate(steps):
            x0 = i * w
            tip = 0.28
            pts = [(x0, 0), (x0 + w - tip, 0), (x0 + w, 0.5), (x0 + w - tip, 1), (x0, 1), (x0 + (tip if i else 0), 0.5)]
            ax.add_patch(Polygon(pts, closed=True, facecolor="#" + PALETTE[i % 6], edgecolor="white", linewidth=3))
            cx = x0 + w / 2 + (0.06 if i else -0.06)
            ax.text(cx, 0.8, f"PASO {i + 1}", ha="center", va="center", fontsize=5.5, color="white", alpha=0.9)
            ax.text(cx, 0.5, "\n".join(textwrap.wrap(name, 14)), ha="center", va="center", fontsize=7.5, color="white", fontweight="bold")
            ax.text(cx, 0.17, rid or "", ha="center", va="center", fontsize=5.5, color="white")
        ax.set_xlim(-0.02, 10.02)
        ax.set_ylim(-0.05, 1.05)
        ax.axis("off")
        fig.tight_layout(pad=0.1)
        fig.savefig(path, facecolor="white")
        plt.close(fig)
        return path

    def back_cover(self, lines):
        s = self.d.add_section(WD_SECTION.NEW_PAGE)
        s.orientation = WD_ORIENT.PORTRAIT
        s.page_width, s.page_height = A4
        s.different_first_page_header_footer = True
        p = self.d.add_paragraph()
        background(p, cover_art(self.work / "back.png", self.accent, mode="back"))
        for _ in range(8):
            self.d.add_paragraph()
        self._run(self.d.add_paragraph(), self.code, 14, self.accent, True)
        p = self._run(self.d.add_paragraph(), self.name, 28, "FFFFFF", True)
        para_border(p, "bottom", 12, self.accent, 8)
        for ln in lines:
            pp = self.d.add_paragraph()
            self._run(pp, "›  ", 11, self.accent, True)
            self._run(pp, ln, 11, "D5DEEA")
        self.d.add_paragraph()
        self._run(self.d.add_paragraph(), f"Estado: {self.status} · documento generado por Devin (Cognition) a partir de evidencias del código fuente; no sustituye la validación del negocio.", 9, "8FA3C0", italic=True)

    def save(self, path):
        self._restructure()
        self.d.core_properties.title = f"{self.code} {self.name} — {self.kind}"
        self.d.core_properties.author = "Devin (análisis estático automatizado)"
        self.d.core_properties.subject = "SDD inspirado en BIAN"
        self.d.save(str(path))


def optimize_png(path, max_px=2300):
    """Reduce el peso de la figura (paleta de 256 colores, ancho máximo ~330 ppp a 17 cm) sin pérdida visible."""
    path = Path(path)
    out = path.with_name(path.stem + "_q.png")
    with Image.open(path) as im:
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, "white")
        im = Image.alpha_composite(bg, im).convert("RGB")
        if im.width > max_px:
            im = im.resize((max_px, round(im.height * max_px / im.width)), Image.LANCZOS)
        im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    return out


def render_pdf(docx_path, outdir):
    import os
    prof = Path.home() / "work" / "lo-profiles" / str(os.getpid())
    subprocess.run(["soffice", f"-env:UserInstallation=file://{prof}", "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(docx_path)],
                   check=True, capture_output=True)
    return Path(outdir) / (Path(docx_path).stem + ".pdf")


def toc_pages(pdf, headings, skip_pages=3):
    """Página (1-based) de cada encabezado en el PDF renderizado, para pre-rellenar el índice."""
    import fitz
    doc = fitz.open(str(pdf))
    texts = [re.sub(r"\s+", " ", p.get_text()) for p in doc]
    probes = [re.sub(r"\s+", " ", h).strip()[:40] for lvl, h in headings if lvl][:120]
    toc_at = next((i for i, t in enumerate(texts) if "Índice" in t), skip_pages - 1)
    start = toc_at + 1
    while start < len(texts) and sum(1 for pr in probes if pr in texts[start]) >= 6:
        start += 1
    out = []
    for lvl, h in headings:
        key = re.sub(r"\s+", " ", h).strip()
        probe = key if lvl else key.split("·", 1)[1].strip()
        probe = probe[:60]
        page = ""
        for i in range(start, len(texts)):
            if probe in texts[i]:
                page, start = i + 1, i
                break
        out.append((lvl, h, page))
    return out


# ---------------------------------------------------------------- BPMN, secuencia y matriz (matplotlib)
def _box(ax, x, y, w, h, fc, ec, lw=1.2, r=0.06, ls="-"):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={r}", facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=3))


def _arrow(ax, pts, color, ls="-", lw=1.1, head=True):
    xs, ys = zip(*pts)
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, zorder=2, solid_capstyle="butt")
    ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>" if head else "-", color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0, mutation_scale=9), zorder=2)


def bpmn(path, lanes, steps):
    """Proceso BPMN simplificado con carriles verticales (actor | dominio | otros dominios y eventos).
    steps: dicts con name, rid, op, io (datos/reglas), result, mc, event, collab."""
    import textwrap
    from matplotlib.patches import Circle, Polygon, Rectangle
    plt = _mpl()
    W, HDR, ROW, TOP = 6.7, 0.34, 1.12, 0.55
    H = HDR + TOP + ROW * len(steps) + 0.55
    L = [(0, 1.85), (1.85, 4.55), (4.55, 6.7)]
    fig, ax = plt.subplots(figsize=(W, H), dpi=260)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    for i, ((a, b), name) in enumerate(zip(L, lanes)):
        ax.add_patch(Rectangle((a, 0), b - a, H, facecolor="#" + (LIGHT if i % 2 == 0 else "FFFFFF"), edgecolor="#" + LINE, lw=0.8, zorder=0))
        ax.add_patch(Rectangle((a, 0), b - a, HDR, facecolor="#" + (NAVY if i != 1 else TEAL), edgecolor="white", lw=1.5, zorder=1))
        ax.text((a + b) / 2, HDR / 2, name, ha="center", va="center", color="white", fontsize=7.5, fontweight="bold", zorder=2)
    cx = [(a + b) / 2 for a, b in L]
    y0 = HDR + TOP / 2
    ax.add_patch(Circle((cx[0], y0), 0.11, facecolor="white", edgecolor="#" + GREEN, lw=1.8, zorder=3))
    ax.text(cx[0] + 0.17, y0, "Inicio", va="center", fontsize=6, color="#" + GREY)
    prev = (cx[0], y0 + 0.11)
    for i, s in enumerate(steps):
        yc = HDR + TOP + ROW * i + ROW / 2
        aw, ah, sw, sh = 1.55, 0.5, 2.45, 0.86
        _arrow(ax, [prev, (prev[0], yc - ah / 2 - 0.02)] if prev[0] == cx[0] else [prev, (prev[0], yc - ROW / 2 + 0.02), (cx[0], yc - ROW / 2 + 0.02), (cx[0], yc - ah / 2)], "#" + GREY)
        col = PALETTE[i % 6]
        _box(ax, cx[0], yc, aw, ah, "#" + tint(col, 0.86), "#" + col, 1.3)
        ax.text(cx[0], yc - 0.07, "\n".join(textwrap.wrap(s["name"], 22)), ha="center", va="center", fontsize=7, fontweight="bold", color="#" + NAVY, zorder=4)
        ax.text(cx[0], yc + 0.16, f"PASO {i + 1}" + ("  ·  maker-checker" if s.get("mc") else ""), ha="center", va="center", fontsize=5, color="#" + GREY, zorder=4)
        _arrow(ax, [(cx[0] + aw / 2, yc), (cx[1] - sw / 2, yc)], "#" + GREY)
        _box(ax, cx[1], yc, sw, sh, "white", "#" + TEAL, 1.4)
        ax.text(cx[1], yc - 0.26, "\n".join(textwrap.wrap(s["op"], 40)[:2]), ha="center", va="center", fontsize=6.4, fontweight="bold", color="#" + NAVY, zorder=4)
        ax.text(cx[1], yc + 0.02, s["io"], ha="center", va="center", fontsize=5.4, color="#" + GREY, zorder=4)
        ax.text(cx[1], yc + 0.2, "→ " + s["result"], ha="center", va="center", fontsize=5.8, color="#" + TEAL, fontweight="bold", zorder=4)
        ax.text(cx[1], yc + 0.35, s["rid"], ha="center", va="center", fontsize=5, color="#" + GREY, zorder=4)
        ex, ey = cx[1] + sw / 2 - 0.05, yc + sh / 2
        ax.add_patch(Circle((ex, ey), 0.075, facecolor="white", edgecolor="#" + CORAL, lw=1.4, zorder=5))
        ax.text(ex, ey, "!", ha="center", va="center", fontsize=5.5, color="#" + CORAL, fontweight="bold", zorder=6)
        ax.text(ex - 0.11, ey + 0.1, "rechazo 400/403", fontsize=4.8, color="#" + CORAL, va="center", ha="right", zorder=6)
        right = []
        if s.get("event"):
            right.append((s["event"], AMBER, "evento"))
        for c in s.get("collab", [])[:2]:
            right.append((c, GREY, "consulta"))
        for j, (txt, cc, kind) in enumerate(right):
            yy = yc + (j - (len(right) - 1) / 2) * 0.36
            _box(ax, cx[2], yy, 1.95, 0.3, "#" + tint(cc, 0.85), "#" + cc, 1.0, ls="-" if kind == "evento" else "--")
            ax.text(cx[2], yy, trunc(txt, 40), ha="center", va="center", fontsize=5.5, color="#" + NAVY, zorder=4)
            _arrow(ax, [(cx[1] + sw / 2, yy if abs(yy - yc) < sh / 2 else yc), (cx[2] - 0.975, yy)], "#" + cc, ls="--", lw=0.9)
        prev = (cx[1], yc + sh / 2)
    ye = HDR + TOP + ROW * len(steps) + 0.25
    _arrow(ax, [prev, (cx[1], ye - 0.12)], "#" + GREY)
    ax.add_patch(Circle((cx[1], ye), 0.11, facecolor="white", edgecolor="#" + NAVY, lw=3, zorder=3))
    ax.text(cx[1] + 0.18, ye, "Fin", va="center", fontsize=6, color="#" + GREY)
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    return path


def sequence(path, parts, msgs, title=None):
    """Diagrama de secuencia. parts: [(clave, etiqueta, color)]; msgs: [(de, a, texto, tipo)] con tipo call|ret|self|err|alt|note."""
    import textwrap
    from matplotlib.patches import Rectangle
    plt = _mpl()
    W, ROW, TOP = 6.7, 0.3, 0.62
    H = TOP + ROW * (len(msgs) + 1) + 0.15
    fig, ax = plt.subplots(figsize=(W, H), dpi=260)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    step = W / len(parts)
    X = {k: step * (i + 0.5) for i, (k, _, _) in enumerate(parts)}
    for k, lab, col in parts:
        _box(ax, X[k], 0.26, step - 0.08, 0.46, "#" + col, "#" + col, 1, r=0.05)
        ax.text(X[k], 0.26, "\n".join(textwrap.wrap(lab, max(9, int(step * 13)), break_long_words=False)[:3]), ha="center", va="center", fontsize=5.3, color="white", fontweight="bold", zorder=4, linespacing=1.1)
        ax.plot([X[k], X[k]], [0.47, H - 0.05], color="#" + LINE, lw=1, ls=(0, (3, 2)), zorder=1)
    y = TOP
    for frm, to, txt, kind in msgs:
        y += ROW
        if kind == "alt":
            ax.add_patch(Rectangle((0.05, y - ROW * 0.55), W - 0.1, ROW * 0.95, facecolor="#" + tint(CORAL, 0.92), edgecolor="#" + CORAL, lw=0.7, zorder=0.5))
            ax.text(0.1, y - ROW * 0.42, "alt", fontsize=5, color="#" + CORAL, fontweight="bold", va="top")
            a, b = X[frm], X[to]
            _arrow(ax, [(a, y), (b, y)], "#" + CORAL, ls="--", lw=0.9)
            ax.text((a + b) / 2, y - 0.05, txt, ha="center", va="bottom", fontsize=5.6, color="#" + CORAL)
            continue
        if kind == "self":
            a = X[frm]
            ax.add_patch(Rectangle((a - 0.04, y - 0.12), 0.08, 0.24, facecolor="#" + TEAL, edgecolor="none", zorder=2))
            ax.plot([a + 0.04, a + 0.28, a + 0.28], [y - 0.08, y - 0.08, y + 0.08], color="#" + GREY, lw=0.9, zorder=2)
            _arrow(ax, [(a + 0.28, y + 0.08), (a + 0.05, y + 0.08)], "#" + GREY, lw=0.9)
            ax.text(a + 0.33, y, txt, va="center", fontsize=5.6, color="#" + INK)
            continue
        a, b = X[frm], X[to]
        col = {"call": NAVY, "ret": GREEN, "err": CORAL}.get(kind, NAVY)
        _arrow(ax, [(a, y), (b, y)], "#" + col, ls="-" if kind == "call" else "--", lw=1)
        ax.text((a + b) / 2, y - 0.04, txt, ha="center", va="bottom", fontsize=5.6, color="#" + (INK if kind == "call" else col))
    if title:
        ax.set_title(title, loc="left", fontsize=9, fontweight="bold", color="#" + NAVY)
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    return path


def heatmap(path, rows, cols, M, title=None):
    plt = _mpl()
    from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("t", ["#FFFFFF", "#" + tint(TEAL, 0.6), "#" + TEAL, "#" + NAVY])
    fig, ax = plt.subplots(figsize=(6.7, 0.36 * len(rows) + 1.0), dpi=220)
    ax.imshow(M, cmap=cm, aspect="auto", vmin=0, vmax=max(max(r) for r in M) or 1)
    ax.set_xticks(range(len(cols)), cols, fontsize=8)
    ax.set_yticks(range(len(rows)), rows, fontsize=8)
    ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)
    mx = max(max(r) for r in M) or 1
    for i, r in enumerate(M):
        for j, v in enumerate(r):
            ax.text(j, i, str(v) if v else "·", ha="center", va="center", fontsize=8.5, color="white" if v > mx * 0.45 else "#" + INK, fontweight="bold" if v else "normal")
    ax.set_xticks([x - 0.5 for x in range(1, len(cols))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(rows))], minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="both", length=0)
    if title:
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold", color="#" + NAVY, pad=24)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


def trunc(s, n=60):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"
