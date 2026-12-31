"""Extended SEA-RAFT-S study:
1) 0..12 iterative updates across all 50 GrabCut +24 px paired-crop images + latency at iters 2/4/8/12.
2) Image-level diagnostics on 50 images and gradient comparisons for distinct thresholds.
Saves into supplement/data/extended/ without overwriting the original 0–4 predictions.
"""
import sys, csv, json, hashlib, random, time, zipfile
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
os_dir = ROOT.parent
import os
os.chdir(os_dir)

for line in (os_dir / 'manifest.txt').read_text().splitlines():
    checksum, path = line.split('  ')
    if path in ('inputs/GrabCut.zip', 'weights/spring-S.safetensors'):
        assert hashlib.sha256((os_dir / path).read_bytes()).hexdigest() == checksum

from sea_test import net, torch, image_tensor, crop, names, cv
from texture import gradients, thresholds

OUT = ROOT / 'data' / 'extended'
OUT.mkdir(parents=True, exist_ok=True)
RAW = ROOT / 'data' / 'raw'

cases = sorted(
    Path(f).stem
    for f in zipfile.ZipFile('inputs/GrabCut.zip').namelist()
    if '/data_GT/' in f and not f.endswith('/')
)
assert len(cases) == 50 and set(names) <= set(cases)
extra44 = [c for c in cases if c not in names]
MAX_ITERS = 12


def pair(n):
    src = crop(n, (536, 320))
    return src[:, 24:], src[:, :512]


@torch.inference_mode()
def run_iters(a, b, iters=MAX_ITERS):
    x, y = image_tensor(a), image_tensor(b)
    net.args.iters = 4
    p = net(x, y, iters=iters, test_mode=True)
    f = np.stack([v[0].permute(1, 2, 0).cpu().numpy() for v in p['flow']])
    info = torch.cat(p['info'])
    u = (
        info[:, :2].softmax(dim=1)
        * torch.stack([info[:, 2].clamp(0, 10), info[:, 3].clamp(0, 0)], 1)
    ).sum(1).cpu().numpy()
    assert f.shape == (iters + 1, 320, 512, 2) and np.isfinite(f).all() and np.isfinite(u).all()
    return f, u


@torch.inference_mode()
def benchmark_extended():
    pairs = {n: tuple(map(image_tensor, pair(n))) for n in names}
    settings = [2, 4, 8, 12]
    net.args.iters = 4
    for n in names:
        for k in settings:
            net(*pairs[n], iters=k, test_mode=True)
    torch.cuda.synchronize()
    rng = random.Random(20261226)
    rows = []
    for rep in range(5):
        order = names.copy()
        rng.shuffle(order)
        for n in order:
            x, y = pairs[n]
            seq = settings.copy()
            rng.shuffle(seq)
            for k in seq:
                torch.cuda.synchronize()
                t0 = time.perf_counter_ns()
                yhat = net(x, y, iters=k, test_mode=True)
                torch.cuda.synchronize()
                ms = (time.perf_counter_ns() - t0) / 1e6
                del yhat
                rows.append(dict(repeat=rep + 1, name=n, iters=k, ms=ms))
    summary = []
    for k in settings:
        vals = np.array([r['ms'] for r in rows if r['iters'] == k])
        summary.append(dict(
            iters=k,
            p25=float(np.percentile(vals, 25)),
            median=float(np.median(vals)),
            p75=float(np.percentile(vals, 75)),
            p90=float(np.percentile(vals, 90)),
            max=float(vals.max()),
        ))
    return rows, summary


def main():
    print('1) Benchmarking latency for iters 2, 4, 8, 12 on original 6 images...')
    timing_rows, timing_summary = benchmark_extended()
    for row in timing_summary:
        print(f"   iters={row['iters']:2d}: median={row['median']:.2f} ms (P25={row['p25']:.2f}, P75={row['p75']:.2f}, P90={row['p90']:.2f})")

    print('2) Running iters=12 and texture/drift diagnostics on all 50 images...')
    per_image_ext = []
    diag_rows = []
    anchors = {}
    anchor_coords = {
        'book_center': ('book', 240, 160),
        'book_corner': ('book', 40, 40),
        'scissors_rivet': ('scissors', 240, 132),
        'fullmoon_bg': ('fullmoon', 120, 160),
        'fullmoon_edge': ('fullmoon', 240, 160),
    }

    gt = np.float32([24.0, 0.0])
    for idx, n in enumerate(cases):
        a, b = pair(n)
        f, u = run_iters(a, b, MAX_ITERS)

        # Verify steps 0..4 match saved raw/*.npz exactly
        saved = np.load(RAW / f'{n}.npz')
        max_f_diff = float(np.abs(f[:5] - saved['flow']).max())
        max_u_diff = float(np.abs(u[:5] - saved['uncertainty']).max())
        assert max_f_diff < 1e-4 and max_u_diff < 1e-4, (n, max_f_diff, max_u_diff)

        fv = f[:, :, :488, :]   # [13, 320, 488, 2]
        uv = u[:, :, :488]      # [13, 320, 488]
        err = np.linalg.norm(fv - gt, axis=-1)  # [13, 320, 488]
        err_in = err[:, 32:-32, 32:-32]

        epe_full = err.mean(axis=(1, 2)).tolist()
        epe_inner = err_in.mean(axis=(1, 2)).tolist()
        over1 = (err > 1.0).mean(axis=(1, 2)) * 100.0
        u_mean = uv.mean(axis=(1, 2)).tolist()
        rhos = []
        for t in range(MAX_ITERS + 1):
            r = spearmanr(uv[t].ravel(), err[t].ravel()).statistic
            rhos.append(0.0 if np.isnan(r) else float(r))

        per_image_ext.append(dict(
            name=n,
            group='pilot6' if n in names else 'extra44',
            epe=epe_full,
            epe_inner=epe_inner,
            over1=over1.tolist(),
            u_mean=u_mean,
            rho=rhos,
        ))

        for key, (scene, px, py) in anchor_coords.items():
            if scene == n:
                anchors[key] = [
                    dict(
                        step=t,
                        u=float(f[t, py, px, 0]),
                        v=float(f[t, py, px, 1]),
                        epe=float(np.hypot(f[t, py, px, 0] - 24.0, f[t, py, px, 1])),
                        U=float(u[t, py, px]),
                    )
                    for t in range(MAX_ITERS + 1)
                ]

        # Texture & drift diagnostics on Frame A valid region
        gx, gy, gmag = gradients(a[:, :488, :])
        flat_pct = float((gmag < 5.0).mean() * 100.0)
        same_rgb_pct = float(np.all(a[:, :488] == b[:, :488], axis=-1).mean() * 100.0)
        threshold_info, low_mask, high_mask = thresholds(gmag)

        du2 = fv[2, ..., 0] - 24.0
        dv2 = fv[2, ..., 1]
        du4 = fv[4, ..., 0] - 24.0
        dv4 = fv[4, ..., 1]
        du12 = fv[12, ..., 0] - 24.0
        dv12 = fv[12, ..., 1]

        drift_u_24 = fv[4, ..., 0] - fv[2, ..., 0]
        drift_v_24 = fv[4, ..., 1] - fv[2, ..., 1]
        drift_mag_24 = np.hypot(drift_u_24, drift_v_24)

        # Alignment of 2->4 drift with local iso-intensity (tangent = perpendicular to gradient)
        # |cos(theta_tangent)| = |(-gy * du + gx * dv) / (gmag * drift_mag)|
        valid_align = (gmag > 5.0) & (drift_mag_24 > 0.05)
        if valid_align.sum() >= 100:
            cos_tan = np.abs(
                (-gy[valid_align] * drift_u_24[valid_align] + gx[valid_align] * drift_v_24[valid_align])
                / (gmag[valid_align] * drift_mag_24[valid_align])
            )
            mean_cos_tan = float(cos_tan.mean())
            align_share_gt45 = float((cos_tan > np.cos(np.deg2rad(45))).mean() * 100.0)
        else:
            mean_cos_tan = None
            align_share_gt45 = None

        # High-error region (EPE4 >= 0.5 px) tangent alignment
        hi_err = valid_align & (err[4] >= 0.5)
        if hi_err.sum() >= 100:
            cos_tan_hi = np.abs(
                (-gy[hi_err] * drift_u_24[hi_err] + gx[hi_err] * drift_v_24[hi_err])
                / (gmag[hi_err] * drift_mag_24[hi_err])
            )
            hi_err_cos_tan = float(cos_tan_hi.mean())
            hi_err_align_pct = float((cos_tan_hi > np.cos(np.deg2rad(45))).mean() * 100.0)
            hi_err_px = int(hi_err.sum())
        else:
            hi_err_cos_tan = None
            hi_err_align_pct = None
            hi_err_px = int(hi_err.sum())

        # Horizontal autocorrelation at +24 px shift in valid frame A
        gray_a = cv.cvtColor(a, cv.COLOR_RGB2GRAY).astype(np.float32)
        g0 = gray_a[:, :488] - gray_a[:, :488].mean()
        g24 = gray_a[:, 24:] - gray_a[:, 24:].mean()
        denom = float(np.sqrt((g0 ** 2).sum() * (g24 ** 2).sum()))
        autocorr24 = float((g0 * g24).sum() / denom) if denom > 1e-6 else 0.0

        diag_rows.append(dict(
            name=n,
            group='pilot6' if n in names else 'extra44',
            flat_pct=flat_pct,
            same_rgb_pct=same_rgb_pct,
            mean_grad=float(gmag.mean()),
            autocorr24=autocorr24,
            epe2=epe_full[2],
            epe4=epe_full[4],
            epe12=epe_full[12],
            delta24=epe_full[4] - epe_full[2],
            delta2_12=epe_full[12] - epe_full[2],
            delta4_12=epe_full[12] - epe_full[4],
            **threshold_info,
            **{f'{label}_tex_epe{step}': float(err[step][mask].mean()) if mask is not None else None
               for label, mask in [('low', low_mask), ('high', high_mask)] for step in (2, 4, 12)},
            mean_du2=float(du2.mean()),
            mean_dv2=float(dv2.mean()),
            mean_du4=float(du4.mean()),
            mean_dv4=float(dv4.mean()),
            mean_du12=float(du12.mean()),
            mean_dv12=float(dv12.mean()),
            abs_u4_share=float(np.abs(du4).mean() / (np.abs(du4).mean() + np.abs(dv4).mean() + 1e-9) * 100.0),
            drift_u_24=float(drift_u_24.mean()),
            drift_v_24=float(drift_v_24.mean()),
            drift_mag_24=float(drift_mag_24.mean()),
            mean_cos_tan=mean_cos_tan,
            align_share_gt45=align_share_gt45,
            hi_err_cos_tan=hi_err_cos_tan,
            hi_err_align_pct=hi_err_align_pct,
            hi_err_px=hi_err_px,
        ))
        if (idx + 1) % 10 == 0:
            print(f'   Processed {idx + 1}/50 images...')

    # Aggregate summaries by group
    def agg(sub):
        epes = np.array([r['epe'] for r in sub])
        epes_in = np.array([r['epe_inner'] for r in sub])
        rhos = np.array([r['rho'] for r in sub])
        d24 = epes[:, 4] - epes[:, 2]
        d28 = epes[:, 8] - epes[:, 2]
        d212 = epes[:, 12] - epes[:, 2]
        d412 = epes[:, 12] - epes[:, 4]
        return dict(
            count=len(sub),
            epe_mean=epes.mean(0).tolist(),
            epe_median=np.median(epes, 0).tolist(),
            epe_inner_mean=epes_in.mean(0).tolist(),
            rho_mean=rhos.mean(0).tolist(),
            rho_pos=(rhos > 0).sum(0).tolist(),
            improved_2_to_4=int((d24 < 0).sum()),
            worsened_2_to_4=int((d24 > 0).sum()),
            improved_2_to_8=int((d28 < 0).sum()),
            worsened_2_to_8=int((d28 > 0).sum()),
            improved_2_to_12=int((d212 < 0).sum()),
            worsened_2_to_12=int((d212 > 0).sum()),
            improved_4_to_12=int((d412 < 0).sum()),
            worsened_4_to_12=int((d412 > 0).sum()),
            best_step_counts=[int((np.argmin(epes, axis=1) == t).sum()) for t in range(MAX_ITERS + 1)],
        )

    groups = {
        'all50': agg(per_image_ext),
        'all49_no_moon': agg([r for r in per_image_ext if r['name'] != 'fullmoon']),
        'pilot6': agg([r for r in per_image_ext if r['group'] == 'pilot6']),
        'extra44': agg([r for r in per_image_ext if r['group'] == 'extra44']),
        'extra43_no_moon': agg([r for r in per_image_ext if r['group'] == 'extra44' and r['name'] != 'fullmoon']),
    }

    # Image-level correlations across 50 images (and 49 excl. moon)
    def diag_summary(sub):
        result = dict(
            count=len(sub),
            spearman_flat_vs_epe4=float(spearmanr([r['flat_pct'] for r in sub], [r['epe4'] for r in sub]).statistic),
            spearman_flat_vs_delta24=float(spearmanr([r['flat_pct'] for r in sub], [r['delta24'] for r in sub]).statistic),
            spearman_autocorr24_vs_delta24=float(spearmanr([r['autocorr24'] for r in sub], [r['delta24'] for r in sub]).statistic),
        )
        if any(r['low_tex_epe4'] is None for r in sub):
            return result
        low2 = np.mean([r['low_tex_epe2'] for r in sub])
        low4 = np.mean([r['low_tex_epe4'] for r in sub])
        low12 = np.mean([r['low_tex_epe12'] for r in sub])
        hi2 = np.mean([r['high_tex_epe2'] for r in sub])
        hi4 = np.mean([r['high_tex_epe4'] for r in sub])
        hi12 = np.mean([r['high_tex_epe12'] for r in sub])
        low_worse_cnt = sum((r['low_tex_epe4'] - r['low_tex_epe2']) > 0 for r in sub)
        hi_worse_cnt = sum((r['high_tex_epe4'] - r['high_tex_epe2']) > 0 for r in sub)
        low_gt_hi_4 = sum(r['low_tex_epe4'] > r['high_tex_epe4'] for r in sub)
        return dict(
            **result,
            low_tex_epe=[float(low2), float(low4), float(low12)],
            high_tex_epe=[float(hi2), float(hi4), float(hi12)],
            low_tex_worsened_2_4=int(low_worse_cnt),
            high_tex_worsened_2_4=int(hi_worse_cnt),
            low_gt_high_at_4=int(low_gt_hi_4),
        )

    assert [d['name'] for d in diag_rows if d['low_tex_epe4'] is None] == ['fullmoon']
    out_json = dict(
        timing_summary=timing_summary,
        groups=groups,
        anchors=anchors,
        diag_summary=dict(
            all50=diag_summary(diag_rows),
            all49_no_moon=diag_summary([r for r in diag_rows if r['name'] != 'fullmoon']),
        ),
        per_image=per_image_ext,
        diagnostics=diag_rows,
    )
    (OUT / 'extended_results.json').write_text(json.dumps(out_json, indent=2), encoding='utf8')
    with (OUT / 'extended_timings.csv').open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(timing_rows[0]))
        w.writeheader()
        w.writerows(timing_rows)
    with (OUT / 'diagnostics_50.csv').open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(diag_rows[0]))
        w.writeheader()
        w.writerows(diag_rows)

    print('\n=== SUMMARY ===')
    for gname, g in groups.items():
        print(f"{gname:16s} | EPE[2,4,8,12] = {[round(g['epe_mean'][k],4) for k in (2,4,8,12)]} | imp/wors 2->4: {g['improved_2_to_4']}/{g['worsened_2_to_4']}, 2->12: {g['improved_2_to_12']}/{g['worsened_2_to_12']}, 4->12: {g['improved_4_to_12']}/{g['worsened_4_to_12']}")
        print(f"{'':16s} | rho[0,2,4,8,12] = {[round(g['rho_mean'][k],3) for k in (0,2,4,8,12)]} | best step dist: {g['best_step_counts']}")
    print('\nKey cases (book, scissors, fullmoon):')
    for n in ['book', 'scissors', 'fullmoon', 'sheep', 'teddy', 'flower', 'llama']:
        r = next(x for x in per_image_ext if x['name'] == n)
        d = next(x for x in diag_rows if x['name'] == n)
        values = [round(r['epe'][k], 4) for k in (2, 4, 8, 12)]
        print(n, 'EPE[2,4,8,12]', values, 'low/high EPE4', d['low_tex_epe4'], d['high_tex_epe4'])
    print('\nTexture stratification (all50 vs all49_no_moon):')
    print('  all50:', json.dumps(out_json['diag_summary']['all50']))
    print('  all49:', json.dumps(out_json['diag_summary']['all49_no_moon']))


if __name__ == '__main__':
    main()
