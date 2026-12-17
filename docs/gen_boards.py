"""Generate TikZ drawings of the three breadboards for the SAC build guide."""

DX = 0.355   # cm per column
NCOL = 46
# y positions (cm) of rows and rails
Y = {
    'TO': 6.55, 'TI': 6.15,          # top outer (GND), top inner (REST)
    'a': 5.55, 'b': 5.2, 'c': 4.85, 'd': 4.5, 'e': 4.15,
    'f': 3.35, 'g': 3.0, 'h': 2.65, 'i': 2.3, 'j': 1.95,
    'BI': 1.35, 'BO': 0.95,          # bottom inner (GND), bottom outer (5V)
}

def P(col, row):
    return f"({col*DX:.3f},{Y[row]:.3f})"

def base(title_rails):
    top_outer, top_inner, bot_inner, bot_outer = title_rails
    L = []
    w = (NCOL + 1) * DX
    L.append(r"\fill[black!4,rounded corners=2pt] (0,0.6) rectangle (%.3f,6.9);" % w)
    L.append(r"\fill[black!12] (0.1,3.62) rectangle (%.3f,3.88);" % (w - 0.1))
    rails = [('TO', top_outer), ('TI', top_inner), ('BI', bot_inner), ('BO', bot_outer)]
    colmap = {'GND': 'gndc', 'REST': 'restc', '5V': 'vcc'}
    for r, name in rails:
        c = colmap[name]
        L.append(r"\draw[%s,line width=1.1pt] (%.3f,%.3f) -- (%.3f,%.3f);" % (c, DX * 0.6, Y[r], w - DX * 0.6, Y[r]))
        L.append(r"\node[font=\tiny\bfseries,%s,anchor=east] at (%.3f,%.3f) {%s};" % (c, 0.0, Y[r], name))
    for col in range(1, NCOL + 1):
        for r in 'abcdefghij':
            L.append(r"\fill[black!35] %s circle (0.022);" % P(col, r))
        if col % 5 == 0 or col == 1:
            L.append(r"\node[font=\tiny,black!60] at (%.3f,%.3f) {%d};" % (col * DX, 5.85, col))
            L.append(r"\node[font=\tiny,black!60] at (%.3f,%.3f) {%d};" % (col * DX, 1.65, col))
    for r in 'abcdefghij':
        L.append(r"\node[font=\tiny,black!60] at (%.3f,%.3f) {%s};" % ((NCOL + 0.7) * DX, Y[r], r))
    return L

def rail_pt(col, rail):
    return f"({col*DX:.3f},{Y[rail]:.3f})"

def res(a, b, label, color='resc'):
    return (r"\draw[thick,black!70] %s -- node[sloped,fill=%s,draw=black!70,inner sep=0.6pt,"
            r"minimum height=0.13cm,font=\fontsize{4}{4}\selectfont] {%s} %s;" % (a, color, label, b))

def cap(a, b, label=r'1\,\textmu F'):
    return (r"\draw[thick,black!70] %s -- node[sloped,fill=capc,draw=black!70,inner sep=0.6pt,"
            r"minimum height=0.13cm,font=\fontsize{4}{4}\selectfont] {%s} %s;" % (a, label, b))

def wire(a, b, color='black'):
    return r"\draw[%s,line width=0.8pt] %s -- %s;" % (color, a, b)

def stub(col, row, text, direction='up', color='wirec', k=0):
    x, y = col * DX, Y[row]
    if direction == 'up':
        xm, xo = x + k * 0.1, x + k * 0.24
        return (r"\fill[%s] (%.3f,%.3f) circle (0.04); \draw[%s,line width=0.7pt,-{Stealth[length=1.2mm]}] (%.3f,%.3f) -- (%.3f,%.3f) -- (%.3f,%.3f) -- (%.3f,%.3f) -- (%.3f,%.3f) "
                r"node[above,font=\fontsize{4.5}{5}\selectfont,inner sep=0.5pt,rotate=70,anchor=south west] {%s};"
                % (color, x, y, color, x, y, xm, y + 0.1, xm, 6.75, xo, 7.0, xo, 7.15, text))
    else:
        return (r"\draw[%s,line width=0.7pt,-{Stealth[length=1.2mm]}] (%.3f,%.3f) -- (%.3f,%.3f) "
                r"node[below,font=\fontsize{4.5}{5}\selectfont,inner sep=0.5pt,rotate=60,anchor=north east] {%s};"
                % (color, x, y, x, 0.45, text))

def label_node(col, text):
    return r"\node[font=\fontsize{5}{5}\selectfont\bfseries,fill=white,inner sep=0.8pt,rounded corners=1pt] at (%.3f,%.3f) {%s};" % ((col + 2.5) * DX, 3.75, text)

def tree_board(names, taps, soma_copy=False):
    """names: list of 9 node labels left->right. Position 4 (index) is soma or soma copy."""
    L = base(('GND', 'REST', 'GND', '5V'))
    pos = [3, 8, 13, 18, 23, 28, 33, 38, 43]
    for idx, (X, nm) in enumerate(zip(pos, names)):
        is_somacopy = soma_copy and idx == 4
        # link main a -> ext a
        L.append(r"\draw[linkc,line width=1pt] %s to[bend left=70] %s;" % (P(X, 'a'), P(X + 1, 'a')))
        if not is_somacopy:
            L.append(cap(P(X, 'b'), rail_pt(X, 'TI')))
            L.append(res(P(X, 'c'), rail_pt(X - 1.6, 'TI'), '100k'))
            L.append(res(P(X, 'e'), P(X, 'f'), '100k'))
            L.append(r"\draw[ldrc,line width=0.8pt,-{Stealth[length=1.2mm]}] %s -- (%.3f,%.3f) node[below,font=\fontsize{4.5}{5}\selectfont,inner sep=0.5pt] {LDR %s};" % (P(X, 'g'), X * DX, 0.45, nm))
        # axial resistor to next node
        if idx < 8:
            L.append(res(P(X + 1, 'd'), P(pos[idx + 1], 'd'), '22k', 'axc'))
        L.append(label_node(X, nm))
    seen = {}
    for (col, row, text, d) in taps:
        k = seen.get(col, 0); seen[col] = k + 1
        L.append(stub(col, row, text, d, k=k))
    return L

def chip(c0, npins, name, pinlabels):
    """DIP straddling trench, notch left; pins 1..n/2 on row f from c0, rest on row e back."""
    half = npins // 2
    L = []
    x0, x1 = (c0 - 0.4) * DX, (c0 + half - 1 + 0.4) * DX
    L.append(r"\fill[black!80,rounded corners=0.5pt] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (x0, Y['f'] + 0.12, x1, Y['e'] - 0.12))
    L.append(r"\fill[white] (%.3f,%.3f) circle (0.06);" % (x0 + 0.06, 3.75))
    L.append(r"\node[white,font=\fontsize{4.5}{5}\selectfont\bfseries] at (%.3f,%.3f) {%s};" % ((x0 + x1) / 2, 3.75, name))
    for p in range(1, npins + 1):
        if p <= half:
            col, row, yo = c0 + p - 1, 'f', -0.17
        else:
            col, row, yo = c0 + npins - p, 'e', 0.17
        L.append(r"\fill[black!50] %s circle (0.04);" % P(col, row))
        L.append(r"\node[font=\fontsize{3.5}{4}\selectfont,black!70] at (%.3f,%.3f) {%d};" % (col * DX + 0.1, Y[row] + yo + (0.0), p))
    return L

def pin_pos(c0, npins, p):
    half = npins // 2
    if p <= half:
        return c0 + p - 1, 'f'
    return c0 + npins - p, 'e'

def board3():
    L = base(('GND', 'REST', 'GND', '5V'))
    # REST divider at column 5 (lower strip)
    L.append(res(rail_pt(4.2, 'BO'), P(5, 'j'), '1k'))
    L.append(res(P(5, 'h'), rail_pt(6.6, 'BI'), '220'))
    L.append(r"\draw[restc,line width=0.9pt] %s .. controls (%.3f,4.0) and (%.3f,6.0) .. %s;" % (P(5, 'f'), 6.5 * DX, 6.5 * DX, rail_pt(7.5, 'TI')))
    L.append(r"\node[font=\fontsize{4.5}{5}\selectfont,restc,align=center] at (%.3f,%.3f) {REST\\divider};" % (5 * DX, 3.75))
    L.append(r"\draw[densely dashed,capc!70!black,thick] %s -- node[sloped,fill=capc!40,draw=black!50,inner sep=0.5pt,font=\fontsize{3.5}{4}\selectfont]{opt. 1\textmu F} %s;" % (P(4, 'i'), rail_pt(3.2, 'BI')))
    L.append(r"\draw[linkc,line width=0.6pt] %s -- %s;" % (P(4, 'i'), P(5, 'i')))
    # Chips
    U1, U2, U3 = 13, 23, 34
    L += chip(U1, 14, 'U1 CD4066', None)
    L += chip(U2, 14, 'U2 CD4066', None)
    L += chip(U3, 16, 'U3 CD4051', None)
    def pp(c0, n, p, row_override=None):
        col, row = pin_pos(c0, n, p)
        return col, row
    # --- U1 power
    c, r = pin_pos(U1, 14, 14); L.append(stub(c, 'a', '5V rail (pin 14)', 'up', 'vcc'))
    c, r = pin_pos(U1, 14, 7);  L.append(wire(P(c, 'j'), rail_pt(c, 'BI'), 'gndc'))
    # U1 SwC: pin 8 <- E2, pin 9 -> 10k -> REST ; ctrl 6 <- D2 (+100k pulldown)
    c, r = pin_pos(U1, 14, 8);  L.append(stub(c, 'b', 'E2 (shunt)', 'up'))
    c, r = pin_pos(U1, 14, 9);  L.append(res(P(c, 'a'), rail_pt(c + 0.9, 'TI'), '10k', 'shc'))
    c, r = pin_pos(U1, 14, 6);  L.append(stub(c, 'g', 'D2', 'down', 'dig')); L.append(res(P(c, 'j'), rail_pt(c + 0.9, 'BI'), '100k'))
    # U1 SwD: pin 11 <- soma, pin 10 -> 10k -> REST ; ctrl 12 <- D3
    c, r = pin_pos(U1, 14, 11); L.append(stub(c, 'b', 'SOMA (shunt)', 'up'))
    c, r = pin_pos(U1, 14, 10); L.append(res(P(c, 'a'), rail_pt(c - 0.9, 'TI'), '10k', 'shc'))
    c, r = pin_pos(U1, 14, 12); L.append(stub(c, 'c', 'D3', 'up', 'dig')); L.append(res(P(c, 'a'), rail_pt(c - 0.9, 'TO'), '100k'))
    # U1 SwA: pin 1 <- E2, pin 2 -> 10k -> GND ; ctrl 13 <- D5
    c, r = pin_pos(U1, 14, 1);  L.append(stub(c, 'g', 'E2 (hyperpol.)', 'down'))
    c, r = pin_pos(U1, 14, 2);  L.append(res(P(c, 'j'), rail_pt(c + 0.9, 'BI'), '10k', 'shc'))
    c, r = pin_pos(U1, 14, 13); L.append(stub(c, 'c', 'D5', 'up', 'dig')); L.append(res(P(c, 'a'), rail_pt(c - 1.2, 'TO'), '100k'))
    # U1 SwB unused: ctrl 5 -> GND
    c, r = pin_pos(U1, 14, 5);  L.append(wire(P(c, 'j'), rail_pt(c, 'BI'), 'gndc'))
    # --- U2
    c, r = pin_pos(U2, 14, 14); L.append(stub(c, 'a', '5V rail (pin 14)', 'up', 'vcc'))
    c, r = pin_pos(U2, 14, 7);  L.append(wire(P(c, 'j'), rail_pt(c, 'BI'), 'gndc'))
    c, r = pin_pos(U2, 14, 8);  L.append(stub(c, 'b', 'E4 (shunt)', 'up'))
    c, r = pin_pos(U2, 14, 9);  L.append(res(P(c, 'a'), rail_pt(c - 0.9, 'TI'), '10k', 'shc'))
    c, r = pin_pos(U2, 14, 6);  L.append(stub(c, 'g', 'D4', 'down', 'dig')); L.append(res(P(c, 'j'), rail_pt(c + 0.9, 'BI'), '100k'))
    for p in (5,):
        c, r = pin_pos(U2, 14, p); L.append(wire(P(c, 'j'), rail_pt(c, 'BI'), 'gndc'))
    for p in (12, 13):
        c, r = pin_pos(U2, 14, p); L.append(wire(P(c, 'a'), rail_pt(c, 'TO'), 'gndc'))
    # --- U3 CD4051
    c, r = pin_pos(U3, 16, 16); L.append(stub(c, 'a', '5V rail (pin 16)', 'up', 'vcc'))
    for p in (6, 7, 8):
        c, r = pin_pos(U3, 16, p); L.append(wire(P(c, 'j'), rail_pt(c, 'BI'), 'gndc'))
    c, r = pin_pos(U3, 16, 3);  L.append(stub(c, 'g', 'Uno A5', 'down', 'ana'))
    for p, t in ((11, 'D8 (A)'), (10, 'D9 (B)'), (9, 'D10 (C)')):
        c, r = pin_pos(U3, 16, p); L.append(stub(c, 'b', t, 'up', 'dig'))
    for p, t in ((13, 'E1'), (14, 'E2'), (15, 'E3'), (12, 'W1')):
        c, r = pin_pos(U3, 16, p); L.append(stub(c, 'c', t, 'up'))
    for p, t in ((1, 'W2'), (5, 'W3'), (2, 'N2'), (4, 'S2')):
        c, r = pin_pos(U3, 16, p); L.append(stub(c, 'h', t, 'down'))
    return L

def wrap(lines):
    return "\\begin{tikzpicture}\n" + "\n".join(lines) + "\n\\end{tikzpicture}\n"

b1_taps = [
    (4, 'b', 'Uno A2 (W4 tip)', 'up'),
    (9, 'b', 'U3 X5 (W3)', 'up'),
    (14, 'b', 'U3 X4 (W2)', 'up'),
    (19, 'b', 'U3 X3 (W1)', 'up'),
    (24, 'b', 'Uno A4 (soma)', 'up'),
    (24, 'c', 'U1 pin 11', 'up'),
    (24, 'e', 'Board 2 col 23', 'up'),
    (29, 'b', 'U3 X0 (E1)', 'up'),
    (34, 'b', 'U3 X1 (E2)', 'up'),
    (34, 'c', 'U1 pin 8', 'up'),
    (34, 'e', 'U1 pin 1', 'up'),
    (39, 'b', 'U3 X2 (E3)', 'up'),
    (44, 'b', 'Uno A0 (E4 tip)', 'up'),
    (44, 'c', 'U2 pin 8', 'up'),
]
b2_taps = [
    (4, 'b', 'Uno A1 (N4 tip)', 'up'),
    (14, 'b', 'U3 X6 (N2)', 'up'),
    (23, 'b', 'from Board 1 col 24', 'up'),
    (34, 'b', 'U3 X7 (S2)', 'up'),
    (44, 'b', 'Uno A3 (S4 tip)', 'up'),
]

open('/home/claude/sac/board1.tex', 'w').write(wrap(tree_board(['W4', 'W3', 'W2', 'W1', 'SOMA', 'E1', 'E2', 'E3', 'E4'], b1_taps)))
open('/home/claude/sac/board2.tex', 'w').write(wrap(tree_board(['N4', 'N3', 'N2', 'N1', 'HUB', 'S1', 'S2', 'S3', 'S4'], b2_taps, soma_copy=True)))
open('/home/claude/sac/board3.tex', 'w').write(wrap(board3()))
print("ok")
