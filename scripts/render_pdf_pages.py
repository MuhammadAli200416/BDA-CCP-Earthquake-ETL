"""Renders a PDF into contact sheets (8 pages each) with PyMuPDF, for checking the layout."""
import sys, pymupdf
from PIL import Image
pdf, out = sys.argv[1], sys.argv[2]
doc = pymupdf.open(pdf)
pages = [Image.frombytes("RGB", (p.width, p.height), p.samples) for p in (pg.get_pixmap(dpi=80) for pg in doc)]
w, h = pages[0].size
for k in range(0, len(pages), 8):
    sheet = Image.new("RGB", (4 * w + 30, 2 * h + 10), "gray")
    for j, im in enumerate(pages[k:k + 8]):
        sheet.paste(im, ((j % 4) * (w + 10), (j // 4) * (h + 10)))
    sheet.save(f"{out}_sheet{k // 8 + 1}.png")
print(len(pages), "pages")
