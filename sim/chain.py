"""As-built hardware: a single 6-node chain (node 1 = soma end ... node 6 = tip end).

Same component and photocell model as hw.py (LDR conductance lag, bar coverage of a 5 mm aperture),
with the values on the breadboard: C = 0.47 uF electrolytic, R_ax = 27 kOhm (five links),
R_leak = R_s = 100 kOhm, REST = 0.9 V, LDR spacing 15 mm. Writes chain_results.json and figures.
"""
import json
import numpy as np
from hw import g_of_E, coverage, VCC, VREST

N = 6
SP = 15e-3
X = np.arange(N) * SP
BASE = dict(C=0.47e-6, Rleak=100e3, Rax=27e3, Rs=100e3, R10=10e3, gamma=0.7,
            tau_on=0.020, tau_off=0.030, E_on=200.0, E_off=1.0, w=15e-3, ap=5e-3, ideal=False)


def params(B=1, rng=None, tol=None, **over):
    p = dict(BASE); p.update(over)
    rng = rng or np.random.default_rng(0)
    tol = tol or {}
    def d(v, shape, s, log=False):
        v = np.broadcast_to(np.asarray(v, float), shape).copy()
        if s:
            v *= np.exp(s * rng.standard_normal(shape)) if log else np.clip(1 + s * rng.standard_normal(shape), 0.3, 3)
        return v
    q = dict(p)
    q['C_'] = d(p['C'], (B, N), tol.get('C', 0))
    q['Rleak_'] = d(p['Rleak'], (B, N), tol.get('R', 0))
    q['Rs_'] = d(p['Rs'], (B, N), tol.get('R', 0))
    q['Rax_'] = d(p['Rax'], (B, N - 1), tol.get('R', 0))
    q['R10_'] = d(p['R10'], (B, N), tol.get('LDR', 0), log=True)
    q['gamma_'] = d(p['gamma'], (B, N), tol.get('gamma', 0))
    return q


def light(v, d, t, p):
    """Bar moving along the chain at speed v (m/s); d=+1 soma->tip, -1 tip->soma."""
    ext = X[-1] / 2 + 0.03
    s = (X - X[-1] / 2) * d
    centre = -ext - p['w'] + v * np.maximum(t, 0)
    L = coverage(s[None, :] - centre[:, None], p['w'], p['ap'])
    L[t < 0] = 0
    return L


def simulate(p, L, dt=1e-4):
    B = p['C_'].shape[0]
    E = p['E_off'] + (p['E_on'] - p['E_off']) * L
    V = np.full((B, N), VREST)
    g = g_of_E(np.broadcast_to(E[0], (B, N)), p['R10_'], p['gamma_'])
    Gax = 1.0 / p['Rax_']
    out = np.empty((L.shape[0], B, N))
    for n in range(L.shape[0]):
        gt = g_of_E(E[n][None, :], p['R10_'], p['gamma_'])
        if p['ideal']:
            g = np.broadcast_to(gt, (B, N))
        else:
            tau = np.where(gt > g, p['tau_on'], p['tau_off'])
            g = g + (gt - g) * dt / tau
        I = (VREST - V) / p['Rleak_'] + (VCC - V) / (p['Rs_'] + 1 / g)
        f = (V[:, 1:] - V[:, :-1]) * Gax
        I[:, :-1] += f; I[:, 1:] -= f
        V = V + I / p['C_'] * dt
        out[n] = V
    return out


def sweep(p, v, d, dt=1e-4, lead=0.8, tail=0.5):
    dur = (X[-1] + 0.06 + 2 * p['w']) / v
    t = np.arange(-lead, dur + tail, dt)
    V = simulate(p, light(v, d, t, p), dt)
    base = V[np.searchsorted(t, 0) - 1]
    return t, V, base, (V - base[None]).max(0)


def dsi(a, b):
    return (a - b) / (a + b)


if __name__ == '__main__':
    R = {}
    p = params()
    tau_eff = BASE['C'] * 1 / (1 / BASE['Rleak'] + 1 / (BASE['Rs'] + BASE['R10'] * (BASE['E_off'] / 10) ** -BASE['gamma']))
    R['tau_eff_ms'] = tau_eff * 1e3
    R['lambda_comp'] = float(np.sqrt((1 / BASE['Rax']) / (1 / BASE['Rleak'] + 1 / (BASE['Rs'] + 50.1e3))))
    speeds = [40, 80, 160, 240, 320, 480, 640, 960, 1280, 1920, 2560, 3840, 5120]
    rows = []
    for v in speeds:
        _, _, b, po = sweep(p, v / 1000, +1)
        _, _, _, pn = sweep(p, v / 1000, -1)
        rows.append(dict(v=v, n6_out=po[0, 5] * 1e3, n6_in=pn[0, 5] * 1e3, n1_in=pn[0, 0] * 1e3, n1_out=po[0, 0] * 1e3,
                         dsi6=dsi(po[0, 5], pn[0, 5]), dsi1=dsi(pn[0, 0], po[0, 0])))
    R['baseline_V'] = float(b[0, 0])
    R['speed'] = rows
    best = max(rows, key=lambda r: r['dsi6'])
    R['best'] = best
    print('tau_eff %.1f ms, lambda %.2f comp, baseline %.3f V' % (R['tau_eff_ms'], R['lambda_comp'], R['baseline_V']))
    for r in rows:
        print('%5d mm/s  N6 %.0f/%.0f mV  DSI6 %.3f  DSI1 %.3f' % (r['v'], r['n6_out'], r['n6_in'], r['dsi6'], r['dsi1']))
    # 1 uF comparison and ideal sensors
    for tag, over in (('C1uF', dict(C=1e-6)), ('ideal', dict(ideal=True))):
        q = params(**over); out = []
        for v in speeds:
            a = sweep(q, v / 1000, +1)[3]; c = sweep(q, v / 1000, -1)[3]
            out.append(float(dsi(a[0, 5], c[0, 5])))
        R['dsi6_' + tag] = out
        print(tag, ' '.join('%.3f' % x for x in out))
    # Monte Carlo at best speed: electrolytic C (-20/+50 % ~ 20 % sigma), 5 % resistors, unmatched LDRs
    vb = best['v'] / 1000
    q = params(B=300, rng=np.random.default_rng(7), tol=dict(C=0.2, R=0.05, LDR=0.3, gamma=0.07))
    a = sweep(q, vb, +1)[3]; c = sweep(q, vb, -1)[3]
    m6 = dsi(a[:, 5], c[:, 5]); m1 = dsi(c[:, 0], a[:, 0])
    R['mc'] = dict(n=300, v=best['v'], mean6=float(m6.mean()), p5=float(np.percentile(m6, 5)), p95=float(np.percentile(m6, 95)),
                   frac_pos6=float((m6 > 0).mean()), mean1=float(m1.mean()), frac_pos1=float((m1 > 0).mean()))
    print('MC', R['mc'])
    # ADC: 10-bit, 200 Hz, 1 LSB noise, 10 pairs
    rng = np.random.default_rng(3)
    t, Vo, bo, _ = sweep(p, vb, +1); _, Vn, bn, _ = sweep(p, vb, -1)
    step = int(round(1 / 200 / 1e-4)); lsb = 5.0 / 1023
    est = []
    for k in range(400):
        qo = np.round((Vo[::step, 0, 5] + rng.normal(0, lsb, len(Vo[::step]))) / lsb) * lsb
        qn = np.round((Vn[::step, 0, 5] + rng.normal(0, lsb, len(Vn[::step]))) / lsb) * lsb
        est.append(dsi(qo.max() - bo[0, 5], qn.max() - bn[0, 5]))
    est = np.array(est)
    R['adc'] = dict(single_sd=float(est.std()), mean=float(est.mean()), mean10_sd=float(est.std() / np.sqrt(10)))
    print('ADC', R['adc'])
    # power
    Vb = R['baseline_V']
    i_ldr = 6 * (VCC - Vb) / (100e3 + 50.1e3)
    R['power_mW'] = dict(chain_dark=float(i_ldr * VCC * 1e3), divider=float(VCC ** 2 / 1220 * 1e3))
    np.savez('chain_traces.npz', t=t, Vo=Vo[:, 0, :], Vn=Vn[:, 0, :], bo=bo[0], bn=bn[0], v=vb)
    json.dump(R, open('chain_results.json', 'w'), indent=1, default=float)
    print('power', R['power_mW'])
