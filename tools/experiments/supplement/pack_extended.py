"""Build the browser data from full-precision results. Only uses the standard library."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean


def rounded(value):
    return round(value, 4) if value is not None else None


def rlist(vals, d=4):
    return [round(float(v), d) for v in vals]


def make_payload(ext, mb):
    featured_names = ['book', 'scissors', 'flower', 'llama', 'teddy', 'sheep', 'fullmoon']
    featured = {}
    for n in featured_names:
        row = next(x for x in ext['per_image'] if x['name'] == n)
        diag = next(x for x in ext['diagnostics'] if x['name'] == n)
        featured[n] = dict(
            epe=rlist(row['epe'], 4),
            best=min(range(len(row['epe'])), key=row['epe'].__getitem__),
            rho=rlist(row['rho'], 3),
            flat_pct=round(diag['flat_pct'], 1),
            low4=rounded(diag['low_tex_epe4']),
            high4=rounded(diag['high_tex_epe4']),
            drift24=[round(diag['drift_u_24'], 4), round(diag['drift_v_24'], 4)],
            abs_u4_share=round(diag['abs_u4_share'], 1),
        )

    groups = {}
    for k in ('all50', 'all49_no_moon', 'pilot6', 'extra44'):
        g = ext['groups'][k]
        groups[k] = dict(
            count=g['count'],
            epe=rlist(g['epe_mean'], 4),
            rho=rlist(g['rho_mean'], 3),
            imp24=g['improved_2_to_4'],
            wors24=g['worsened_2_to_4'],
            imp412=g['improved_4_to_12'],
            wors412=g['worsened_4_to_12'],
            imp212=g['improved_2_to_12'],
            wors212=g['worsened_2_to_12'],
            best=g['best_step_counts'],
        )

    diag_summary = {}
    for k, d in ext['diag_summary'].items():
        diag_summary[k] = dict(count=d['count'], rho_flat_d24=round(d['spearman_flat_vs_delta24'], 3))
        if 'low_tex_epe' in d:
            diag_summary[k].update(
                low=rlist(d['low_tex_epe'], 4),
                high=rlist(d['high_tex_epe'], 4),
                delta24=[round(d[key][1] - d[key][0], 4) for key in ('low_tex_epe', 'high_tex_epe')],
                low_wors=d['low_tex_worsened_2_4'],
                high_wors=d['high_tex_worsened_2_4'],
            )

    timing = [
        dict(
            iters=t['iters'],
            p25=round(t['p25'], 2),
            median=t['median'],
            p75=round(t['p75'], 2),
            p90=round(t['p90'], 2),
        )
        for t in ext['timing_summary']
    ]

    mb_scenes = [
        dict(
            name=s['name'],
            w=s['w'],
            h=s['h'],
            max_gt=round(s['gt_max_mag'], 1),
            mean_gt=round(s['gt_mean_mag'], 2),
            epe=rlist(s['epe'], 4),
            delta=[round(s['epe'][j] - s['epe'][i], 4) for i, j in [(2, 4), (4, 12)]],
            over1=rlist(s['over1'], 2),
            rho=rlist(s['rho'], 3),
            q5q1=round(s['q5_minus_q1'][4], 4),
            u_down_e_up=round(s['u_down_e_up_24'], 2),
            best=s['best_step'],
        )
        for s in mb['scenes']
    ]

    mb_sum = dict(
        count=mb['summary']['count'],
        epe=rlist(mb['summary']['epe_mean'], 4),
        rho=rlist(mb['summary']['rho_mean'], 3),
        rho_pos=mb['summary']['rho_pos'],
        imp24=mb['summary']['improved_2_to_4'],
        wors24=mb['summary']['worsened_2_to_4'],
        imp412=mb['summary']['improved_4_to_12'],
        wors412=mb['summary']['worsened_4_to_12'],
        imp212=mb['summary']['improved_2_to_12'],
        wors212=mb['summary']['worsened_2_to_12'],
        u_down_e_up=round(mb['summary']['u_down_e_up_mean'], 2),
        q5q1_4=round(mb['summary']['q5_minus_q1_step4'], 4),
    )

    return dict(
        groups=groups,
        featured=featured,
        diag=diag_summary,
        timing=timing,
        middlebury=dict(summary=mb_sum, scenes=mb_scenes),
    )


def write_script(path, ext, mb, changes):
    payload = make_payload(ext, mb)
    extra = payload['groups']['extra44']
    with changes.open(encoding='utf-8-sig', newline='') as stream:
        shares = [float(r['u_down_error_up_pct']) for r in csv.DictReader(stream)
                  if r['group'] == 'extra44' and r['region'] == 'full']
    if len(shares) != extra['count']:
        raise ValueError('Unexpected image count in changes.csv')
    extra['u_down_e_up'] = round(mean(shares), 2)
    data = json.dumps(payload, separators=(',', ':'), allow_nan=False)
    path.write_bytes(('window.EXTENDED=' + data + ';\n').encode('utf8'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path(__file__).resolve().parent / 'data' / 'extended')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    files = [args.data / name for name in ('extended_results.json', 'middlebury_results.json')]
    target = args.out or args.data / 'extended.js'
    ext, mb = (json.loads(f.read_text(encoding='utf8')) for f in files)
    write_script(target, ext, mb, args.data.parent / 'changes.csv')
    print('Wrote', target)
