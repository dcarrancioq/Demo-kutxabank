"""Estilo Word común (look & feel del documento de requisitos de referencia)."""
import re
from docx import Document
from docx.shared import Pt, RGBColor, Twips
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

NAVY, BLUE, TEAL, GREY, SHADE, LIGHT = "0B1F33", "0066CC", "17365D", "66788A", "F6F8FA", "F8FAFC"
KW = re.compile(r"^(Given|When|Then|And|But|Dado|Cuando|Entonces|Y)\b")

def _shade(cell, fill):
    pr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill); pr.append(s)

def _margins(cell):
    pr = cell._tc.get_or_add_tcPr(); m = OxmlElement("w:tcMar")
    for k, v in (("top", 70), ("left", 100), ("bottom", 70), ("right", 100)):
        e = OxmlElement(f"w:{k}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); m.append(e)
    pr.append(m)

def _text(cell, value, size=8.5, bold=False, color=None, mono=False):
    cell.text = ""; lines = str("" if value is None else value).split("\n")
    p = cell.paragraphs[0]
    for i, ln in enumerate(lines):
        if i: p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        m = re.match(r"^\*\*(.+?)\*\*(.*)$", ln)
        parts = [(m.group(1), True), (m.group(2), bold)] if m else [(ln, bold)]
        for txt, b in parts:
            if not txt: continue
            r = p.add_run(txt); r.font.size = Pt(size); r.bold = b
            if color: r.font.color.rgb = RGBColor.from_string(color)
            if mono: r.font.name = "Consolas"

def new_doc(title, subtitle):
    d = Document(); s = d.sections[0]
    s.page_width, s.page_height = Twips(12240), Twips(15840); s.top_margin = s.bottom_margin = Twips(1008); s.left_margin = s.right_margin = Twips(1080)
    n = d.styles["Normal"]; n.font.name = "Aptos"; n.font.size = Pt(9.5); n.paragraph_format.space_after = Pt(5)
    n.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Aptos")
    for sid, col, sz in (("Title", NAVY, 26), ("Heading 1", NAVY, 16), ("Heading 2", BLUE, 12.5), ("Heading 3", TEAL, 10.5)):
        st = d.styles[sid]; st.font.color.rgb = RGBColor.from_string(col); st.font.size = Pt(sz); st.font.name = "Aptos"
    d.add_heading(title, 0)
    p = d.add_paragraph(); r = p.add_run(subtitle); r.italic = True; r.font.color.rgb = RGBColor.from_string(GREY)
    return d

def grid(d, headers, rows, widths=None, maxlen=1800):
    t = d.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"
    tr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement("w:tblHeader"); tr.append(h)
    for i, x in enumerate(headers):
        c = t.rows[0].cells[i]; _shade(c, NAVY); _margins(c); _text(c, x, 9, True, "FFFFFF")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            v = "" if v is None else str(v); _margins(cells[i]); _text(cells[i], v if len(v) <= maxlen else v[:maxlen] + "…")
    if widths:
        t.autofit = False
        for i, w in enumerate(widths): t.columns[i].width = Twips(w)
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Twips(w)
    d.add_paragraph()
    return t

def kv(d, rows, widths=(2300, 7780)):
    t = d.add_table(rows=0, cols=2); t.style = "Table Grid"; t.autofit = False
    t.columns[0].width, t.columns[1].width = Twips(widths[0]), Twips(widths[1])
    for k, v in rows:
        c = t.add_row().cells; _shade(c[0], LIGHT)
        for x in c: _margins(x)
        _text(c[0], k, 8.5, True, NAVY); _text(c[1], v if len(str(v)) <= 2500 else str(v)[:2500] + "…")
        c[0].width, c[1].width = Twips(widths[0]), Twips(widths[1])
    d.add_paragraph()
    return t

def box(d, lines, mono=False):
    t = d.add_table(rows=1, cols=1); t.style = "Table Grid"; c = t.rows[0].cells[0]; _shade(c, SHADE); _margins(c); c.text = ""
    p = c.paragraphs[0]
    for i, ln in enumerate(lines):
        if i: p = c.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        m = KW.match(ln) if not mono else None
        if m:
            r = p.add_run(m.group(1)); r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = RGBColor.from_string(BLUE); ln = ln[len(m.group(1)):]
        r = p.add_run(ln); r.font.size = Pt(8 if mono else 8.5)
        if mono: r.font.name = "Consolas"
    d.add_paragraph()
    return t

def label(d, lab, text):
    p = d.add_paragraph(); r = p.add_run(lab + " "); r.bold = True; r.font.color.rgb = RGBColor.from_string(NAVY); p.add_run(str(text)); return p

def bullets(d, items):
    for x in items: d.add_paragraph(str(x), style="List Bullet")
