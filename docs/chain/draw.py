import math, cairosvg

P = 22                      # hole pitch (px)
X0, Y0 = 70, 330            # position of column 1 / top outer rail
NCOL = 63
def X(c): return X0 + (c - 1) * P
ROWY = {}
ROWY['T-'] = Y0; ROWY['T+'] = Y0 + P          # top outer (unused), top inner (REST)
for i, r in enumerate('abcde'): ROWY[r] = Y0 + 3 * P + i * P
for i, r in enumerate('fghij'): ROWY[r] = Y0 + 9 * P + i * P
ROWY['B-'] = Y0 + 15 * P; ROWY['B+'] = Y0 + 16 * P  # bottom inner GND, bottom outer 5V
def pt(c, r): return (X(c), ROWY[r])

COL = dict(c1=5, step=6, n=6)
mains = [COL['c1'] + k * COL['step'] for k in range(COL['n'])]   # 5 11 17 23 29 35
DIV = 45

out = []
def add(s): out.append(s)

BANDS = {'0': '#111', '1': '#7a4a1e', '2': '#d32f2f', '3': '#f57c00', '4': '#fbc02d',
         '5': '#388e3c', '6': '#1565c0', '7': '#7b1fa2', '8': '#757575', '9': '#fafafa', 'g': '#c9a227'}

def lead(p1, p2, w=2.2):
    add(f'<line x1="{p1[0]}" y1="{p1[1]}" x2="{p2[0]}" y2="{p2[1]}" stroke="#9aa3ab" stroke-width="{w}" stroke-linecap="round"/>')
    for p in (p1, p2):
        add(f'<circle cx="{p[0]}" cy="{p[1]}" r="3.2" fill="#c7ccd1" stroke="#6b7278" stroke-width="1"/>')

def body(p1, p2, inner, L=None, Wd=12):
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
    add(f'<g transform="translate({mx},{my}) rotate({ang})">{inner}</g>')

def resistor(p1, p2, code, L=34):
    lead(p1, p2)
    b = ''.join(f'<rect x="{-L/2+5+i*6.5}" y="-6" width="3.6" height="12" fill="{BANDS[ch]}"/>' for i, ch in enumerate(code))
    inner = (f'<rect x="{-L/2}" y="-6.5" width="{L}" height="13" rx="6" fill="#e9d3a6" stroke="#8a7350" stroke-width="1"/>' + b)
    body(p1, p2, inner)

def film_cap(p1, p2):
    lead(p1, p2)
    inner = ('<rect x="-12" y="-9" width="24" height="18" rx="4" fill="#d84315" stroke="#7f2a0e" stroke-width="1"/>'
             '<text x="0" y="3.5" font-size="9" text-anchor="middle" fill="#fff" font-family="DejaVu Sans" font-weight="bold" transform="rotate(90)">105</text>')
    body(p1, p2, inner)

def ldr(p1, p2):
    lead(p1, p2)
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 - 2
    add(f'<circle cx="{mx}" cy="{my}" r="13" fill="#f2b33d" stroke="#8a5a10" stroke-width="1.4"/>')
    add(f'<path d="M{mx-8},{my-5} h14 v3 h-14 v3 h14 v3 h-14" fill="none" stroke="#a0262a" stroke-width="1.6"/>')

def wire(p1, p2, color, bend=0.0, w=4.5):
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    cx, cy = mx - dy * bend, my + dx * bend
    d = f'M{p1[0]},{p1[1]} Q{cx},{cy} {p2[0]},{p2[1]}'
    add(f'<path d="{d}" fill="none" stroke="#00000055" stroke-width="{w+2.5}" stroke-linecap="round"/>')
    add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>')
    for p in (p1, p2):
        add(f'<rect x="{p[0]-3.5}" y="{p[1]-3.5}" width="7" height="7" fill="#444"/>')

def text(x, y, s, size=13, color='#1d2430', anchor='middle', weight='normal'):
    add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-family="DejaVu Sans" font-weight="{weight}">{s}</text>')

W = X(NCOL) + 130
H = 1150
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
add(f'<rect width="{W}" height="{H}" fill="#f6f4ef"/>')
text(W / 2, 40, 'Simple artificial SAC: one 6-compartment dendrite on one breadboard', 24, weight='bold')
text(W / 2, 66, 'Uses all five 27 kΩ resistors as the axial links. Every compartment is identical. Node 1 = soma end, node 6 = tip end.', 14, '#4a5260')

# ---- breadboard body
bx0, by0 = X(1) - 30, Y0 - 22
add(f'<rect x="{bx0}" y="{by0}" width="{X(NCOL)-X(1)+60}" height="{ROWY["B+"]-Y0+44}" rx="10" fill="#fbfbf8" stroke="#c9c6bd" stroke-width="2"/>')
# rail stripes
for r, col, lab in (('T-', '#90a4ae', 'top outer rail: not used'), ('T+', '#2e7d32', 'top inner rail = REST (0.9 V)'),
                    ('B-', '#1565c0', 'bottom inner rail = GND'), ('B+', '#c62828', 'bottom outer rail = 5 V')):
    y = ROWY[r]
    add(f'<line x1="{X(1)-12}" y1="{y + (-11 if r in ("T-","B+") and r=="T-" else 11) if False else y}" x2="{X(NCOL)+12}" y2="{y}" stroke="{col}" stroke-width="16" stroke-opacity="0.13"/>')
    text(X(NCOL) + 16, y + 4, '', 11)
    text(X(1) - 34, y + 4, {'T-': '−', 'T+': 'R', 'B-': 'G', 'B+': '+'}[r], 13, col, 'end', 'bold')
# trench
add(f'<rect x="{X(1)-14}" y="{ROWY["e"]+13}" width="{X(NCOL)-X(1)+28}" height="{ROWY["f"]-ROWY["e"]-26}" fill="#e7e4db"/>')
# holes
for c in range(1, NCOL + 1):
    for r in list('abcdefghij') + ['T-', 'T+', 'B-', 'B+']:
        if r in ('T-', 'T+', 'B-', 'B+') and (c % 6 == 0):
            continue
        x, y = pt(c, r)
        add(f'<rect x="{x-3}" y="{y-3}" width="6" height="6" rx="1" fill="#4b4b4b" opacity="0.55"/>')
for c in (1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60):
    text(X(c), ROWY['a'] - 16, str(c), 10, '#7d7d7d')
    text(X(c), ROWY['j'] + 22, str(c), 10, '#7d7d7d')
for r in 'abcdefghij':
    text(X(1) - 18, ROWY[r] + 4, r, 11, '#7d7d7d')
# rail labels on the right
for r, col, lab in (('T-', '#78909c', 'not used'), ('T+', '#2e7d32', 'REST 0.9 V'), ('B-', '#1565c0', 'GND'), ('B+', '#c62828', '5 V')):
    text(X(NCOL) + 18, ROWY[r] + 4, lab, 12, col, 'start', 'bold')

# ---- light path over LDR row
add(f'<rect x="{X(mains[0])-26}" y="{ROWY["h"]-17}" width="{X(mains[-1]+1)-X(mains[0])+52}" height="34" rx="17" fill="#ffe57f" opacity="0.35" stroke="#e0b400" stroke-dasharray="6 4"/>')
# ---- compartments
uno_pins = ['A0', 'A1', 'A2', 'A3', 'A4', 'A5']
wire_cols = ['#8e24aa', '#3949ab', '#00897b', '#7cb342', '#fb8c00', '#e53935']
for k, c in enumerate(mains):
    e = c + 1
    # compartment shading
    add(f'<rect x="{X(c)-11}" y="{ROWY["a"]-11}" width="{2*P}" height="{ROWY["j"]-ROWY["a"]+22}" rx="6" fill="#ffd54f" opacity="0.13"/>')
    wire(pt(c, 'a'), pt(e, 'a'), '#212121', 0, 4)                           # link main <-> extension
    film_cap(pt(c, 'b'), (X(c) - 0.0, ROWY['T+']))                         # C to REST
    resistor(pt(e, 'b'), (X(e), ROWY['T+']), '104g')                       # R_leak 100k to REST (from extension column)
    resistor(pt(c, 'e'), pt(c, 'f'), '104g', L=30)                          # R_s across trench
    ldr(pt(c, 'h'), pt(e, 'h'))                                             # LDR
    wire(pt(e, 'j'), (X(e), ROWY['B+']), '#c62828', 0, 4)                   # LDR to 5 V
    text(X(c) + P / 2, ROWY['B+'] + 30, f'node {k+1}', 13, '#5d4037', weight='bold')
    text(X(c) + P / 2, ROWY['B+'] + 46, ('soma end' if k == 0 else 'tip end' if k == 5 else ''), 11, '#5d4037')
for k in range(5):
    resistor(pt(mains[k] + 1, 'd'), pt(mains[k + 1], 'd'), '273g')         # 27k axial

# ---- REST divider at column 45-46
resistor((X(DIV), ROWY['B+']), pt(DIV, 'j'), '102g', L=26)                 # 1k from 5V
resistor(pt(DIV, 'g'), (X(DIV + 2), ROWY['B-']), '221g', L=26)             # 220 to GND
wire(pt(DIV, 'f'), (X(DIV), ROWY['T+']), '#2e7d32', -0.18, 4.5)            # divider -> REST rail
text(X(DIV) + 4, ROWY['B+'] + 30, 'REST divider', 13, '#2e7d32', weight='bold')
text(X(DIV) + 4, ROWY['B+'] + 46, '1 kΩ + 220 Ω', 11, '#2e7d32')
text(W/2, ROWY['B+'] + 80, '☀  Sweep a 15 mm bar of light along the yellow LDR row: soma → tip, then tip → soma. Keep wires and hands out of the light path.', 14, '#6b5500', weight='bold')

# ---- Arduino Uno (above the board)
ux, uy, uw, uh = X(1) - 40, 96, X(41) - X(1) + 40, 120
add(f'<rect x="{ux}" y="{uy}" width="{uw}" height="{uh}" rx="12" fill="#0f6e88" stroke="#08495b" stroke-width="2"/>')
text(ux + uw / 2 + 40, uy + 48, 'Arduino Uno', 22, '#e8f7fb', weight='bold')
text(ux + uw / 2 + 40, uy + 70, 'USB to laptop · logs A0–A5 at 100 Hz', 12, '#cfeaf2')
hdr_y = uy + uh - 16
pin_x = {'5V': X(1), 'GND': X(3)+4}
for k, c in enumerate(mains):
    pin_x[uno_pins[k]] = X(c + 2)
for p, x in pin_x.items():
    add(f'<rect x="{x-8}" y="{hdr_y-8}" width="16" height="16" fill="#111"/>')
    text(x, hdr_y - 14, p, 12, '#ffffff', weight='bold')
wire((X(1), ROWY['B+']), (pin_x['5V'], hdr_y), '#c62828', 0, 5)
wire((X(3), ROWY['B-']), (pin_x['GND'], hdr_y), '#1a1a1a', 0, 5)
for k, c in enumerate(mains):
    wire(pt(c + 1, 'c'), (pin_x[uno_pins[k]], hdr_y), wire_cols[k], -0.06, 3.6)

# ---- legend / parts list
lx, ly0 = X(36), ROWY['B+'] + 140
add(f'<rect x="{lx-18}" y="{ly0-26}" width="{W-lx-30}" height="270" rx="10" fill="#ffffff" stroke="#d6d2c8"/>')
text(lx, ly0, 'Parts (whole build)', 15, weight='bold', anchor='start')
rows = [('27 kΩ (red-violet-orange)', '×5', 'axial links between nodes'),
        ('100 kΩ (brown-black-yellow)', '×12', '6 leak (to REST) + 6 series (to LDR)'),
        ('1 µF film capacitor ("105")', '×6', 'one per node, to REST'),
        ('LDR', '×6', 'one per node, other leg to 5 V'),
        ('1 kΩ + 220 Ω', '×1 each', 'REST divider (0.9 V)'),
        ('Jumper wires', '~22', 'links, 5 V, readouts, power')]
for i, (a, b, cmt) in enumerate(rows):
    y = ly0 + 30 + i * 34
    text(lx, y, a, 13, anchor='start', weight='bold')
    text(lx + 270, y, b, 13, '#b23c17', 'start', 'bold')
    text(lx, y + 15, cmt, 11, '#5a6270', 'start')

# ---- per-compartment key (zoom explanation)
ky = ROWY['B+'] + 85
text(X(1), ky + 40, 'One compartment (node 1 = columns 5 and 6):', 15, anchor='start', weight='bold')
key = ['col 5 a ↔ col 6 a: short black link (columns 5 and 6 become one node)',
       'col 5 b → REST rail: 1 µF capacitor',
       'col 6 b → REST rail: 100 kΩ leak resistor',
       'col 6 c → Uno A0 (nodes 2–6 → A1–A5)',
       'col 6 d → col 11 d: 27 kΩ to the next node',
       'col 5 e → col 5 f: 100 kΩ across the centre gap',
       'col 5 h + col 6 h: the LDR',
       'col 6 j → 5 V rail: red jumper',
       'Repeat every 6 columns: 5, 11, 17, 23, 29, 35']
for i, s in enumerate(key):
    text(X(1), ky + 68 + i * 22, '• ' + s, 13, '#2b3340', 'start')
text(X(1), ky + 68 + 9 * 22 + 30, 'Check first: rails are often split mid-board. Beep col 1 to col 63 on each rail; bridge any gap.', 13, '#b23c17', 'start', 'bold')

add('</svg>')
svg = '\n'.join(out)
open('breadboard.svg', 'w').write(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to='breadboard.png', output_width=W * 2)
print(W, H)
