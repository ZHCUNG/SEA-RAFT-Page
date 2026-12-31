"""Build both downloads and the extended charts from the same measurements."""
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from experiments.export_tables import csv_bytes, reference_tables
from experiments.supplement.pack_extended import write_script

SITE = Path(__file__).resolve().parents[1]
SCRIPTS = SITE / 'tools' / 'experiments'
TABLES = (
    'anchors', 'change_summary', 'changes', 'checks', 'latency', 'leave_one_out',
    'map_scales', 'matches', 'paired_timing', 'per_image', 'quintile_summary',
    'quintiles', 'sensitivity', 'summary', 'timings',
)


def archive(target, files):
    with ZipFile(target, 'w') as z:
        for name, content in sorted(files.items()):
            z.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)


def load_extended(data):
    ext = json.loads((data / 'extended/extended_results.json').read_text(encoding='utf8'))
    if 'gradient_q25' in ext['diagnostics'][0]:
        return ext

    # Earlier runs did not save the cutoffs. Reuse their timing and predictions
    # and recover the missing cutoffs from the exact frame A crop.
    from experiments.samples import crop
    from experiments.supplement.texture import gradients, thresholds

    for row in ext['diagnostics']:
        n = row['name']
        rgb = crop(n, (536, 320), data.parents[1] / 'inputs/GrabCut.zip')[:, 24:512]
        info, low, _ = thresholds(gradients(rgb)[2])
        row.update(info)
        if low is None:
            if n != 'fullmoon':
                raise ValueError('Unexpected coincident thresholds on ' + n)
            for level in ('low', 'high'):
                for step in (2, 4, 12):
                    row[f'{level}_tex_epe{step}'] = None
    summary = ext['diag_summary']['all50']
    ext['diag_summary']['all50'] = {
        k: v for k, v in summary.items() if k == 'count' or k.startswith('spearman_')
    }
    return ext


def build(pilot, assets):
    data = pilot / 'supplement/data'
    results = pilot / 'results'
    mb = (data / 'extended/middlebury_results.json').read_bytes()
    ext = load_extended(data)
    files = {name + '.csv': (data / (name + '.csv')).read_bytes() for name in TABLES}
    files.update(reference_tables(results))
    files.update({
        'environment.json': (data / 'environment.json').read_bytes(),
        'sea.json': (results / 'sea.json').read_bytes(),
        'extended/extended_results.json': json.dumps(ext, indent=2, allow_nan=False).encode(),
        'extended/diagnostics_50.csv': csv_bytes(ext['diagnostics']),
        'extended/extended_timings.csv': (data / 'extended/extended_timings.csv').read_bytes(),
        'extended/middlebury_results.json': mb,
    })
    archive(assets / 'measurements.zip', files)
    sources = [*SCRIPTS.glob('*.py'), *SCRIPTS.glob('supplement/*.py')]
    sources.extend(SCRIPTS / name for name in ('manifest.txt', 'requirements.txt', 'README.md'))
    code = {f.relative_to(SCRIPTS).as_posix(): f.read_bytes() for f in sources}
    code['SEA-RAFT-LICENSE.txt'] = (assets / 'LICENSE.txt').read_bytes()
    archive(assets / 'experiment-code.zip', code)
    write_script(assets / 'extended.js', ext, json.loads(mb), data / 'changes.csv')


if __name__ == '__main__':
    build(SITE.parent / 'pilot', SITE / 'assets')
