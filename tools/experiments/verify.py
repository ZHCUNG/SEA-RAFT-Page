"""Recompute the reported comparisons with the Python standard library."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, median


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(value, expected, label, tolerance=1e-8):
    require(math.isclose(float(value), float(expected), abs_tol=tolerance),
            f"{label}: {value} differs from {expected}")


def check_group(label, rows, summary):
    n = len(rows)
    require(n == summary['count'], label + ' count')
    for step in range(13):
        for field in ('epe', 'rho'):
            close(mean(x[field][step] for x in rows), summary[field + '_mean'][step],
                  f'{label} step {step} {field}')
    changes = []
    for i, j in ((2, 4), (4, 12)):
        lower = sum(x['epe'][j] < x['epe'][i] for x in rows)
        higher = sum(x['epe'][j] > x['epe'][i] for x in rows)
        require(lower == summary[f'improved_{i}_to_{j}'] and higher == summary[f'worsened_{i}_to_{j}'],
                f'{label} count mismatch at {i} to {j}')
        changes.append((lower, higher))
    print(f'{label}: {changes[0][0]}/{n} improved at 2 to 4, {changes[1][1]}/{n} worsened at 4 to 12')


def verify(data, results):
    def table(path):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.DictReader(stream))

    folder = data / 'extended'
    ext = json.loads((folder / 'extended_results.json').read_text(encoding='utf8'))
    mb = json.loads((folder / 'middlebury_results.json').read_text(encoding='utf8'))
    images = {r['name']: r for r in ext['per_image']}
    require(len(images) == len(ext['per_image']) == 50, 'Expected 50 distinct image names')
    require(len({r['name'] for r in mb['scenes']}) == len(mb['scenes']) == 8, 'Expected eight scenes')
    others = [row for n, row in images.items() if n != 'fullmoon']
    require(len(others) == 49, 'Moon must be present in the full cohort')
    check_group('All 50', images.values(), ext['groups']['all50'])
    check_group('Excluding Moon', others, ext['groups']['all49_no_moon'])
    for group in ('pilot6', 'extra44'):
        check_group(group, [r for r in images.values() if r['group'] == group], ext['groups'][group])
    check_group('Middlebury', mb['scenes'], mb['summary'])
    best = [x['epe'].index(min(x['epe'])) for x in images.values()]
    require([best.count(i) for i in range(13)] == ext['groups']['all50']['best_step_counts'], 'Best steps')
    print(f'{sum(1 <= i <= 5 for i in best)}/50 lowest at steps 1 to 5, {best.count(2)} at step 2')
    u = mean(x['u_down_e_up_24'] for x in mb['scenes'])
    close(u, mb['summary']['u_down_e_up_mean'], 'Middlebury equal-scene average')
    pos = sum(x['rho'][4] > 0 for x in mb['scenes'])
    require(pos == mb['summary']['rho_pos'][4], 'Positive correlations')
    print(f'Middlebury: {pos}/8 positive correlations at step 4, mean U down and EPE up {u:.2f}%')

    base = table(data / 'per_image.csv')
    require(len({(r['name'], r['region'], r['step']) for r in base}) == len(base) == 500,
            'Expected 50 images x 2 regions x 5 steps')
    for r in base:
        field = {'full': 'epe', 'inner': 'epe_inner'}[r['region']]
        close(r['epe'], images[r['name']][field][int(r['step'])], r['name'] + ' ' + field, 1e-5)
    extra = [r for r in table(data / 'changes.csv') if r['group'] == 'extra44' and r['region'] == 'full']
    require(len(extra) == 44, 'New images')
    share = mean(float(x['u_down_error_up_pct']) for x in extra)
    print(f'New 44: mean U down and EPE up {share:.2f}%')

    diag = {r['name']: r for r in ext['diagnostics']}
    records = table(folder / 'diagnostics_50.csv')
    require(diag.keys() == images.keys() == {r['name'] for r in records} and len(records) == 50, 'Diagnostics')
    keys = [f'{g}_tex_epe{i}' for g in ('low', 'high') for i in (2, 4, 12)]
    for r in records:
        n = r['name']
        d = diag[n]
        for k in ['gradient_q25', 'gradient_q75', 'low_pixels', 'high_pixels', *keys]:
            if d[k] is None:
                require(n == 'fullmoon' and r[k] == '', n + ' ' + k)
            else:
                close(r[k], d[k], n + ' ' + k)
        if n == 'fullmoon':
            require(d['gradient_q25'] == d['gradient_q75'] == 0 and all(d[k] is None for k in keys),
                    'Moon has coincident thresholds')
        else:
            require(d['gradient_q25'] < d['gradient_q75'] and
                    0 < d['low_pixels'] + d['high_pixels'] <= 488 * 320, n + ' gradient groups')
    for level in ('high', 'low'):
        key = level + '_tex_epe'
        values = [mean(row[key + str(i)] for n, row in diag.items() if n != 'fullmoon') for i in (2, 4, 12)]
        for i, v in enumerate(values):
            close(v, ext['diag_summary']['all49_no_moon'][key][i], key)
        print(f'{level} gradient (49 images): mean 2 to 4 change {values[1]-values[0]:+.4f} px')

    for path, key, summary in ((data / 'timings.csv', 'path', table(data / 'latency.csv')),
                               (folder / 'extended_timings.csv', 'iters', ext['timing_summary'])):
        times = table(path)
        for row in summary:
            values = [float(x['ms']) for x in times if x[key] == str(row[key])]
            require(len(values) == 30, path.name + ' sample count')
            close(median(values), row['median'], path.name + ' median')
    require({r['model'] for r in table(results / 'benchmark.csv')} == {'sea'}, 'Benchmark models')
    print('All consistency checks passed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='Verify the local outputs from reproduce.py')
    root = Path(__file__).resolve().parent
    if parser.parse_args().run:
        verify(root / 'supplement/data', root / 'results')
    else:
        verify(root, root)
