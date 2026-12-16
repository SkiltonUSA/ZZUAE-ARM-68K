#!/usr/bin/env python3
"""Build standalone development players with the hardware-tested ARM payloads.

Run in the prepared development workspace. Keep the release host's normal
session timeout, DF1 offset, USB, MMU setup and teardown. No installation.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_copper_spans import COPPER_SPANS

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'amiga/uae4arm'))
from elf import unpack

VERSION, = re.findall(r'^#define ZU_VERSION "([^"]+)"',
                      (REPO / 'amiga/uae4arm/version.h').read_text(), re.M)
# The deferred build must use normal input and no diagnostic counters.
DEFERRED_020 = 'ea9f029b8f9e6609fc69ae48ab95148f5213761390a73aceb7425060847d378e'
BUILDS = {
    '000': ('compatible-r2', 'ZZUAE-Player', 64,
            '27358fd9c53dc3ad3e5d0bdbc78574700a5f1e29df86631d8df0dc226950345f'),
    '020': ('accelerated', 'ZZUAE-JIT', 72,
            '0ab1a3ff472626a9282f2d3109bade24fc48ff7bfb4f0b9a05a6a40f443b0f34'),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(cpu, root, out, connection, deferred=False):
    base, player, mib, expected = BUILDS[cpu]
    release = Path('.context/uae-release064') / base
    if deferred:
        if cpu != '020':
            raise ValueError('Deferred AGA output needs the 020 player')
        expected = DEFERRED_020
    trial = root / (cpu + ('-deferred' if deferred else '-full'))
    work = out / cpu
    work.mkdir()
    recipe = json.loads((release / 'promotion.json').read_text())
    retained = json.loads((REPO / 'docs/installer-refresh-inputs.json').read_text())
    original = retained['retained_executables']['ZZUAE/Support/Runtime/' + player]
    if sha(release / recipe['artifact']) != original:
        raise ValueError('Unexpected retained executable for ' + player)
    elf = trial / 'uae.elf'
    info = json.loads((trial / 'build.json').read_text())
    if deferred and info.get('deferred_output') != sha(REPO / 'scripts/prepare_deferred_output.py'):
        raise ValueError('Deferred output source changed')
    if sha(elf) != expected or tuple(info['copper']) != COPPER_SPANS or info['engine'] != cpu:
        raise ValueError('Expected the verified full Copper payload for ' + cpu)
    image, relocations, entry = unpack(elf.read_bytes(), allocation_size=mib << 20)
    # Regenerate the header from the accepted ELF, preserving only the release
    # mapping probe. Do not use diagnostic C code or its test timeout.
    mapping, = [line for line in (release / 'zz_payload.h').read_text().splitlines()
                if ' zz_mapping_probe[]=' in line]
    header = (f'#define ZZ_ENTRY {entry}u\nstatic const unsigned char zz_image[]={{'
              + ','.join(map(str, image)) + '};\n' + mapping
              + '\nstatic const unsigned long zz_relocations[]={'
              + ','.join(map(str, relocations)) + '};\n')
    if header != (trial / 'zz_payload.h').read_text():
        raise ValueError('Test and player payload headers differ')
    (work / 'zz_payload.h').write_text(header)
    for name in ('host.c', 'mmu.h', 'mmu_plan.h'):
        shutil.copyfile(release / name, work / name)
    offset, = [line for line in (work / 'host.c').read_text().splitlines()
               if line.startswith('#define UAE_DISK1_OFFSET ')]
    if offset not in (trial / 'host.c').read_text().splitlines():
        raise ValueError('DF1 address changed')
    cmd = [arg.replace('${WORKSPACE}', str(Path.cwd())) for arg in recipe['compile_command']]
    cmd[cmd.index('--connection') + 1] = connection
    # Detect changes in headers, compiler and external 68k support code.
    def compile_at(folder, version, target):
        command = [arg.replace(str(release), str(folder)) for arg in cmd]
        subprocess.run([*command, f'-DZZ_APP_VERSION="{version}"', '-o', str(target)], check=True)
    compile_at(release, recipe['version'], work / 'reference')
    if sha(work / 'reference') != original:
        raise ValueError('The original player no longer reproduces')
    target = out / player
    compile_at(work, VERSION, target)
    if bytes(image) not in target.read_bytes():
        raise ValueError('Missing ARM image in ' + player)
    return {'player': player, 'original_sha256': original, 'arm_elf_sha256': expected,
            'sha256': sha(target), 'host_source_sha256': sha(work / 'host.c')}


def build_launcher(out, assets, connection):
    # Verify the retained launcher artwork independently of the new UI.
    recipe = json.loads((assets / 'layout-build.json').read_text())
    expected = json.loads((REPO / 'docs/installer-refresh-inputs.json').read_text())
    source = REPO.relative_to(Path.cwd()) / 'amiga/uae4arm'
    command = ['podman', '--connection', connection, 'run', '--rm',
               '--platform', 'linux/amd64', '-v', str(Path.cwd()) + ':/work',
               '-w', '/work', recipe['image'], 'm68k-amigaos-gcc', '-std=c99',
               '-noixemul', '-m68020', '-O2', '-Wall', '-Wextra', '-Werror',
               '-Wno-misleading-indentation', '-I' + str(assets)]
    if sha(assets / 'ZZUAE') != expected['launcher_sha256']:
        raise ValueError('Unrecognised launcher assets')
    launcher = out / 'ZZUAE'
    subprocess.run([*command, source / 'launcher.c', '-lamiga', '-o', launcher], check=True)
    if ('ZZUAE ' + VERSION).encode() not in launcher.read_bytes():
        raise ValueError('Development version string missing')
    return sha(launcher)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--deferred-output', action='store_true',
                        help='Build only the experimental 020 player with deferred AGA output')
    parser.add_argument('--launcher-assets', type=Path,
                        help='Also build the native launcher using retained artwork')
    parser.add_argument('--connection', default='nuflix-converter-root')
    args = parser.parse_args()
    out = args.output.resolve().relative_to(Path.cwd())
    out.mkdir(parents=True, exist_ok=False)
    cpus = ('020',) if args.deferred_output else BUILDS
    players = [build(cpu, args.root, out, args.connection, args.deferred_output) for cpu in cpus]
    record = {'version': VERSION, 'copper': COPPER_SPANS, 'players': players}
    if args.deferred_output:
        record['deferred_output'] = True
    if args.launcher_assets:
        assets = args.launcher_assets.resolve().relative_to(Path.cwd())
        record['launcher_sha256'] = build_launcher(out, assets, args.connection)
    (out / 'players.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    main()
