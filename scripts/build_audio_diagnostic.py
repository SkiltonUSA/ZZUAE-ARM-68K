#!/usr/bin/env python3
"""Add host audio reporting around an exactly reproduced recorded player."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--connection', default='nuflix-converter-root')
    parser.add_argument('--storage-trace', action='store_true', help='Record bounded USB read timing; dump only after close')
    parser.add_argument('--usb-read-cache', action='store_true', help='Experimental read-only USB cache; diagnostic only')
    parser.add_argument('--audio-gap-trace', action='store_true', help='Classify gaps by adjacent delivered PCM blocks; dump after close')
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    base = args.base.resolve()
    output = args.output.resolve()
    source = Path(__file__).resolve().parents[1]
    output.relative_to(workspace)
    if output.exists():
        raise ValueError('Use a fresh output directory; recorded builds stay intact')
    record = json.loads((base / 'build.json').read_text())
    for name in ('ZZUAE-Player', 'uae.elf', 'host.c', 'mmu.h', 'mmu_plan.h'):
        if sha(base / name) != record['artifacts'][name]:
            raise ValueError('Recorded artifact changed: ' + name)
    format_manifest = workspace / record['base'] / 'build.json'
    if sha(format_manifest) != record['base_manifest']:
        raise ValueError('Recorded display configuration changed')
    display_record = json.loads(format_manifest.read_text())

    spec = importlib.util.spec_from_file_location('uae_elf', source / 'amiga/uae4arm/elf.py')
    elf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(elf)
    payload, _, _ = elf.unpack((base / 'uae.elf').read_bytes(),
                              allocation_size=record['runtime_allocation_bytes'])
    if bytes(payload) not in (base / 'ZZUAE-Player').read_bytes():
        raise ValueError('Recorded executable does not contain the recorded ARM payload')

    output.mkdir(parents=True)
    for name in ('host.c', 'mmu.h', 'mmu_plan.h', 'zz_payload.h'):
        shutil.copy2(base / name, output / name)
    relative = lambda path: str(path.relative_to(workspace))
    size = record['runtime_allocation_bytes']
    flags = ['-DZZUAE_AUDIO_RESERVE', f'-DZZ_BLOCK_SIZE={size}',
             '-DZZ_CONTROL=0x480000', f'-DMB_ALLOCATION={size}u',
             '-DMB_MMU', '-DMB_DCACHE']
    # The recorded host's native fullscreen format is part of its identity.
    if display_record['rgb565_fullscreen']:
        flags.append('-DZZUAE_RGB565_FULLSCREEN')
    if record['disk_swap']:
        flags.append('-DZZUAE_DISK_SWAP')
    if record['pcmcia']:
        flags.append('-DZZUAE_PCMCIA')
    image = json.loads((workspace / 'amiga/upstream.json').read_text())['image']
    command = ['podman', '--connection', args.connection, 'run', '--rm',
               '--platform', 'linux/amd64', '-v', str(workspace) + ':/work',
               '-w', '/work', image, 'm68k-amigaos-gcc', '-std=c99',
               '-noixemul', '-m68020', '-O2', '-Wall', '-Wextra', '-Werror',
               *flags, '-I' + relative(output),
               '-I' + relative(source / 'amiga/uae4arm'),
               '-Iamiga/mesen_bench', '-Iamiga/arm_debug', '-Iamiga/arm_debug/zz9000',
               '-DZZ_HEADLESS_BENCH', '-DFF_DIRECT', '-DZZ_RELEASE',
               '-DZZ_HEADLESS_MMU', '-DZZ_HEADLESS_ICACHE', '-DZZ_APP_NAME="ZZUAE"',
               '-DZZ_APP_VERSION="' + record['version'] + '"', '-DZZ_MIN_STACK=131072',
               '-DUAE_BOOT', '-DZZUAE_SESSION_MENU', '-Dmain=zzuae_main',
               relative(source / 'amiga/uae4arm/audio_host.c'),
               'amiga/arm_debug/zz9000/launcher.c', relative(output / 'host.c'), '-lamiga']
    subprocess.run([*command, '-o', relative(output / 'Reference')], cwd=workspace, check=True)
    if sha(output / 'Reference') != record['artifacts']['ZZUAE-Player']:
        raise ValueError('Uninstrumented host differs from recorded player; do not test')
    target = output / 'ZZUAE-AudioTest'
    diagnostic_flags = ['-DZZUAE_AUDIO_DIAGNOSTIC']
    if args.storage_trace:
        diagnostic_flags.append('-DZZUAE_STORAGE_DIAGNOSTIC')
    if args.usb_read_cache:
        diagnostic_flags.append('-DZZUAE_USB_READ_CACHE')
    if args.audio_gap_trace:
        diagnostic_flags.append('-DZZUAE_AUDIO_GAP_TRACE')
    subprocess.run([*command, *diagnostic_flags, '-o', relative(target)],
                   cwd=workspace, check=True)
    if bytes(payload) not in target.read_bytes():
        raise ValueError('Diagnostic ARM payload changed')
    files = [source / 'amiga/uae4arm/audio_host.c', source / 'amiga/uae4arm/live_host.h',
             source / 'amiga/uae4arm/storage_host.h', source / 'amiga/uae4arm/storage_trace.h',
             source / 'amiga/uae4arm/usb_read_cache.h',
             source / 'amiga/uae4arm/audio_gap_trace.h',
             Path(__file__), output / 'host.c', output / 'zz_payload.h']
    manifest = {'version': record['version'], 'diagnostic_only': True, 'storage_trace': args.storage_trace,
                'usb_read_cache': args.usb_read_cache,
                'audio_gap_trace': args.audio_gap_trace,
                'reference_reproduced': True, 'arm_payload_unchanged': True,
                'base': relative(base), 'base_manifest_sha256': sha(base / 'build.json'),
                'reference_sha256': sha(output / 'Reference'),
                'diagnostic_sha256': sha(target),
                'arm_elf_sha256': sha(base / 'uae.elf'),
                'sources': {relative(f): sha(f) for f in files}}
    (output / 'build.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('Built diagnostic:', target)


if __name__ == '__main__':
    main()
