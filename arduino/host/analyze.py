#!/usr/bin/env python3
"""Find each light sweep in a logged run and compute direction selectivity.

    pip install numpy matplotlib
    python analyze.py run_20261217_120000.csv
    python analyze.py run.csv --spacing 15 --bins 120,240,480,960

How it works
  * Each sweep is found as a burst where any node rises above its dark level.
  * Direction comes from the order the nodes start rising: node 1 before node 6 means the bar moved
    soma -> tip ("outward", the preferred direction for node 6); node 6 first means tip -> soma ("inward").
  * Speed is estimated from the onset delay between node 1 and node 6 over the 5 gaps between them.
    The RC delay of the chain adds a little to this delay, so the estimate is slightly low at high speed;
    give --speed if you swept at a known speed (for example with stimulus/sweep.html).
  * Response = peak minus the dark level just before the sweep.
  * DSI(node 6) = (P_out - P_in) / (P_out + P_in);  DSI(node 1) = (P_in - P_out) / (P_in + P_out).
    Both are positive when the chain behaves like a starburst dendrite.

Writes <run>_sweeps.csv, <run>_summary.csv and <run>_report.png next to the input file.
"""
import argparse, csv, os, sys
import numpy as np


def load(path):
    rows = []
    for line in open(path):
        line = line.strip()
        if not line or line.startswith('#') or not line[0].isdigit():
            continue
        p = line.split(',')
        if len(p) != 7:
            continue
        try:
            rows.append([float(x) for x in p])
        except ValueError:
            pass
    if not rows:
        sys.exit('No data rows found.')
    a = np.array(rows)
    t = a[:, 0] / 1000.0
    keep = np.concatenate([[True], np.diff(t) > 0])  # drop resets/duplicates
    return t[keep], a[keep, 1:]


def rolling_floor(x, n):
    """Low percentile in a sliding window: the dark level between sweeps."""
    pad = n // 2
    xp = np.pad(x, (pad, pad), mode='edge')
    out = np.empty_like(x)
    step = max(1, n // 20)
    idx = np.arange(0, len(x), step)
    vals = np.array([np.percentile(xp[i:i + n], 20) for i in idx])
    out[:] = np.interp(np.arange(len(x)), idx, vals)
    return out


def find_sweeps(t, V, thr_mv, gap_s, fs):
    base = np.column_stack([rolling_floor(V[:, c], int(4 * fs)) for c in range(6)])
    act = (V - base).max(axis=1) > thr_mv
    ev, i, n = [], 0, len(t)
    while i < n:
        if act[i]:
            j = i
            last = i
            while j < n and (act[j] or t[j] - t[last] < gap_s):
                if act[j]:
                    last = j
                j += 1
            ev.append((i, last))
            i = j
        else:
            i += 1
    return ev, base


def analyse_event(t, V, i0, i1, fs, spacing_mm):
    pre = slice(max(0, i0 - int(0.25 * fs)), max(1, i0 - int(0.02 * fs)))
    post_end = min(len(t), i1 + int(0.5 * fs))
    b = np.median(V[pre], axis=0)
    seg = V[i0:post_end] - b
    pk = seg.max(axis=0)
    on = []
    for c in range(6):
        k = np.argmax(seg[:, c] >= 0.3 * max(pk[c], 1e-9))
        # sub-sample interpolation of the crossing
        if k > 0:
            y0, y1 = seg[k - 1, c], seg[k, c]
            fr = (0.3 * pk[c] - y0) / (y1 - y0) if y1 != y0 else 0
            on.append(t[i0 + k - 1] + fr * (t[i0 + k] - t[i0 + k - 1]))
        else:
            on.append(t[i0])
    on = np.array(on)
    dt = on[5] - on[0]
    direction = 'out' if dt > 0 else 'in'
    # robust speed: slope of onset time vs position over all six nodes
    x = np.arange(6) * spacing_mm
    slope = np.polyfit(x, on, 1)[0]
    speed = abs(1.0 / slope) if slope != 0 else np.inf
    mono = np.all(np.diff(on) > 0) or np.all(np.diff(on) < 0)
    return dict(t_start=t[i0], direction=direction, speed_mm_s=speed, monotonic=bool(mono),
                base_mV=b, peak_mV=pk, onset_s=on)


def boot_dsi(a, b, n=2000, rng=np.random.default_rng(0)):
    if len(a) == 0 or len(b) == 0:
        return np.nan, np.nan, np.nan
    d = lambda x, y: (x.mean() - y.mean()) / (x.mean() + y.mean())
    s = [d(rng.choice(a, len(a)), rng.choice(b, len(b))) for _ in range(n)]
    return d(a, b), np.percentile(s, 2.5), np.percentile(s, 97.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv')
    ap.add_argument('--spacing', type=float, default=15.0, help='LDR spacing in mm')
    ap.add_argument('--thr', type=float, default=25.0, help='sweep detection threshold, mV')
    ap.add_argument('--gap', type=float, default=0.25, help='quiet time that ends a sweep, s')
    ap.add_argument('--speed', type=float, help='known sweep speed in mm/s (puts all sweeps in one group)')
    ap.add_argument('--bins', default='60,120,240,480,960,1920', help='speed group centres, mm/s')
    a = ap.parse_args()

    t, V = load(a.csv)
    fs = 1.0 / np.median(np.diff(t))
    ev, base = find_sweeps(t, V, a.thr, a.gap, fs)
    res = [analyse_event(t, V, i0, i1, fs, a.spacing) for i0, i1 in ev]
    res = [r for r in res if r['monotonic'] and np.isfinite(r['speed_mm_s'])]
    print(f'{len(t)} samples at {fs:.0f} Hz, {len(ev)} bursts, {len(res)} clean sweeps '
          f'(all six nodes lit in order).')
    print('Dark level per node (mV): ' + ' '.join(f'{m:.0f}' for m in np.median(base, axis=0)))
    if not res:
        sys.exit('No clean sweeps. Check that the bar crosses all six LDRs in order.')

    stem = os.path.splitext(a.csv)[0]
    with open(stem + '_sweeps.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['t_start_s', 'direction', 'speed_mm_s'] + [f'n{c+1}_peak_mV' for c in range(6)] +
                   [f'n{c+1}_base_mV' for c in range(6)])
        for r in res:
            w.writerow([f"{r['t_start']:.3f}", r['direction'], f"{r['speed_mm_s']:.0f}"] +
                       [f'{x:.1f}' for x in r['peak_mV']] + [f'{x:.0f}' for x in r['base_mV']])

    centres = [a.speed] if a.speed else [float(x) for x in a.bins.split(',')]
    def group(s):
        if a.speed:
            return a.speed
        return min(centres, key=lambda c: abs(np.log(s / c)))
    groups = {}
    for r in res:
        groups.setdefault(group(r['speed_mm_s']), []).append(r)

    summary = []
    print(f"\n{'speed':>7} {'n_out':>5} {'n_in':>5} {'N6 out':>7} {'N6 in':>6} {'DSI N6 [95% CI]':>24} {'DSI N1 [95% CI]':>24}")
    for c in sorted(groups):
        g = groups[c]
        po = np.array([r['peak_mV'] for r in g if r['direction'] == 'out'])
        pi = np.array([r['peak_mV'] for r in g if r['direction'] == 'in'])
        if len(po) == 0 or len(pi) == 0:
            print(f'{c:7.0f} {len(po):5d} {len(pi):5d}   need sweeps in both directions')
            continue
        d6 = boot_dsi(po[:, 5], pi[:, 5])
        d1 = boot_dsi(pi[:, 0], po[:, 0])
        sp = np.median([r['speed_mm_s'] for r in g])
        summary.append([c, sp, len(po), len(pi), po[:, 5].mean(), pi[:, 5].mean(), *d6, pi[:, 0].mean(), po[:, 0].mean(), *d1])
        print(f'{c:7.0f} {len(po):5d} {len(pi):5d} {po[:,5].mean():7.0f} {pi[:,5].mean():6.0f} '
              f'{d6[0]:8.3f} [{d6[1]:.3f}, {d6[2]:.3f}] {d1[0]:8.3f} [{d1[1]:.3f}, {d1[2]:.3f}]')

    with open(stem + '_summary.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['speed_group_mm_s', 'median_est_speed_mm_s', 'n_out', 'n_in', 'N6_out_mV', 'N6_in_mV',
                    'DSI_N6', 'DSI_N6_lo', 'DSI_N6_hi', 'N1_in_mV', 'N1_out_mV', 'DSI_N1', 'DSI_N1_lo', 'DSI_N1_hi'])
        for row in summary:
            w.writerow([f'{x:.4g}' if isinstance(x, float) else x for x in row])

    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
        cols = plt.cm.viridis(np.linspace(0, 0.9, 6))
        for k, d in enumerate(['out', 'in']):
            r = next((r for r in res if r['direction'] == d), None)
            if r is None:
                continue
            i0 = np.searchsorted(t, r['t_start'] - 0.2)
            i1 = np.searchsorted(t, r['t_start'] + 1.0)
            for c in range(6):
                ax[0].plot(t[i0:i1] - r['t_start'] + 1.3 * k, V[i0:i1, c] - r['base_mV'][c], color=cols[c],
                           label=f'N{c+1}' if k == 0 else None)
        ax[0].set_title('Example sweeps: soma→tip (left), tip→soma (right)')
        ax[0].set_xlabel('time (s)'); ax[0].set_ylabel('mV above dark level'); ax[0].legend(ncol=3, fontsize=8)
        for d, m in (('out', 'o'), ('in', 's')):
            rr = [r for r in res if r['direction'] == d]
            ax[1].scatter([r['speed_mm_s'] for r in rr], [r['peak_mV'][5] for r in rr], marker=m,
                          label=f'node 6, {"soma→tip" if d == "out" else "tip→soma"}', alpha=0.7)
        ax[1].set_xscale('log'); ax[1].set_xlabel('estimated speed (mm/s)'); ax[1].set_ylabel('peak (mV)')
        ax[1].legend(fontsize=8); ax[1].set_title('Tip peaks per sweep')
        if summary:
            S = np.array(summary, dtype=float)
            ax[2].errorbar(S[:, 1], S[:, 6], yerr=[S[:, 6] - S[:, 7], S[:, 8] - S[:, 6]], marker='o', capsize=3, label='node 6 (tip)')
            ax[2].errorbar(S[:, 1], S[:, 11], yerr=[S[:, 11] - S[:, 12], S[:, 13] - S[:, 11]], marker='s', capsize=3, label='node 1 (soma end)')
            ax[2].axhline(0, color='k', lw=0.6)
            ax[2].set_xscale('log'); ax[2].legend(fontsize=8)
        ax[2].set_xlabel('speed (mm/s)'); ax[2].set_ylabel('DSI'); ax[2].set_title('Direction selectivity, 95% CI')
        fig.tight_layout(); fig.savefig(stem + '_report.png', dpi=130)
        print(f'\nSaved {stem}_report.png, {stem}_sweeps.csv, {stem}_summary.csv')
    except ImportError:
        print('\n(matplotlib not installed: skipped the plot)')


if __name__ == '__main__':
    main()
