#!/usr/bin/env python3
"""Build a bounded input diagnostic around an unchanged recorded ARM payload.

Run from the prepared development workspace. Outputs must be new directories.
The diagnostic is deliberately named differently from every production player.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--base', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--connection', default='podman-machine-default-root')
a = p.parse_args()
workspace = Path.cwd()
repo = Path(__file__).resolve().parents[1]
base = a.base.resolve()
out = a.output.resolve()
out.mkdir(parents=True, exist_ok=False)
record = json.loads((base / 'promotion.json').read_text())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(base / 'uae.elf') == record['arm_elf_sha256']
assert sha(base / record['artifact']) == record['artifact_sha256']
for name in ('host.c', 'mmu.h', 'mmu_plan.h', 'zz_payload.h'):
    shutil.copy2(base / name, out / name)
host = (out / 'host.c').read_text()
marker = '        return registered_run(argv);'
assert host.count(marker) == 1
host = host.replace(marker, 'if(!frame_limit){puts("ERROR Bounded diagnostic only");return 20;}\n'
                    'puts("DIAGNOSTIC compatibility input; production ARM payload unchanged");\n' + marker)
(out / 'host.c').write_text(host)
live = (repo / 'amiga/uae4arm/live_host.h').read_text()
marker = 'static void live_joystick(void){'
assert live.count(marker) == 1 and live.count('live_frames++;') == 2
live = live.replace(marker, '#include "gameplay_input.h"\n' + marker)
live = live.replace('live_frames++;', 'live_frames++;zu_compatibility_input(live_frames);')
(out / 'live_host.h').write_text(live)
shutil.copy2(repo / 'tests/amiga/uae4arm/gameplay_input.h', out)
old, new = str(base.relative_to(workspace)), str(out.relative_to(workspace))
cmd = [s.replace('${WORKSPACE}', str(workspace)).replace(old, new)
       for s in record['compile_command']]
cmd[cmd.index('--connection') + 1] = a.connection
cmd += ['-DZZ_APP_VERSION="' + record['version'] + '"', '-o', new + '/ZZUAE-CompatTest']
subprocess.run(cmd, check=True)
assert sha(out / 'zz_payload.h') == sha(base / 'zz_payload.h')
(out / 'diagnostic.json').write_text(json.dumps({
    'arm_elf_sha256': record['arm_elf_sha256'],
    'retained_player_sha256': record['artifact_sha256'],
    'diagnostic_sha256': sha(out / 'ZZUAE-CompatTest'),
    'input_header_sha256': sha(out / 'gameplay_input.h'),
    'host_sha256': sha(out / 'host.c'),
    'live_host_sha256': sha(out / 'live_host.h'),
    'compile_command': cmd,
    'scope': 'Bounded gameplay coverage; presentation-frame input, not matched-cycle benchmarking'
}, indent=2) + '\n')
