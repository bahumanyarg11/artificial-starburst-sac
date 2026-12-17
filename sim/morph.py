"""Passive cable model of reconstructed starburst amacrine cells (NeuronC morphology files released
with Ding et al. 2016, ModelDB 223890). Conductance-based excitatory inputs driven by a moving bar."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

def load(path):
    rows = []
    for line in open(path):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        f = line.split()
        try:
            d0 = float(f[2])
        except ValueError:
            d0 = 8.0   # 'dSomaDia' placeholder in the mouse file: typical SAC soma diameter
        rows.append((int(f[0]), int(f[1]), d0, float(f[3]), float(f[4]), float(f[5]), f[6]))
    ids = {r[0]: i for i, r in enumerate(rows)}
    par = np.array([ids.get(r[1], -1) if r[1] != r[0] else -1 for r in rows])
    dia = np.array([r[2] for r in rows]) * 1e-6
    xyz = np.array([[r[3], r[4], r[5]] for r in rows]) * 1e-6
    reg = np.array([r[6] for r in rows])
    soma = np.where(reg == 'SOMA')[0]
    root = soma[0]
    # some files have several soma nodes; merge them into the root by re-parenting
    for s in soma[1:]:
        par[par == s] = root
    keep = np.ones(len(rows), bool); keep[soma[1:]] = False
    # reindex
    newid = -np.ones(len(rows), int); newid[keep] = np.arange(keep.sum())
    par2 = np.array([newid[p] if p >= 0 else -1 for p in par[keep]])
    xyz, dia, reg = xyz[keep], dia[keep], reg[keep]
    root = newid[root]
    xyz = xyz - xyz[root]
    return dict(par=par2, dia=dia, xyz=xyz, reg=reg, root=root)

def build(m, Rm=1.0, Ra=2.0, Cm=1e-2):
    """Rm in ohm m^2 (1e4 ohm cm^2 = 1 ohm m^2), Ra in ohm m (200 ohm cm = 2 ohm m), Cm in F/m^2."""
    n = len(m['par'])
    area = np.zeros(n); G = sp.lil_matrix((n, n)); seglen = np.zeros(n)
    for i, p in enumerate(m['par']):
        if p < 0:
            continue
        L = max(np.linalg.norm(m['xyz'][i] - m['xyz'][p]), 0.05e-6)
        d = m['dia'][i] if m['reg'][i] != 'SOMA' else m['dia'][p]
        d = max(d, 0.05e-6)
        a = np.pi * d * L
        area[i] += a / 2; area[p] += a / 2
        seglen[i] += L / 2; seglen[p] += L / 2
        g = np.pi * d ** 2 / (4 * Ra * L)
        G[i, i] += g; G[p, p] += g; G[i, p] -= g; G[p, i] -= g
    r = m['root']; ds = m['dia'][r]
    area[r] += np.pi * ds ** 2
    children = np.bincount(m['par'][m['par'] >= 0], minlength=n)
    tips = np.where((children == 0) & (np.arange(n) != r))[0]
    return dict(G=G.tocsr(), C=area * Cm, gl=area / Rm, seglen=seglen, tips=tips, xyz=m['xyz'], n=n,
                tau=Rm * Cm, root=r)

def run(c, theta, v, w, extent, gsyn_per_m, Esyn=0.06, tau_syn=5e-3, dt=2e-4, tail=0.05, sat=True):
    """Voltages relative to rest (rest = 0). Inputs: conductance per unit dendritic length times light.
    sat=False makes inputs pure currents (linear) for comparison."""
    n = c['n']
    u = np.array([np.cos(theta), np.sin(theta)])
    s = c['xyz'][:, :2] @ u
    dur = (2 * extent + 2 * w) / v
    t = np.arange(0, dur + tail, dt)
    A0 = (sp.diags(c['C'] / dt) + c['G'] + sp.diags(c['gl'])).tocsc()
    V = np.zeros(n); x = np.zeros(n)
    peak = np.zeros(n)
    gmax = gsyn_per_m * c['seglen']
    if not sat:
        lu = spla.splu(A0)
    for tt in t:
        centre = -extent - w + v * tt
        lit = (np.abs(s - centre) < w / 2).astype(float)
        x += (lit - x) * dt / tau_syn
        g = gmax * x
        if sat:
            A = A0 + sp.diags(g)
            V = spla.spsolve(A.tocsc(), c['C'] / dt * V + g * Esyn)
        else:
            V = lu.solve(c['C'] / dt * V + g * Esyn)
        np.maximum(peak, V, out=peak)
    return peak

def tip_dsi(c, v, w, extent, gsyn_per_m, ndir=8, sat=True, rmin=0.6):
    """DSI for each distal tip, using the bar direction closest to the tip's outward angle."""
    angs = np.arange(ndir) * 2 * np.pi / ndir
    peaks = np.array([run(c, a, v, w, extent, gsyn_per_m, sat=sat) for a in angs])   # (ndir, n)
    tips = c['tips']
    rr = np.linalg.norm(c['xyz'][tips, :2], axis=1)
    tips = tips[rr > rmin * rr.max()]
    out = []
    for tp in tips:
        ang = np.arctan2(c['xyz'][tp, 1], c['xyz'][tp, 0]) % (2 * np.pi)
        k = int(np.round(ang / (2 * np.pi / ndir))) % ndir
        kn = (k + ndir // 2) % ndir
        out.append((peaks[k, tp] - peaks[kn, tp]) / (peaks[k, tp] + peaks[kn, tp]))
    return np.array(out), peaks
