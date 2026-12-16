"""Compare retained and trial ARM payloads, including every presented frame."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys


def compare(case):
    profile, fixture, extra = case
    name = str(profile) + '-' + fixture + ('-ntsc' if '--ntsc' in extra else '-pal')
    if '--audio' in extra:
        name += '-pcm'
    if '--neon' not in extra:
        name += '-scalar'
    reports = []
    budgets = []
    for build in (args.reference, args.trial):
        out = args.root / name / build
        out.mkdir(parents=True, exist_ok=True)
        cpu = '020' if profile == 4 else '000'
        elf = args.root / (cpu + '-' + build) / 'uae.elf'
        args_cpu = ['--engine', '2', '--allocation-mib', '72'] if profile == 4 else ['--ram1m', '--allocation-mib', '64']
        path = out / 'state.json'
        cmd = [sys.executable, str(Path(__file__).with_name('check_machine.py')), '12',
               '--profile', str(profile), '--synthetic-rom', '--live', '--exact-event-state',
               '--elf', str(elf), '--capture-dir', str(out), '--state-report', str(path),
               '--copper-fixture', fixture, *args_cpu, *extra]
        if args.count_batches:
            cmd.append('--count-batches')
        if args.trace_fill and fixture == 'border' and build == args.trial:
            cmd.append('--trace-copper-fill')
        with (out / 'run.log').open('w') as f:
            subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, check=True)
        reports.append(json.loads(path.read_text()))
        if args.count_batches:
            log = (out / 'run.log').read_text()
            budgets.append(int(log.split('BATCHES complete=')[1].split()[0]))
    a, b = reports
    assert a == b, (name, [k for k in a if a[k] != b[k]])
    if '--audio' in extra:
        assert (out / 'audio/model-stereo.pcm').stat().st_size > 0
    else:
        assert len(a['frame_hashes']) == 12
    print('PASS', name, *budgets, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--reference', default='ref')
    parser.add_argument('--trial', default='full')
    parser.add_argument('--aga-only', action='store_true', help='Compare only A1200 players')
    parser.add_argument('--contention-only', action='store_true')
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--count-batches', action='store_true', help='Print complete 100k Unicorn budgets for each payload')
    parser.add_argument('--trace-fill', action='store_true', help='Require vector fill in the NEON border test only')
    args = parser.parse_args()
    assert args.reference != args.trial
    fixtures = ('horizontal', 'lineend', 'masked', 'dense', 'skip', 'restart', 'listtoggle', 'cpuwrites', 'colorwrite')
    cases = [(p, f, ['--neon']) for f in fixtures for p in (1, 3, 4)]
    cases.extend((p, 'horizontal', opts) for p in (1, 3, 4) for opts in (
        ['--neon', '--audio', '--audio-pressure', '--display-rate', '50'], ['--ntsc'], ['--ntsc', '--neon']))
    cases.extend((p, 'border', opts) for p in (1, 3, 4) for opts in ([], ['--neon']))
    contention = [(p, f, ['--neon', *extra]) for p in (1, 3, 4)
                  for f in ('planes', 'blitwait') for extra in ([], ['--ntsc'])]
    cases = contention if args.contention_only else cases + contention
    if args.aga_only:
        cases = [case for case in cases if case[0] == 4]
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(compare, cases))
