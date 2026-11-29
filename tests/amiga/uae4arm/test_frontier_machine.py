#!/usr/bin/env python3
"""Compare isolated Frontier candidates in the ARM instruction model.

Build directory names follow build_frontier_candidates.py examples in the
validation report. This does not establish hardware speed or audible quality.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--builds', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=False)
checker = Path(__file__).with_name('check_machine.py')
rows = []


def run(engine, variant, fixture, selected=1):
    label = f'{engine}-{variant}-{fixture}-{selected}'
    state_path = a.output / (label + '.json')
    cmd = [sys.executable, str(checker), '30' if fixture == 'smc' else '2',
           '--elf', str(a.builds / f'{engine}-{variant}-r1' / 'uae.elf'),
           '--allocation-mib', '72' if engine == '020' else '64',
           '--profile', '4' if engine == '020' else '1', '--synthetic-rom',
           '--neon', '--exact-event-state', '--state-report', str(state_path)]
    if engine == '020':
        cmd += ['--engine', str(selected)]
    cmd += ['--smc-fixture', '--smc-extended'] if fixture == 'smc' else ['--timing-fixture', fixture]
    with (a.output / (label + '.log')).open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    state = json.loads(state_path.read_text())
    accounting = state.pop('cycle_accounting')
    if engine == '020':
        # The legacy counter truncates fractional cycles per dispatch. Grouping
        # changes that loss. The checker verifies every counter write against
        # the raw event clock; compare raw elapsed cycles and all beam reads.
        assert accounting['started']
        assert accounting['reported'] == state['result'][2]
        assert accounting['raw'] == accounting['reported'] * 256 + accounting['remainders']
        state['result'][2] = accounting['raw']
        state['result'][0] = 0  # dispatch count, not architectural state
    return state


for candidate, fixture in [('division', 'division'), ('division', 'irq'), ('clear', 'zero-blit')]:
    reference = run('000', 'reference', fixture)
    actual = run('000', candidate, fixture)
    assert reference == actual, (candidate, fixture)
    rows.append({'engine': '000', 'candidate': candidate, 'fixture': fixture, 'pass': True})
    print('PASS', rows[-1], flush=True)

for fixture, candidates in [('multiply', ['groups']), ('irq', ['memory', 'groups']),
                            ('beam', ['memory', 'groups']), ('bits', ['groups']),
                            ('memory', ['memory']), ('smc', ['memory', 'groups'])]:
    interpreter = run('020', 'reference', fixture, 2)
    reference = run('020', 'reference', fixture)
    assert interpreter == reference, ('reference JIT', fixture)
    for candidate in candidates:
        actual = run('020', candidate, fixture)
        assert actual == reference, (candidate, fixture)
        rows.append({'engine': '020', 'candidate': candidate, 'fixture': fixture, 'pass': True})
        print('PASS', rows[-1], flush=True)
(a.output / 'results.json').write_text(json.dumps(rows, indent=2) + '\n')
