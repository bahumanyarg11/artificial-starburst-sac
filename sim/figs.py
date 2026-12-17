import json, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import hw

plt.rcParams.update({'font.family': 'serif', 'font.size': 7.5, 'axes.labelsize': 7.5, 'legend.fontsize': 6.5,
                     'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'axes.linewidth': 0.6, 'lines.linewidth': 1.1,
                     'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42})
R = json.load(open('results.json'))
W1 = 3.45
sp = np.array(R['speeds_mm_s'])
C = dict(nom='#1f3b57', band='#9fb8d0', pre='#2e7d32', rev='#c62828', dem='#e08a00', soma='#8e24aa')

# ---- Fig traces
d = np.load('traces.npz')
E4, W4 = hw.idx(0, 4), hw.idx(2, 4)
fig, ax = plt.subplots(1, 2, figsize=(W1, 1.55), sharey=True)
for a, (nd, lab) in zip(ax, ((E4, 'East tip (E4)'), (W4, 'West tip (W4)'))):
    a.plot(d['tp'], d['Vp'][:, nd], color=C['nom'], label='eastward bar')
    a.plot(d['tn'], d['Vn'][:, nd], color=C['rev'], ls='--', label='westward bar')
    a.set_title(lab, fontsize=7.5, pad=2); a.set_xlim(-0.05, 0.85); a.set_xlabel('time (s)')
ax[0].set_ylabel('node voltage (V)'); ax[0].set_ylim(2.5, 2.95)
fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, loc='upper center', ncol=2, bbox_to_anchor=(0.55, 1.02))
fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.9)); fig.savefig('../fig_traces.pdf')

# ---- Fig DSI vs speed
fig, ax = plt.subplots(1, 2, figsize=(W1, 1.6))
a = ax[0]
b = R['G_band']
a.fill_between(sp, b['p05'], b['p95'], color=C['band'], lw=0, label='5–95% tolerance')
a.plot(sp, R['A_nominal']['E4'], color=C['nom'], marker='o', ms=2.2, label='E4 tip, nominal')
a.plot(sp, R['C_reciprocity']['soma_dsi_out'], color=C['soma'], ls='-.', label='soma (E arm only)')
a.axhline(0, color='k', lw=0.4); a.set_xscale('log'); a.set_xlabel('bar speed (mm/s)'); a.set_ylabel('DSI')
a.legend(frameon=False, loc='upper left', handlelength=1.4, fontsize=5.6); a.set_ylim(-0.13, 0.24); a.set_title('(a)', fontsize=7.5, pad=2)
a = ax[1]
a.plot(sp, R['A_nominal']['E4'], color=C['nom'], label='uniform inputs')
a.plot(sp, R['D_prefilter']['graded'], color=C['pre'], marker='s', ms=2, label='slow proximal filters')
a.plot(sp, R['D_prefilter']['reversed'], color=C['rev'], ls='--', label='slow distal filters')
a.plot(sp, R['E_democracy']['graded_dsi'], color=C['dem'], ls=':', label='graded $R_s$ (democracy)')
a.set_xscale('log'); a.set_xlabel('bar speed (mm/s)'); a.legend(frameon=False, loc='upper left', handlelength=1.4, fontsize=5.6)
a.set_title('(b)', fontsize=7.5, pad=2); a.set_ylim(-0.01, 0.215)
fig.tight_layout(pad=0.3); fig.savefig('../fig_dsi.pdf')

# ---- Fig morphology
K = R['K_morphology']; vs = np.array(K['vstar'])
fig = plt.figure(figsize=(W1, 2.55))
gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.05], hspace=0.45, wspace=0.25)
for j, nm in enumerate(('rabbit', 'mouse')):
    a = fig.add_subplot(gs[0, j]); xy = np.load(f'xy_{nm}.npy')
    for i in range(len(xy)):
        p = int(xy[i, 2])
        if p >= 0:
            a.plot([xy[i, 0] * 1e6, xy[p, 0] * 1e6], [xy[i, 1] * 1e6, xy[p, 1] * 1e6], color='k', lw=0.35)
    a.set_aspect('equal'); a.axis('off'); a.set_title(f'({"ab"[j]}) {nm} SAC', fontsize=7.5, pad=1)
    a.plot([-100, -50], [-135, -135], color='k', lw=1.2); a.text(-75, -128, '50 µm', ha='center', fontsize=5.5)
a = fig.add_subplot(gs[1, :])
for nm, col, ls in (('rabbit SAC', '#6d4c41', '-'), ('mouse SAC', '#546e7a', '-')):
    a.plot(vs, K[nm]['median'], color=col, ls=ls, marker='o', ms=2, label=f'{nm} (median of tips)')
    a.fill_between(vs, K[nm]['q25'], K[nm]['q75'], color=col, alpha=0.15, lw=0)
a.plot(vs, K['hardware_ideal_LDR']['median'], color=C['nom'], ls='--', label='17-node circuit, ideal photocells')
a.plot(vs, K['hardware']['median'], color=C['nom'], marker='s', ms=2, label='17-node circuit, CdS photocells')
a.set_xscale('log'); a.set_xlabel(r'dimensionless speed $v^\ast = v\,\tau/R$'); a.set_ylabel('DSI')
a.legend(frameon=False, fontsize=5.8, loc='upper center', bbox_to_anchor=(0.5, -0.45), ncol=2); a.set_title('(c)', fontsize=7.5, pad=2)
fig.savefig('../fig_morph.pdf', bbox_inches='tight', pad_inches=0.02)

# ---- Fig inhibition
F = R['F_inhibition']; keys = list(F.keys())
labs = ['none', 'distal shunt', 'soma shunt', 'tip shunt', 'distal hyperpol.']
fig, ax = plt.subplots(1, 2, figsize=(W1, 1.75), gridspec_kw=dict(width_ratios=[1.35, 1]))
x = np.arange(len(keys))
ax[0].bar(x - 0.18, [F[k]['pref_mV'] for k in keys], 0.36, color=C['nom'], label='preferred')
ax[0].bar(x + 0.18, [F[k]['null_mV'] for k in keys], 0.36, color=C['band'], label='null')
ax[0].set_xticks(x); ax[0].set_xticklabels(labs, fontsize=5.6, rotation=35, ha='right'); ax[0].set_ylabel('E4 peak (mV)')
ax[0].legend(frameon=False, loc='upper left', ncol=2); ax[0].set_title('(a)', fontsize=7.5, pad=2); ax[0].set_ylim(0, 420)
ax[1].bar(x, [F[k]['dsi'] for k in keys], 0.6, color=C['pre'])
ax[1].set_xticks(x); ax[1].set_xticklabels(labs, fontsize=5.6, rotation=35, ha='right'); ax[1].set_ylabel('E4 DSI'); ax[1].set_title('(b)', fontsize=7.5, pad=2)
fig.tight_layout(pad=0.3); fig.savefig('../fig_inhib.pdf')

# ---- Fig rotation
J = R['J_rotation']; vt = np.array(J['v_tangential_mm_s'])
fig, ax = plt.subplots(1, 2, figsize=(W1, 1.55), gridspec_kw=dict(width_ratios=[1, 1.4]))
for tw, col, mk in ((0, '#9e9e9e', 'o'), (20, C['pre'], 's')):
    P = hw.positions(twist_deg=tw) * 1e3
    for aa in range(4):
        pts = np.vstack([[0, 0]] + [P[hw.idx(aa, k)] for k in range(1, 5)])
        ax[0].plot(pts[:, 0], pts[:, 1], color=col, marker=mk, ms=2.2, lw=0.8)
ax[0].set_aspect('equal'); ax[0].axis('off'); ax[0].set_title('(a) straight vs spiral', fontsize=7.5, pad=1)
ax[1].plot(vt, np.mean(J['twist_0'], 1), color='#9e9e9e', marker='o', ms=2, label='straight arms')
ax[1].plot(vt, np.mean(J['twist_20'], 1), color=C['pre'], marker='s', ms=2, label=r'spiral, 20$^\circ$/compartment')
ax[1].axhline(0, color='k', lw=0.4); ax[1].set_xscale('log'); ax[1].set_xlabel('rim speed at r = 37.5 mm (mm/s)')
ax[1].set_ylabel('rotation DSI'); ax[1].legend(frameon=False, loc='upper left'); ax[1].set_title('(b)', fontsize=7.5, pad=2)
fig.tight_layout(pad=0.3); fig.savefig('../fig_rot.pdf')
print('figs ok')
