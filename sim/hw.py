"""Simulation of the solder-free artificial starburst amacrine cell (SAC) circuit.

Nodes: 0 = soma; arm a in (E,N,W,S) = (0,1,2,3), compartment k = 1..4 -> index 1 + 4a + (k-1).
Every compartment: C to REST, R_leak to REST, LDR + R_s from 5 V (optionally via an RC pre-filter),
axial R_ax to neighbours. All quantities SI. Batched over B circuit instances (Monte Carlo).
"""
import numpy as np

ARMS = ['E', 'N', 'W', 'S']
ARM_ANG = np.array([0.0, 90.0, 180.0, 270.0]) * np.pi / 180
N = 17
VCC, VREST = 5.0, 0.9

def idx(a, k):
    return 1 + 4 * a + (k - 1)

def name(i):
    if i == 0:
        return 'SOMA'
    a, k = divmod(i - 1, 4)
    return f"{ARMS[a]}{k+1}"

def edges():
    E = []
    for a in range(4):
        E.append((0, idx(a, 1)))
        for k in range(1, 4):
            E.append((idx(a, k), idx(a, k + 1)))
    return E

EDGES = edges()

def positions(spacing=15e-3, twist_deg=0.0):
    """LDR positions (m). twist_deg > 0 bends each arm into a spiral: compartment k at angle +k*twist."""
    P = np.zeros((N, 2))
    for a in range(4):
        for k in range(1, 5):
            r = spacing * k
            ang = ARM_ANG[a] + np.deg2rad(twist_deg) * k
            P[idx(a, k)] = r * np.cos(ang), r * np.sin(ang)
    return P

DEFAULT = dict(
    C=1e-6, Rleak=100e3, Rax=22e3, Rs=100e3,
    R10=10e3, gamma=0.7, tau_on=0.020, tau_off=0.030,     # CdS LDR: R(E)=R10*(E/10 lux)^-gamma
    E_on=200.0, E_off=1.0, E_cover=0.02,                   # lux: bar, black screen, taped-over LDR
    prefilter=False, Cf=None, Rf1=47e3, Rf2=47e3,          # pre-filter: LDR->Rf1->[Cf to REST]->Rf2->node
    Rs_vec=None,                                           # per-node series resistor override
    shunts=(),                                             # list of (node, R_shunt, target_voltage)
    aperture=5e-3,                                         # LDR sensing diameter (m)
)

def make_params(B=1, rng=None, tol=None, **over):
    """Return dict of per-instance arrays of shape (B, N) / (B, n_edges). tol: dict of relative sigmas."""
    p = dict(DEFAULT); p.update(over)
    rng = rng or np.random.default_rng(0)
    tol = tol or {}
    def draw(val, shape, sig):
        val = np.broadcast_to(np.asarray(val, float), shape).copy()
        if sig:
            val *= np.clip(1 + sig * rng.standard_normal(shape), 0.3, 3.0)
        return val
    def draw_log(val, shape, sig):
        val = np.broadcast_to(np.asarray(val, float), shape).copy()
        if sig:
            val *= np.exp(sig * rng.standard_normal(shape))
        return val
    out = dict(p)
    out['C_'] = draw(p['C'], (B, N), tol.get('C', 0))
    out['Rleak_'] = draw(p['Rleak'], (B, N), tol.get('R', 0))
    out['Rax_'] = draw(p['Rax'], (B, len(EDGES)), tol.get('R', 0))
    rs = p['Rs'] if p['Rs_vec'] is None else np.asarray(p['Rs_vec'])
    out['Rs_'] = draw(rs, (B, N), tol.get('R', 0))
    out['R10_'] = draw_log(p['R10'], (B, N), tol.get('LDR', 0))
    out['gamma_'] = draw(p['gamma'], (B, N), tol.get('gamma', 0))
    out['tau_on_'] = draw(p['tau_on'], (B, N), tol.get('tau', 0))
    out['tau_off_'] = draw(p['tau_off'], (B, N), tol.get('tau', 0))
    if p['prefilter']:
        cf = np.asarray(p['Cf'], float)
        out['Cf_'] = draw(cf, (B, N), tol.get('C', 0))
        out['Rf1_'] = draw(p['Rf1'], (B, N), tol.get('R', 0))
        out['Rf2_'] = draw(p['Rf2'], (B, N), tol.get('R', 0))
    return out

def g_of_E(E, R10, gamma):
    return (np.maximum(E, 1e-3) / 10.0) ** gamma / R10

def coverage(d, w, ap):
    """Fraction of a disk-like aperture (width ap) covered by a bar of width w, d = signed distance."""
    lo = np.clip((d + w / 2 + ap / 2) / ap, 0, 1)
    hi = np.clip((w / 2 + ap / 2 - d) / ap, 0, 1)
    return np.clip(lo + hi - 1, 0, 1)

def bar_light(P, theta, v, t, w=15e-3, ap=5e-3, extent=0.09):
    """Moving bar along unit vector at angle theta, speed v. Returns light fraction (len(t), N)."""
    u = np.array([np.cos(theta), np.sin(theta)])
    s = P @ u                                     # projection of each LDR
    centre = -extent - w + v * t                  # bar centre along u
    d = s[None, :] - centre[:, None]
    return coverage(d, w, ap)

def rot_light(P, omega, t, w=15e-3, ap=5e-3, phi0=None):
    """A bar (infinite line through the centre) rotating at angular speed omega (rad/s, + = CCW)."""
    phi = (phi0 if phi0 is not None else 0.0) + omega * t
    n = np.stack([-np.sin(phi), np.cos(phi)], 1)  # normal of the line
    d = n @ P.T                                    # perpendicular distance (len(t), N)
    return coverage(d, w, ap)

def simulate(prm, light, dt=2.5e-4, cover=None, record=None):
    """light: (T, N) fraction in [0,1] (same for all B). Returns V (T, B, N) or recorded nodes."""
    B = prm['C_'].shape[0]
    T = light.shape[0]
    E = prm['E_off'] + (prm['E_on'] - prm['E_off']) * light          # (T, N)
    if cover is not None:
        E = np.where(cover[None, :], prm['E_cover'], E)
    V = np.full((B, N), VREST)
    g = g_of_E(np.broadcast_to(E[0], (B, N)), prm['R10_'], prm['gamma_'])
    pre = prm['prefilter']
    if pre:
        Pf = np.full((B, N), VREST)
        haspf = np.asarray(prm['Cf']) > 0
    rec = np.empty((T, B, N if record is None else len(record)))
    ei = np.array([e[0] for e in EDGES]); ej = np.array([e[1] for e in EDGES])
    Gax = 1.0 / prm['Rax_']
    Lap = np.zeros((B, N, N))
    for k_, (a_, b_) in enumerate(EDGES):
        Lap[:, a_, a_] += Gax[:, k_]; Lap[:, b_, b_] += Gax[:, k_]
        Lap[:, a_, b_] -= Gax[:, k_]; Lap[:, b_, a_] -= Gax[:, k_]
    shunts = prm['shunts']
    for n_ in range(T):
        gt = g_of_E(E[n_][None, :], prm['R10_'], prm['gamma_'])
        tau = np.where(gt > g, prm['tau_on_'], prm['tau_off_'])
        g = g + (gt - g) * (dt / tau)
        I = (VREST - V) / prm['Rleak_'] - np.einsum('bn,bnm->bm', V, Lap)
        if pre:
            # LDR -> Rf1 -> Pf ; Pf -> Rf2 -> V ; Cf from Pf to REST. Nodes without Cf: direct path via Rf1+Rf2.
            Iin_pf = (VCC - Pf) / (prm['Rf1_'] + 1.0 / g)
            Iout_pf = (Pf - V) / prm['Rf2_']
            dPf = (Iin_pf - Iout_pf) / np.where(haspf, prm['Cf_'], 1.0) * dt
            Pf = np.where(haspf, Pf + dPf, Pf)
            Idirect = (VCC - V) / (prm['Rf1_'] + prm['Rf2_'] + 1.0 / g)
            I += np.where(haspf, Iout_pf, Idirect)
        else:
            I += (VCC - V) / (prm['Rs_'] + 1.0 / g)
        for (node, Rsh, Vt) in shunts:
            I[:, node] += (Vt - V[:, node]) / Rsh
        V = V + I / prm['C_'] * dt
        rec[n_] = V if record is None else V[:, record]
    return rec

def time_axis(v, w=15e-3, extent=0.09, dt=2.5e-4, tail=0.6, lead=1.0):
    dur = (2 * extent + 2 * w) / v
    t = np.arange(-lead, dur + tail, dt)
    return t

def dsi(p_pref, p_null):
    return (p_pref - p_null) / (p_pref + p_null)

def tip_peaks(prm, theta, v, P=None, cover=None, dt=2.5e-4, nodes=None):
    P = positions() if P is None else P
    t = time_axis(v, dt=dt)
    L = bar_light(P, theta, v, np.maximum(t, 0), ap=prm['aperture'])
    L[t < 0] = 0
    V = simulate(prm, L, dt=dt, cover=cover)
    base = V[np.searchsorted(t, 0) - 1]          # rest level just before the bar arrives
    pk = (V - base[None]).max(0)                  # (B, N)
    return pk if nodes is None else pk[:, nodes], V, t
