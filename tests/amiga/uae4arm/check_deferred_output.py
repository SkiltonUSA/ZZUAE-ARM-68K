"""Compare ARM-model AGA output before, during and after Paula queue pressure."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def compare(args, fixture, ntsc):
    name = fixture + ('-ntsc' if ntsc else '-pal')
    results = []
    for variant, elf in (('control', args.control), ('trial', args.trial)):
        folder = args.output / name / variant
        folder.mkdir(parents=True, exist_ok=True)
        state = folder / 'state.json'
        cmd = [sys.executable, str(Path(__file__).with_name('check_machine.py')), '12',
               '--profile', '4', '--engine', '2', '--allocation-mib', '72', '--neon',
               '--synthetic-rom', '--live', '--exact-event-state', '--copper-fixture', fixture,
               '--audio', '--audio-pressure', '--display-rate', '50', '--require-early-pressure',
               '--elf', str(elf), '--capture-dir', str(folder), '--state-report', str(state)]
        if ntsc:
            cmd.append('--ntsc')
        if variant == 'trial':
            cmd.append('--trace-deferred-output')
        with (folder / 'run.log').open('w') as log:
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
        results.append(json.loads(state.read_text()))
    control, trial = results
    assert control == trial, (name, [k for k in control if control[k] != trial.get(k)])
    frames = control['presented_at']
    assert 2 <= len(frames) == len(control['frame_hashes']) < 12
    assert frames[0] < 6 and frames[-1] == 11 and frames[1] - frames[0] > 1
    if fixture == 'wideplanes':
        assert len(set(control['frame_hashes'][2:])) > 1, 'source stayed static'
    print('PASS', name, len(control['frame_hashes']), 'frames presented', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('control', type=Path)
    parser.add_argument('trial', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    for fixture in ('wideplanes', 'planes'):
        for ntsc in (False, True):
            compare(args, fixture, ntsc)
