"""Turn the private-use characters left by write_sections.py in the Word equations back into bold vectors
(m:sty = b). Run after build_math.ps1: py -3.14 fix_bold.py <docx>"""
import copy
import re
import shutil
import sys
import tempfile
import zipfile

from lxml import etree

BOLD = "nt" "rdavAWJ0θ"  # same order as BOLD in write_sections.py (𝐧𝐭𝐫𝐝𝐚𝐯𝐀𝐖𝐉𝟎𝛉)
FROM_PUA = {chr(0xE000 + k): c for k, c in enumerate(BOLD)}
HAT_PUA = {"": "n", "": "r"}  # bold vectors with a hat accent (HATTED in write_sections.py)
FROM_PUA.update(HAT_PUA)
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
q = lambda t: f"{{{M}}}{t}"

path = sys.argv[1]
with zipfile.ZipFile(path) as z:
    items = {n: z.read(n) for n in z.namelist()}
root = etree.fromstring(items["word/document.xml"])
n = 0
for r in list(root.iter(q("r"))):
    t = r.find(q("t"))
    if t is None or not t.text or not any(ch in FROM_PUA for ch in t.text):
        continue
    parent, idx = r.getparent(), r.getparent().index(r)
    parent.remove(r)
    for k, seg in enumerate(re.findall(r"[\ue100-\ue1ff]|[\ue000-\ue0ff]+|[^\ue000-\ue1ff]+", t.text)):
        nr = copy.deepcopy(r)
        nr.find(q("t")).text = "".join(FROM_PUA.get(ch, ch) for ch in seg)
        if seg[0] in FROM_PUA:
            rpr = nr.find(q("rPr"))
            if rpr is None:
                rpr = etree.Element(q("rPr"))
                nr.insert(0, rpr)
            for s in rpr.findall(q("sty")):
                rpr.remove(s)
            sty = etree.SubElement(rpr, q("sty"))
            sty.set(q("val"), "b")
            n += 1
        if seg[0] in HAT_PUA:  # wrap each hatted vector in an accent object
            acc = etree.Element(q("acc"))
            pr = etree.SubElement(acc, q("accPr"))
            etree.SubElement(pr, q("chr")).set(q("val"), "̂")
            etree.SubElement(acc, q("e")).append(nr)
            nr = acc
        parent.insert(idx + k, nr)
left = sum(1 for t in root.iter(q("t"), "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")
           if t.text and re.search(r"[\ue000-\ue1ff]", t.text))
items["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
tmp = tempfile.mktemp(suffix=".docx")
with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        zout.writestr(info, items[info.filename])
shutil.move(tmp, path)
print(f"bold runs: {n}, private-use characters left: {left}")
