"""Screenshots of executed notebook cells (code + real output), taken with the Edge browser installed on this PC.

Usage: python capture_cells_edge.py <notebook.ipynb> <prefix> <cell_index> [<cell_index> ...]
Images go to report/screenshots/<prefix>_cellNN.png
"""
import sys, subprocess, tempfile
from pathlib import Path
import nbformat
from nbconvert import HTMLExporter
from PIL import Image, ImageChops

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OUT = Path(r"D:\PROJECTS\BDA_CCP\report\screenshots"); OUT.mkdir(parents=True, exist_ok=True)
nb_path, prefix, cells = Path(sys.argv[1]), sys.argv[2], [int(x) for x in sys.argv[3:]]
nb = nbformat.read(nb_path, 4)
exporter = HTMLExporter(template_name="lab")
CSS = "<style>body{background:#fff;margin:0;padding:6px} .jp-Notebook{padding:0!important} " \
      ".jp-OutputArea-output pre{white-space:pre} .jp-Notebook,.jp-Cell{width:max-content;max-width:1300px} .jp-InputArea-editor{width:max-content} .jp-RenderedHTMLCommon table{font-size:12px}</style>"
tmp = Path(tempfile.mkdtemp())
for i in cells:
    one = nbformat.v4.new_notebook(); one.metadata = nb.metadata; one.cells = [nb.cells[i]]
    html, _ = exporter.from_notebook_node(one)
    page = tmp / f"cell{i}.html"; page.write_text(html.replace("</head>", CSS + "</head>"), encoding="utf-8")
    raw = tmp / f"cell{i}.png"
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={raw}",
                    "--window-size=1350,4000", "--force-device-scale-factor=1.5", page.as_uri()],
                   check=True, capture_output=True, timeout=120)
    img = Image.open(raw).convert("RGB")
    # content = anything darker than the light-grey code background, so empty space to the right is cut off
    bbox = img.convert("L").point(lambda v: 255 if v < 200 else 0).getbbox()
    if bbox:
        img = img.crop((0, 0, min(img.width, bbox[2] + 12), min(img.height, bbox[3] + 12)))
    target = OUT / f"{prefix}_cell{i:02d}.png"; img.save(target)
    print("saved", target.name, img.size)
