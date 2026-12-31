"""Evaluate SEA-RAFT-S (Spring-S) on the 8 official Middlebury ground-truth optical flow pairs.
Uses native resolution (with SEA-RAFT's built-in InputPadder), FP32, TF32 off, iters=0..12.
Masks unknown GT flow (|u| >= 1e9 or |v| >= 1e9).
"""
import hashlib, io, json, os, struct, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent
os_dir = ROOT.parent
sys.path.insert(0, str(os_dir))
os.chdir(os_dir)

from sea_test import net, torch, image_tensor

MB_DIR = os_dir / 'inputs' / 'middlebury'
IMG_ZIP = MB_DIR / 'other-color-twoframes.zip'
GT_ZIP = MB_DIR / 'other-gt-flow.zip'
OUT = ROOT / 'data' / 'extended'
OUT.mkdir(parents=True, exist_ok=True)
MAX_ITERS = 12


def read_flo_bytes(raw: bytes) -> np.ndarray:
    magic = struct.unpack('<f', raw[:4])[0]
    assert abs(magic - 202021.25) < 1e-3, f'Invalid .flo magic: {magic}'
    w, h = struct.unpack('<ii', raw[4:12])
    arr = np.frombuffer(raw, dtype='<f4', offset=12).reshape(h, w, 2)
    return arr.copy()


@torch.inference_mode()
def infer_12(a: np.ndarray, b: np.ndarray):
    x, y = image_tensor(a), image_tensor(b)
    net.args.iters = 4
    p = net(x, y, iters=MAX_ITERS, test_mode=True)
    f = np.stack([v[0].permute(1, 2, 0).cpu().numpy() for v in p['flow']])
    info = torch.cat(p['info'])
    u = (
        info[:, :2].softmax(dim=1)
        * torch.stack([info[:, 2].clamp(0, 10), info[:, 3].clamp(0, 0)], 1)
    ).sum(1).cpu().numpy()
    return f, u


def main():
    for line in (os_dir / 'manifest.txt').read_text().splitlines():
        digest, path = line.split('  ')
        if path.startswith(('inputs/middlebury/', 'weights/')):
            assert hashlib.sha256((os_dir / path).read_bytes()).hexdigest() == digest, path
    z_img = zipfile.ZipFile(IMG_ZIP)
    z_gt = zipfile.ZipFile(GT_ZIP)

    gt_files = sorted(f for f in z_gt.namelist() if f.endswith('flow10.flo'))
    assert len(gt_files) == 8
    results = []
    for gf in gt_files:
        scene = Path(gf).parent.name
        f10 = f'other-data/{scene}/frame10.png'
        f11 = f'other-data/{scene}/frame11.png'
        a = np.array(Image.open(io.BytesIO(z_img.read(f10))).convert('RGB'))
        b = np.array(Image.open(io.BytesIO(z_img.read(f11))).convert('RGB'))
        gt = read_flo_bytes(z_gt.read(gf))
        assert a.shape[:2] == b.shape[:2] == gt.shape[:2], (scene, a.shape, gt.shape)

        valid = (np.abs(gt[..., 0]) < 1e9) & (np.abs(gt[..., 1]) < 1e9) & np.isfinite(gt).all(axis=-1)
        gt_mag = np.linalg.norm(gt[valid], axis=-1)

        f, u = infer_12(a, b)
        err = np.linalg.norm(f - gt[None, ...], axis=-1)  # [13, H, W]

        epe = []
        over1 = []
        rhos = []
        q5_minus_q1 = []
        for t in range(MAX_ITERS + 1):
            ev = err[t][valid]
            uv = u[t][valid]
            epe.append(float(ev.mean()))
            over1.append(float((ev > 1.0).mean() * 100.0))
            r = spearmanr(uv, ev).statistic
            rhos.append(0.0 if np.isnan(r) else float(r))
            order = np.argsort(uv)
            n5 = len(order) // 5
            q1_e = float(ev[order[:n5]].mean())
            q5_e = float(ev[order[-n5:]].mean())
            q5_minus_q1.append(q5_e - q1_e)

        # U fell & EPE rose from step 2 to step 4
        u_down_e_up = float(((u[4][valid] < u[2][valid]) & (err[4][valid] > err[2][valid])).mean() * 100.0)
        e_down_24 = float((err[4][valid] < err[2][valid]).mean() * 100.0)
        best_step = int(np.argmin(epe))

        results.append(dict(
            name=scene,
            w=int(a.shape[1]),
            h=int(a.shape[0]),
            valid_pct=float(valid.mean() * 100.0),
            gt_mean_mag=float(gt_mag.mean()),
            gt_p95_mag=float(np.percentile(gt_mag, 95)),
            gt_max_mag=float(gt_mag.max()),
            epe=epe,
            over1=over1,
            rho=rhos,
            q5_minus_q1=q5_minus_q1,
            delta24=epe[4] - epe[2],
            delta4_12=epe[12] - epe[4],
            delta2_12=epe[12] - epe[2],
            u_down_e_up_24=u_down_e_up,
            e_down_24=e_down_24,
            best_step=best_step,
        ))
        print(
            f"{scene:12s} ({a.shape[1]}x{a.shape[0]}, maxGT={gt_mag.max():5.1f}px) | "
            f"EPE[0,2,4,8,12]={[round(epe[k],4) for k in (0,2,4,8,12)]} | "
            f"rho[0,2,4,12]={[round(rhos[k],3) for k in (0,2,4,12)]} | best={best_step}"
        )

    epes = np.array([r['epe'] for r in results])
    rhos = np.array([r['rho'] for r in results])
    summary = dict(
        count=len(results),
        epe_mean=epes.mean(0).tolist(),
        rho_mean=rhos.mean(0).tolist(),
        rho_pos=(rhos > 0).sum(0).tolist(),
        improved_2_to_4=int((epes[:, 4] < epes[:, 2]).sum()),
        worsened_2_to_4=int((epes[:, 4] > epes[:, 2]).sum()),
        improved_4_to_12=int((epes[:, 12] < epes[:, 4]).sum()),
        worsened_4_to_12=int((epes[:, 12] > epes[:, 4]).sum()),
        improved_2_to_12=int((epes[:, 12] < epes[:, 2]).sum()),
        worsened_2_to_12=int((epes[:, 12] > epes[:, 2]).sum()),
        u_down_e_up_mean=float(np.mean([r['u_down_e_up_24'] for r in results])),
        q5_minus_q1_step4=float(np.mean([r['q5_minus_q1'][4] for r in results])),
    )
    out = dict(summary=summary, scenes=results)
    (OUT / 'middlebury_results.json').write_text(json.dumps(out, indent=2), encoding='utf8')
    print('\n=== MIDDLEBURY SUMMARY (8 scenes, equal weight) ===')
    print('EPE[0,1,2,3,4,8,12]:', [round(summary['epe_mean'][k], 4) for k in (0, 1, 2, 3, 4, 8, 12)])
    print('rho[0,1,2,3,4,8,12]:', [round(summary['rho_mean'][k], 3) for k in (0, 1, 2, 3, 4, 8, 12)])
    print(f"2->4: {summary['improved_2_to_4']} imp / {summary['worsened_2_to_4']} wors | 4->12: {summary['improved_4_to_12']} imp / {summary['worsened_4_to_12']} wors | 2->12: {summary['improved_2_to_12']} imp / {summary['worsened_2_to_12']} wors")
    print(f"Step 4 Q5-Q1 mean EPE = {summary['q5_minus_q1_step4']:+.4f} px | U-down & EPE-up (2->4) = {summary['u_down_e_up_mean']:.2f}%")


if __name__ == '__main__':
    main()
