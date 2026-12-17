"""Run every simulated experiment for the paper; save results.json and npz traces."""
import json, numpy as np, hw, morph

R = {}
E4, W4, N4, S4 = hw.idx(0, 4), hw.idx(2, 4), hw.idx(1, 4), hw.idx(3, 4)
TIPS = [E4, N4, W4, S4]
speeds = np.array([20, 40, 80, 120, 160, 240, 320, 480, 640, 960, 1280, 2560]) * 1e-3
TAU_HW, RTIP_HW = 0.1, 0.06

def dsi_curve(prm, nodes=(E4,), dirs=(0.0, np.pi), cover=None, P=None):
    out = []
    for v in speeds:
        pp, _, _ = hw.tip_peaks(prm, dirs[0], v, cover=cover, P=P)
        pn, _, _ = hw.tip_peaks(prm, dirs[1], v, cover=cover, P=P)
        out.append((pp, pn))
    return out

# ---- A. nominal DSI vs speed for each tip (pref = outward)
nom = hw.make_params(1)
A = {}
for tip, ang in zip(TIPS, [0, 90, 180, 270]):
    th = np.deg2rad(ang)
    c = dsi_curve(nom, dirs=(th, th + np.pi))
    A[hw.name(tip)] = [float(hw.dsi(pp[0, tip], pn[0, tip])) for pp, pn in c]
    if tip == E4:
        A['E4_pref_mV'] = [float(pp[0, tip] * 1e3) for pp, pn in c]
        A['E4_null_mV'] = [float(pn[0, tip] * 1e3) for pp, pn in c]
R['speeds_mm_s'] = (speeds * 1e3).tolist()
R['A_nominal'] = A
best = int(np.argmax(A['E4'])); vbest = float(speeds[best])
R['v_best_mm_s'] = vbest * 1e3
print('A done; best', vbest, max(A['E4']))

# ---- traces at best speed (for figure)
pp, Vp, tp = hw.tip_peaks(nom, 0.0, vbest)
pn, Vn, tn = hw.tip_peaks(nom, np.pi, vbest)
Vp, Vn = Vp[:, 0, :], Vn[:, 0, :]
np.savez('traces.npz', tp=tp, Vp=Vp, tn=tn, Vn=Vn)

# ---- B. direction tuning at best speed (16 directions)
angs = np.arange(16) * 22.5
tun = []
for a in angs:
    pk, _, _ = hw.tip_peaks(nom, np.deg2rad(a), vbest)
    tun.append(pk[0].tolist())
R['B_tuning'] = dict(angles=angs.tolist(), peaks=tun)
print('B done')

# ---- C. reciprocity: only East arm uncovered
cover = np.ones(hw.N, bool)
for k in range(1, 5):
    cover[hw.idx(0, k)] = False
c = dsi_curve(nom, cover=cover)   # pref = eastward (outward for E arm)
R['C_reciprocity'] = dict(E4_dsi_out=[float(hw.dsi(pp[0, E4], pn[0, E4])) for pp, pn in c],
                          soma_dsi_out=[float(hw.dsi(pp[0, 0], pn[0, 0])) for pp, pn in c])
print('C done')

# ---- D. space-time pre-filters on E and W arms
Cf = np.zeros(hw.N)
for a in (0, 2):
    for k, cv in zip(range(1, 5), [1e-6, 0.47e-6, 0.22e-6, 0.1e-6]):
        Cf[hw.idx(a, k)] = cv
pre = hw.make_params(1, prefilter=True, Cf=Cf)
c = dsi_curve(pre)
Cf_rev = np.zeros(hw.N)
for a in (0, 2):
    for k, cv in zip(range(1, 5), [0.1e-6, 0.22e-6, 0.47e-6, 1e-6]):
        Cf_rev[hw.idx(a, k)] = cv
pre_r = hw.make_params(1, prefilter=True, Cf=Cf_rev)
c2 = dsi_curve(pre_r)
Cf_u = np.where(Cf > 0, 0.47e-6, 0.0)
pre_u = hw.make_params(1, prefilter=True, Cf=Cf_u)
c3 = dsi_curve(pre_u)
R['D_prefilter'] = dict(graded=[float(hw.dsi(a[0][0, E4], a[1][0, E4])) for a in c],
                        reversed=[float(hw.dsi(a[0][0, E4], a[1][0, E4])) for a in c2],
                        uniform=[float(hw.dsi(a[0][0, E4], a[1][0, E4])) for a in c3])
print('D done')

# ---- E. synaptic democracy: graded Rs
Rs_vec = np.full(hw.N, 100e3)
for a in range(4):
    for k, rv in zip(range(1, 5), [100e3, 68e3, 47e3, 33e3]):
        Rs_vec[hw.idx(a, k)] = rv
dem = hw.make_params(1, Rs_vec=Rs_vec)
def spot(prm, node):
    dt = 2.5e-4; t = np.arange(-1.0, 1.0, dt)
    L = np.zeros((len(t), hw.N)); L[(t >= 0) & (t < 0.3), node] = 1
    V = hw.simulate(prm, L, dt=dt)
    base = V[np.searchsorted(t, 0) - 1]
    return float((V[:, 0, 0] - base[0, 0]).max())
R['E_democracy'] = dict(uniform=[spot(nom, hw.idx(0, k)) * 1e3 for k in range(1, 5)],
                        graded=[spot(dem, hw.idx(0, k)) * 1e3 for k in range(1, 5)])
c = dsi_curve(dem)
R['E_democracy']['graded_dsi'] = [float(hw.dsi(a[0][0, E4], a[1][0, E4])) for a in c]
print('E done')

# ---- F. inhibition placement at best speed (static shunts during the pass)
E2 = hw.idx(0, 2)
cond = {'none': (), 'distal shunt (E2 to REST)': ((E2, 10.2e3, hw.VREST),),
        'somatic shunt': ((0, 10.2e3, hw.VREST),),
        'tip shunt (E4 to REST)': ((E4, 10.2e3, hw.VREST),),
        'distal hyperpolarising (E2 to GND)': ((E2, 10.2e3, 0.0),)}
F = {}
for k_, sh in cond.items():
    prm = hw.make_params(1, shunts=sh)
    pp, _, _ = hw.tip_peaks(prm, 0.0, vbest); pn, _, _ = hw.tip_peaks(prm, np.pi, vbest)
    F[k_] = dict(pref_mV=float(pp[0, E4] * 1e3), null_mV=float(pn[0, E4] * 1e3), dsi=float(hw.dsi(pp[0, E4], pn[0, E4])),
                 W4_dsi=float(hw.dsi(pn[0, W4], pp[0, W4])))
R['F_inhibition'] = F
print('F done')

# ---- G. tolerance Monte Carlo
scen = {'film C, matched LDRs': dict(R=0.03, C=0.03, LDR=0.10, gamma=0.03, tau=0.1),
        'ceramic C, unmatched LDRs': dict(R=0.03, C=0.05, LDR=0.30, gamma=0.07, tau=0.2),
        'electrolytic C, unmatched LDRs': dict(R=0.03, C=0.10, LDR=0.30, gamma=0.07, tau=0.2)}
G = {}
rng = np.random.default_rng(42)
for nm, tol in scen.items():
    prm = hw.make_params(200, rng=rng, tol=tol)
    pp, _, _ = hw.tip_peaks(prm, 0.0, vbest); pn, _, _ = hw.tip_peaks(prm, np.pi, vbest)
    d = hw.dsi(pp[:, E4], pn[:, E4])
    G[nm] = dict(mean=float(d.mean()), p05=float(np.percentile(d, 5)), p95=float(np.percentile(d, 95)),
                 frac_pos=float((d > 0).mean()))
    # sign-flip robustness: average over both E and W tips (paired design)
    dW = hw.dsi(pn[:, W4], pp[:, W4])
    G[nm]['EW_mean_p05'] = float(np.percentile((d + dW) / 2, 5))
R['G_tolerance'] = G
# band vs speed for the middle scenario
prm = hw.make_params(100, rng=np.random.default_rng(7), tol=scen['ceramic C, unmatched LDRs'])
c = dsi_curve(prm)
band = [hw.dsi(a[0][:, E4], a[1][:, E4]) for a in c]
R['G_band'] = dict(p05=[float(np.percentile(b, 5)) for b in band], p50=[float(np.median(b)) for b in band],
                   p95=[float(np.percentile(b, 95)) for b in band])
print('G done')

# ---- H. ADC: 10-bit, 100 Hz, 1 LSB noise
dt = 2.5e-4
step = int(0.01 / dt); lsb = 5.0 / 1023
rngq = np.random.default_rng(3)
est = []
for rep in range(200):
    def meas(V, t):
        idx0 = np.searchsorted(t, 0) - 1
        off = rngq.integers(0, step)
        s = V[off::step, E4] + lsb * rngq.standard_normal(len(V[off::step]))
        q = np.round(s / lsb) * lsb
        b = np.round((V[idx0, E4] + lsb * rngq.standard_normal()) / lsb) * lsb
        return q.max() - b
    est.append(hw.dsi(meas(Vp, tp), meas(Vn, tn)))
est = np.array(est)
R['H_adc'] = dict(true=float(hw.dsi(pp[0, E4], pn[0, E4])) if False else float(A['E4'][best]),
                  mean=float(est.mean()), sd=float(est.std()), sd_mean_of_5=float(est.std() / np.sqrt(5)))
print('H done')

# ---- I. power (excluding the REST divider)
def supply(V, prm, light):
    E = prm['E_off'] + (prm['E_on'] - prm['E_off']) * light
    g = hw.g_of_E(E, prm['R10_'][0], prm['gamma_'][0])
    I = (hw.VCC - V) / (prm['Rs_'][0] + 1 / g)
    return 5.0 * I.sum(1)
Lp = hw.bar_light(hw.positions(), 0.0, vbest, np.maximum(tp, 0)); Lp[tp < 0] = 0
Pw = supply(Vp, nom, Lp)
R['I_power'] = dict(dark_mW=float(Pw[np.searchsorted(tp, 0) - 1] * 1e3), peak_mW=float(Pw.max() * 1e3),
                    mean_during_pass_mW=float(Pw[tp >= 0].mean() * 1e3), divider_mW=float(25 / 1220 * 1e3))
print('I done')

# ---- J. spiral morphology and rotation
omegas_v = np.array([40, 80, 160, 320, 640, 1280]) * 1e-3   # tangential speed at r = 37.5 mm
rmid = 0.0375
J = {}
for tw in (0.0, 20.0):
    P = hw.positions(twist_deg=tw)
    res = []
    for vt in omegas_v:
        om = vt / rmid
        half = np.pi / om                      # the line through the centre repeats every half turn
        nh = max(3, int(np.ceil(1.0 / half)) + 2)
        t = np.arange(-1.0, nh * half, 2.5e-4)
        out = {}
        for sgn in (+1, -1):
            L = hw.rot_light(P, sgn * om, np.maximum(t, 0), phi0=np.deg2rad(95.0))
            L[t < 0] = 0
            V = hw.simulate(nom, L)[:, 0, :]
            seg = V[t >= (nh - 1) * half]      # last half-turn: periodic steady state
            out[sgn] = seg.max(0) - seg.min(0)  # peak-to-trough modulation at each node
        d = [hw.dsi(out[1][tp_], out[-1][tp_]) for tp_ in TIPS]
        res.append([float(x) for x in d])
    J[f'twist_{int(tw)}'] = res
R['J_rotation'] = dict(v_tangential_mm_s=(omegas_v * 1e3).tolist(), **J)
print('J done', J)

# ---- K. real morphologies vs hardware, dimensionless speed v* = v tau / R
vstar = np.array([0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0, 5.0, 10.0])
K = {}
for nm, f in (('rabbit SAC', '../data/morph_sbac3c'), ('mouse SAC', '../data/morph_sbac_168')):
    m = morph.load(f); c = morph.build(m)
    r = np.linalg.norm(c['xyz'][c['tips'], :2], axis=1); Rm = r.max()
    med, q25, q75 = [], [], []
    for vs in vstar:
        d, _ = morph.tip_dsi(c, vs * Rm / c['tau'], 0.25 * Rm, Rm, 1e-6)
        med.append(float(np.median(d))); q25.append(float(np.percentile(d, 25))); q75.append(float(np.percentile(d, 75)))
    K[nm] = dict(median=med, q25=q25, q75=q75, R_um=float(Rm * 1e6), n_nodes=int(c['n']),
                 n_tips_used=int((r > 0.6 * Rm).sum()), n_tips=int(len(r)))
    np.save(f"xy_{nm.split()[0]}.npy", np.c_[c['xyz'][:, :2], m['par']])
    print('K', nm, med)
hwv = []
for vs in vstar:
    v = vs * RTIP_HW / TAU_HW
    pp, _, _ = hw.tip_peaks(nom, 0.0, v); pn, _, _ = hw.tip_peaks(nom, np.pi, v)
    hwv.append(float(hw.dsi(pp[0, E4], pn[0, E4])))
K['hardware'] = dict(median=hwv)
# hardware with ideal (instant) LDRs to separate the LDR-kinetics effect
fast = hw.make_params(1, tau_on=2.5e-4, tau_off=2.5e-4)
hwf = []
for vs in vstar:
    v = vs * RTIP_HW / TAU_HW
    pp, _, _ = hw.tip_peaks(fast, 0.0, v); pn, _, _ = hw.tip_peaks(fast, np.pi, v)
    hwf.append(float(hw.dsi(pp[0, E4], pn[0, E4])))
K['hardware_ideal_LDR'] = dict(median=hwf)
R['K_morphology'] = dict(vstar=vstar.tolist(), **K)
print('K done')

json.dump(R, open('results.json', 'w'), indent=1)
print('saved')
