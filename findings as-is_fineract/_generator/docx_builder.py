"""Real DOCX generation (python-docx) for SDD AS-IS / TO-BE documents.

Writes OOXML packages; never renames HTML/Markdown. Text is sanitised for XML.
"""
import re

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def clean(v, limit=None):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        v = "; ".join(clean(x) for x in v if x not in (None, ""))
    elif isinstance(v, dict):
        v = "; ".join(f"{k}: {clean(x)}" for k, x in v.items())
    s = CTRL.sub(" ", str(v))
    if limit and len(s) > limit:
        s = s[:limit - 1] + "…"
    return s


class Doc:
    def __init__(self, title, subtitle, meta):
        self.d = Document()
        st = self.d.styles["Normal"]
        st.font.name = "Calibri"
        st.font.size = Pt(9.5)
        for s in self.d.sections:
            s.left_margin = s.right_margin = Cm(2)
            s.top_margin = s.bottom_margin = Cm(1.8)
        self.n = [0, 0, 0]
        self._cover(title, subtitle, meta)

    def _cover(self, title, subtitle, meta):
        for _ in range(5):
            self.d.add_paragraph()
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(clean(title))
        r.bold = True
        r.font.size = Pt(24)
        r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(clean(subtitle))
        r.font.size = Pt(14)
        self.d.add_paragraph()
        t = self.d.add_table(rows=0, cols=2)
        t.style = "Light Grid Accent 1"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for k, v in meta:
            c = t.add_row().cells
            c[0].text = clean(k)
            c[1].text = clean(v)
        self.d.add_page_break()
        p = self.d.add_paragraph()
        r = p.add_run("Índice")
        r.bold = True
        r.font.size = Pt(14)
        self._toc()
        self.d.add_page_break()

    def _toc(self):
        p = self.d.add_paragraph()
        run = p.add_run()
        f1 = OxmlElement("w:fldChar")
        f1.set(qn("w:fldCharType"), "begin")
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = 'TOC \\o "1-2" \\h \\z \\u'
        f2 = OxmlElement("w:fldChar")
        f2.set(qn("w:fldCharType"), "separate")
        t = OxmlElement("w:t")
        t.text = "Actualice el índice (F9) al abrir el documento."
        f3 = OxmlElement("w:fldChar")
        f3.set(qn("w:fldCharType"), "end")
        for e in (f1, it, f2, t, f3):
            run._r.append(e)

    def h1(self, text):
        self.n = [self.n[0] + 1, 0, 0]
        self.d.add_heading(f"{self.n[0]}. {clean(text)}", level=1)

    def h2(self, text):
        self.n[1] += 1
        self.d.add_heading(f"{self.n[0]}.{self.n[1]} {clean(text)}", level=2)

    def h3(self, text):
        self.d.add_heading(clean(text), level=3)

    def p(self, text, bold=False, italic=False):
        para = self.d.add_paragraph()
        r = para.add_run(clean(text))
        r.bold = bold
        r.italic = italic
        return para

    def bullets(self, items):
        for i in items:
            self.d.add_paragraph(clean(i), style="List Bullet")

    def kv(self, rows):
        self.table(["Atributo", "Valor"], rows, widths=[5, 12])

    def table(self, headers, rows, widths=None, limit=None, font=8):
        if not rows:
            self.p("Sin elementos (vacío esperado según la evidencia; ver anexos).", italic=True)
            return
        t = self.d.add_table(rows=1, cols=len(headers))
        t.style = "Light Grid Accent 1"
        hdr = t.rows[0].cells
        for i, h in enumerate(headers):
            hdr[i].text = clean(h)
            for pp in hdr[i].paragraphs:
                for r in pp.runs:
                    r.bold = True
                    r.font.size = Pt(font)
        # mark header row as repeated
        trPr = t.rows[0]._tr.get_or_add_trPr()
        e = OxmlElement("w:tblHeader")
        e.set(qn("w:val"), "true")
        trPr.append(e)
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = clean(v, limit)
                for pp in cells[i].paragraphs:
                    for r in pp.runs:
                        r.font.size = Pt(font)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)

    def image(self, path, width_cm=16, caption=None):
        self.d.add_picture(str(path), width=Cm(width_cm))
        if caption:
            p = self.p(caption, italic=True)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def landscape(self):
        s = self.d.add_section()
        s.orientation = WD_ORIENT.LANDSCAPE
        s.page_width, s.page_height = s.page_height, s.page_width

    def save(self, path):
        self.d.core_properties.title = self.d.paragraphs[5].text if len(self.d.paragraphs) > 5 else ""
        self.d.core_properties.author = "Devin (análisis estático automatizado)"
        self.d.save(str(path))
