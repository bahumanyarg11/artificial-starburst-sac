import re, os, shutil, sys, json, zipfile
from xml.sax.saxutils import escape
from PIL import Image
sys.path.insert(0, '/home/claude/el')
import content as C

SRC = '/tmp/rep/u'
OUT = '/home/claude/el/u'
PAGES = json.load(open('/home/claude/el/pages.json')) if os.path.exists('/home/claude/el/pages.json') else {}

shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(SRC, OUT)
doc = open(f'{OUT}/word/document.xml', encoding='utf-8').read()

P = '<w:p>'
def run(t, b=False, i=False, sz=None, font=None):
    rp = ''
    if font: rp += f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" />'
    if b: rp += '<w:b />'
    if i: rp += '<w:i />'
    if sz: rp += f'<w:sz w:val="{sz}" />'
    rp = f'<w:rPr>{rp}</w:rPr>' if rp else ''
    return f'<w:r>{rp}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
def para(runs, style=None, ppr=''):
    s = f'<w:pStyle w:val="{style}" />' if style else ''
    pp = f'<w:pPr>{s}{ppr}</w:pPr>' if (s or ppr) else ''
    return f'<w:p>{pp}{runs}</w:p>'
PB = '<w:p><w:r><w:br w:type="page" /></w:r></w:p>'

rels = open(f'{OUT}/word/_rels/document.xml.rels').read()
# drop old images
for k in range(1, 5):
    os.remove(f'{OUT}/word/media/image{k}.png')
rels = re.sub(r'<Relationship Id="rId(8|9|10|11)" [^>]*/>', '', rels)
img_n = [0]
def image(fn, wcm, cap):
    img_n[0] += 1
    k = img_n[0]
    ext = 'jpeg' if fn.endswith('.jpg') else 'png'
    tgt = f'media/fig{k}.{ext}'
    shutil.copy(f'/home/claude/el/{fn}', f'{OUT}/word/{tgt}')
    rid = f'rIdF{k}'
    global rels
    rels = rels.replace('</Relationships>', f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{tgt}" /></Relationships>')
    w, h = Image.open(f'/home/claude/el/{fn}').size
    cx = int(wcm * 360000); cy = int(cx * h / w)
    dr = (f'<w:r><w:rPr><w:noProof /></w:rPr><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}" />'
          f'<wp:effectExtent l="0" t="0" r="0" b="0" /><wp:docPr id="{100+k}" name="Figure {k}" /><wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1" /></wp:cNvGraphicFramePr>'
          f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
          f'<pic:nvPicPr><pic:cNvPr id="0" name="fig{k}.{ext}" /><pic:cNvPicPr /></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}" /><a:stretch><a:fillRect /></a:stretch></pic:blipFill>'
          f'<pic:spPr><a:xfrm><a:off x="0" y="0" /><a:ext cx="{cx}" cy="{cy}" /></a:xfrm><a:prstGeom prst="rect"><a:avLst /></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
    return (para(dr, ppr='<w:keepNext /><w:spacing w:after="40" /><w:jc w:val="center" />') +
            para(run(cap, i=True, sz=18), ppr='<w:spacing w:after="120" /><w:jc w:val="center" />'))

def cell(t, w, head=False, center=False):
    shd = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2F3" />' if head else ''
    jc = '<w:jc w:val="center" />' if (head or center) else ''
    return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa" />{shd}<w:vAlign w:val="center" /></w:tcPr>'
            f'<w:p><w:pPr><w:spacing w:before="20" w:after="20" />{jc}</w:pPr>{run(t, b=head, sz=18)}</w:p></w:tc>')
def table(headers, rows, widths, center_cols=()):
    g = ''.join(f'<w:gridCol w:w="{w}" />' for w in widths)
    x = ('<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid" /><w:tblW w:w="0" w:type="auto" /><w:jc w:val="center" />'
         '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1" /></w:tblPr>'
         f'<w:tblGrid>{g}</w:tblGrid>')
    tr = '<w:tr><w:trPr><w:cantSplit /><w:jc w:val="center" /></w:trPr>'
    x += tr + ''.join(cell(h, w, head=True) for h, w in zip(headers, widths)) + '</w:tr>'
    for r in rows:
        x += tr + ''.join(cell(c, w, center=(j in center_cols)) for j, (c, w) in enumerate(zip(r, widths))) + '</w:tr>'
    return x + '</w:tbl>'

figs, tabs = [], []
def render(blocks):
    out = ''
    for b in blocks:
        t = b[0]
        if t == 'h1': out += para(run(b[1]), 'Heading1')
        elif t == 'h2': out += para(run(b[1]), 'Heading2')
        elif t == 'p': out += para(run(b[1]))
        elif t == 'pi': out += para(run(b[1], i=True))
        elif t == 'kw': out += para(run(b[1], b=True) + run(b[2]), ppr='<w:spacing w:before="240" />')
        elif t == 'bul': out += ''.join(para(run(s), 'ListBullet') for s in b[1])
        elif t == 'num': out += ''.join(para(run(f'{k+1}. ' + s), ppr='<w:spacing w:after="60" /><w:ind w:left="397" w:hanging="284" />') for k, s in enumerate(b[1]))
        elif t == 'eq': out += para(run(b[1], b=True, sz=22), ppr='<w:jc w:val="center" />')
        elif t == 'code':
            rs = ''
            for k, line in enumerate(b[1]):
                br = '<w:br />' if k else ''
                rs += f'<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" /><w:sz w:val="18" /></w:rPr>{br}<w:t xml:space="preserve">{escape(line)}</w:t></w:r>'
            out += para(rs, ppr='<w:ind w:left="397" w:right="283" />')
        elif t == 'img':
            m = re.match(r'(Figure \d+\. .*?)(?:[.:](?:\s|$))', b[3]); figs.append(m.group(1) + '.')
            out += image(b[1], b[2], b[3])
        elif t == 'tbl':
            tabs.append(b[1])
            out += para(run(b[1], i=True, sz=18), ppr='<w:keepNext /><w:spacing w:before="120" w:after="60" /><w:jc w:val="center" />')
            cc = tuple(range(1, len(b[2]))) if b[1].startswith('Table 4') else ()
            out += table(b[2], b[3], b[4], cc)
            out += para('', ppr='<w:spacing w:after="0" />')
        elif t == 'pb': out += PB
    return out

body = render(C.ABSTRACT)
chap_xml = ''
for k, (name, blocks) in enumerate(C.CHAPTERS):
    chap_xml += para(run(f'{k+1}. {name.upper()}'), 'Heading1') + render(blocks) + PB
ref_xml = para(run('REFERENCES AND APPENDIX'), 'Heading1') + para(run('REFERENCES'), 'Heading2')
ref_xml += ''.join(para(run(r, sz=18), ppr='<w:spacing w:after="80" /><w:ind w:left="397" w:hanging="397" />') for r in C.REFS)
ref_xml += render(C.APPENDIX)

# contents page
rows = [[str(k+1), name, str(PAGES.get(str(k+1), ''))] for k, (name, _) in enumerate(C.CHAPTERS)]
rows.append(['References and Appendix', '', str(PAGES.get('ref', ''))])
cont = para(run('CONTENTS'), 'Heading1') + table(['Chapter', 'Title', 'Page'], rows, [1134, 6520, 1134], center_cols=(0, 2))
cont += para(run('LIST OF FIGURES'), 'Heading2') + ''.join(para(run(f), 'ListBullet') for f in figs)
cont += para(run('LIST OF TABLES'), 'Heading2') + ''.join(para(run(t), 'ListBullet') for t in tabs) + PB

# title page: keep template XML up to ABSTRACT heading, replace texts
b0 = doc.index('<w:body>') + len('<w:body>')
a = doc.rfind('<w:p ', 0, doc.index('>ABSTRACT<'))
title = doc[b0:a]
rep = [('SunFlower AI: A Bio-Inspired Simulation for Adaptive Solar Panel Tilt Selection', C.TITLE),
       ('1RV25CI022 ', '1RV25CI040'), ('Ananya Kamath', 'R. G. Bahumanya'),
       ('1RV25CI083', '1RV25CI002'), ('Laksha Jayadev', 'Aarya Choudhary'),
       ('1RV25CI006', '1RV25CI011'), ('Abhivandana M', 'Aditi Gorti'),
       ('1RV25CI086', '1RV25CI045'), ('Lekisha Malekar', 'Cheritha Kaiwar')]
for o, n in rep:
    assert o in title, o
    title = title.replace(o, escape(n))
sect = doc[doc.rindex('<w:sectPr'):doc.rindex('</w:body>')]
newdoc = doc[:b0] + title + body + cont + chap_xml + ref_xml + sect + doc[doc.rindex('</w:body>'):]
open(f'{OUT}/word/document.xml', 'w', encoding='utf-8').write(newdoc)
open(f'{OUT}/word/_rels/document.xml.rels', 'w').write(rels)
h = open(f'{OUT}/word/header1.xml', encoding='utf-8').read()
h = h.replace('SUNFLOWER AI: A BIO-INSPIRED SIMULATION FOR ADAPTIVE SOLAR PANEL TILT SELECTION', escape(C.HEADER))
open(f'{OUT}/word/header1.xml', 'w', encoding='utf-8').write(h)
core = open(f'{OUT}/docProps/core.xml', encoding='utf-8').read()
core = re.sub(r'<dc:title>.*?</dc:title>', f'<dc:title>{escape(C.TITLE)}</dc:title>', core)
core = re.sub(r'<dc:creator>.*?</dc:creator>', '<dc:creator>R. G. Bahumanya, Aarya Choudhary, Aditi Gorti, Cheritha Kaiwar</dc:creator>', core)
open(f'{OUT}/docProps/core.xml', 'w', encoding='utf-8').write(core)
if os.path.exists('/home/claude/el/thumb.jpeg'):
    shutil.copy('/home/claude/el/thumb.jpeg', f'{OUT}/docProps/thumbnail.jpeg')
fn = '/home/claude/el/Artificial SAC EL Report.docx'
if os.path.exists(fn): os.remove(fn)
os.system(f'cd {OUT} && zip -qXr "{fn}" . -x ".*"')
print('figs', len(figs), 'tabs', len(tabs))
