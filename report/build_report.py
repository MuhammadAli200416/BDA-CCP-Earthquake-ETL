"""Builds report/BDA_CCP_Report.docx. Re-run after each task; sections are added as tasks finish.
Styling follows Ali's sample report: Times New Roman body, bold headings, teal header tables with
light-blue banded rows, Arial info box on page 2. Page border as Ali added it in Word; page numbers from the body on.
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = Path(r"D:\PROJECTS\BDA_CCP")
ASSETS = BASE / "report" / "assets"
SHOTS = BASE / "report" / "screenshots"
OUT = BASE / "report" / "BDA_CCP_Report.docx"

HEAD_FILL, BAND_FILL = "1B5E80", "C4E3F2"
BODY = "Times New Roman"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)          # A4, as the brief requires
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Cm(2.54))
sec.top_margin, sec.bottom_margin = Cm(2.54), Cm(2.54)

# Page border, exactly as Ali added it in Word (double line, 24 pt from the page edge)
from docx.oxml import parse_xml
sec._sectPr.find(qn("w:pgMar")).addnext(parse_xml(
    '<w:pgBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:offsetFrom="page">'
    '<w:top w:val="thinThickSmallGap" w:sz="24" w:space="24" w:color="auto"/>'
    '<w:left w:val="thinThickSmallGap" w:sz="24" w:space="24" w:color="auto"/>'
    '<w:bottom w:val="thickThinSmallGap" w:sz="24" w:space="24" w:color="auto"/>'
    '<w:right w:val="thickThinSmallGap" w:sz="24" w:space="24" w:color="auto"/></w:pgBorders>'))

st = doc.styles["Normal"]
st.font.name, st.font.size = BODY, Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.08

for name, size in (("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 11)):
    h = doc.styles[name]
    h.font.name, h.font.size, h.font.bold, h.font.italic = BODY, Pt(size), True, False
    h.font.color.rgb = RGBColor(0, 0, 0)
    rpr = h.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), BODY)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)
    h.paragraph_format.space_before = Pt(12 if size == 14 else 8)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.page_break_before = (name == "Heading 1")

# ---------- helpers
def para(text="", bold=False, size=None, align=None, font=None, after=None, italic=False):
    p = doc.add_paragraph()
    if text:
        add_runs(p, text, bold=bold, size=size, font=font, italic=italic)
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p

def add_runs(p, text, bold=False, size=None, font=None, italic=False):
    """**bold** segments inside text are rendered bold."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part: continue
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size: r.font.size = Pt(size)
        if font:
            r.font.name = font
            r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    add_runs(p, text)
    p.paragraph_format.space_after = Pt(3)
    return p

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)

def table(headers, rows, widths_cm, first_col_bold=True, size=10):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        shade(c, HEAD_FILL)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci, val in enumerate(row):
            cells[ci].text = ""
            p = cells[ci].paragraphs[0]
            add_runs(p, str(val), bold=(first_col_bold and ci == 0), size=size)
            p.paragraph_format.space_after = Pt(0)
            if ri % 2 == 0: shade(cells[ci], BAND_FILL)
    for row in t.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)
    # repeat header row on new pages
    trPr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

FIG = [0]
def figure(image_name, caption, width_cm=16.0):
    path = Path(image_name) if Path(image_name).is_absolute() else SHOTS / image_name
    if path.exists():
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if not Path(image_name).is_absolute():   # notebook screenshot: show at about real size, at most the text width
            from PIL import Image
            px = Image.open(path).width / 1.5          # captured at 1.5x
            width_cm = min(width_cm, px / 37.8 * 0.85)
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
    else:
        placeholder(caption)
        return
    FIG[0] += 1
    para(f"Figure {FIG[0]}: {caption}", italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)

def placeholder(what):
    """A clearly marked spot where Ali pastes a screenshot."""
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]; c.width = Cm(16)
    c.text = ""
    p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"[ INSERT SCREENSHOT HERE: {what} ]"); r.bold = True; r.font.color.rgb = RGBColor(0xC0, 0, 0)
    for _ in range(3): c.add_paragraph()
    trPr = t.rows[0]._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); trPr.append(cs)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def code_block(text):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        r = p.add_run(line if line else " "); r.font.name = "Consolas"; r.font.size = Pt(9)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        p.paragraph_format.space_after = Pt(0); p.paragraph_format.left_indent = Cm(0.5)
        pPr = p._p.get_or_add_pPr(); shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "F2F2F2"); pPr.append(shd)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def rule(p):
    pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:pBdr")
    for side in ("top", "bottom"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "12")
        e.set(qn("w:space"), "6"); e.set(qn("w:color"), "000000"); b.append(e)
    pPr.append(b)

def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ======================================================= TITLE PAGE (copied from sample)
for _ in range(2): para(after=0)
p = para(align=WD_ALIGN_PARAGRAPH.CENTER, after=24)
p.add_run().add_picture(str(ASSETS / "bahria_logo.png"), width=Cm(7.6))
para("Big Data Analytics", bold=True, size=36, align=WD_ALIGN_PARAGRAPH.CENTER, after=12)
para("(CSC – 488)", bold=True, size=36, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
para("CCP", bold=True, size=24, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
para("Submitted To Miss Kubra Bashir", bold=True, size=20, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
for line in ("Group members:", "Syed Muhammad Ali (02-134232-062)", "Khubaib Hassan (02-134232-083)",
             "Muhammad Zyan (02-134232-032)", "BSCS – 7A"):
    para(line, bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
page_break()

# ======================================================= PAGE 2: info box (same style as sample)
for _ in range(3): para(after=0)
box = doc.add_table(rows=1, cols=1); box.style = "Table Grid"; box.alignment = WD_TABLE_ALIGNMENT.CENTER
bc = box.rows[0].cells[0]; bc.width = Cm(8.5); bc.text = ""
for i, line in enumerate(("CCP (Assignment No. 03)", "Submission Due Date: 18 December 2026",
                          "Marks 10 CLO2,PLO4,BT:C3 | CLO3,PLO3,BT:C4")):
    bp = bc.paragraphs[0] if i == 0 else bc.add_paragraph()
    bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(bp, line, bold=True, size=11, font="Arial")
    bp.paragraph_format.space_before = Pt(6); bp.paragraph_format.space_after = Pt(6)
para(after=18)
p = para("ANY ASSIGNMENT FOUND COPIED, WILL BE MARKED AS ZERO", bold=True, size=10, font="Arial", after=12)
rule(p)
para("Instructions", bold=True, size=9, font="Arial", after=6)
for line in ("Students will perform this assignment individually.",
             "Assignment should be done only on A4 size paper and will also be uploaded on LMS.",
             "The deadline will not be extended for any reason.",
             "Copied assignments would have zero marks.",
             "The name, class, section, department, and roll number on the sheets must be mentioned correctly.",
             "Make a single PDF file as both soft and hard copies are mandatory."):
    b = doc.add_paragraph(style="List Bullet"); add_runs(b, line, bold=True, size=9, font="Arial")
    b.paragraph_format.left_indent = Cm(1.5); b.paragraph_format.space_after = Pt(4)
page_break()

# ======================================================= TABLE OF CONTENTS
p = para("Table of Contents", bold=True, size=16, after=12)
toc = doc.add_paragraph()
r = toc.add_run()
for tag, text in (("begin", None), (None, 'TOC \\o "1-2" \\h \\z \\u'), ("separate", None), (None, "Right-click and choose Update Field."), ("end", None)):
    if tag:
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tag); r._r.append(fc)
    elif text.startswith("TOC"):
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = text; r._r.append(it)
    else:
        t = OxmlElement("w:t"); t.text = text; r._r.append(t)

# ======================================================= PAGE NUMBERS
# The title, instructions and contents pages are section 1 (no footer). The body is section 2, numbered from 1.
from docx.enum.section import WD_SECTION
body_sec = doc.add_section(WD_SECTION.NEW_PAGE)
body_sec.footer.is_linked_to_previous = False
fp = body_sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = fp.add_run(); fr.font.name, fr.font.size = BODY, Pt(11)
for tag, text in (("begin", None), (None, "PAGE"), ("separate", None), (None, "1"), ("end", None)):
    if tag:
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tag); fr._r.append(fc)
    elif text == "PAGE":
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "; fr._r.append(it)
    else:
        t = OxmlElement("w:t"); t.text = text; fr._r.append(t)
pg = OxmlElement("w:pgNumType"); pg.set(qn("w:start"), "1")
_after = body_sec._sectPr.find(qn("w:pgBorders"))      # schema order: ... pgMar, (paperSrc, pgBorders, lnNumType), pgNumType, cols ...
_after.addnext(pg)

# ======================================================= BODY (each Heading 1 starts a new page)
exec(open(BASE / "report" / "report_body.py", encoding="utf-8").read())

import os
OUT = Path(os.environ.get("REPORT_OUT", OUT))
OUT.parent.mkdir(exist_ok=True)
doc.save(OUT)
print("saved", OUT)
