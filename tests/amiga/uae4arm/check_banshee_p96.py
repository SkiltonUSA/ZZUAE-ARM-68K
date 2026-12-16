#!/usr/bin/env python3
"""Validate complete Banshee PAL logs and extract presentation costs."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def combat_profile(log):
    rows = re.findall(r'^COMBAT stage=(\d+) hi=(\d+) lo=(\d+) calls=(\d+) aux=(\d+)$', log, re.M)
    assert [int(row[0]) for row in rows] == list(range(8))
    names = ('opcode', 'do_cycles', 'special', 'hsync', 'fetch', 'copper', 'finish_draw', 'flush')
    stages = {}
    aux = []
    for name, (_, high, low, calls, value) in zip(names, rows):
        stages[name] = dict(ticks=(int(high) << 32) | int(low), calls=int(calls))
        aux.append(int(value))
    elapsed = (aux[0] << 32) | aux[1]
    assert elapsed and all(scope['calls'] for scope in stages.values())
    assert stages['opcode']['calls'] == stages['do_cycles']['calls'] == stages['special']['calls']
    assert stages['finish_draw']['calls'] == stages['flush']['calls'] <= 2000
    assert stages['finish_draw']['ticks'] >= stages['flush']['ticks']
    assert all(idle <= total for idle, total in zip(aux[5:], aux[2:5]))
    hz = int(re.findall(r'^TIMER estimated_hz=(\d+)', log, re.M)[0])
    assert 395000000 <= hz <= 405000000
    seconds = elapsed / hz
    return dict(guest_interval=[4000, 6000], timer_hz=hz, elapsed_ticks=elapsed,
                seconds=round(seconds, 4), guest_fps=round(2000 / seconds, 3),
                flushes_per_second=round(stages['flush']['calls'] / seconds, 3),
                scalar_slots=aux[2:5], idle_slots=aux[5:], scopes=stages)


def parse(log):
    def one(pattern):
        match, = re.findall(pattern, log, re.M)
        return match

    def fields(name):
        return {key: int(value) for key, value in
                re.findall(r'(\w+)=(\d+)(?: |$)', one('^' + name + r' (.*)$'))}

    mode, geometry = one(r'^STARTUP (Window|Fullscreen): (\d+x\d+) ')
    depth = int(one(r'^STARTUP Direct bitmap: (\d+) bits'))
    assert (mode, geometry, depth) in [('Window', '640x480', 32), ('Fullscreen', '320x256', 16),
                                       ('Fullscreen', '320x256', 32)]
    for marker in ('MODEL A1200 RAM EXPANDED FPS MAX ENGINE INTERPRETER020 VIDEO PAL',
                   'STARTUP ARM timer: 400 ticks/us', 'STARTUP Booting A1200',
                   'target_frames=6000 input=2 volatile_write=0', 'STARTUP Sound: Paula',
                   'UAE_MACHINE PASS', 'PLAYER_RC=0', 'owned memory released',
                   'register_mismatches=00000000', 'witness_bad=0', 'fault=0 core1_idle=1'):
        assert marker in log, marker
    live = fields('LIVE')
    draw = fields('DRAW')
    pixels = fields('PIXELS')
    audio = fields('AUDIO_TASK')
    boot = fields('BOOT')
    assert live['direct'] == 1 and not (live['overflow'] or live['failed'] or live['user_exit'])
    assert fields('JIT_PLAYER')['engine'] == 2
    assert fields('JIT_PLAYER')['translated_sites'] == 0
    assert live['frames'] == draw['frames'] == pixels['simd_checks']
    assert draw['frames'] + draw['skipped'] == boot['rendered_frames'] == 6000
    assert fields('AUDIO_PACING')['deferred'] == draw['skipped']
    assert fields('AUDIO_PCM')['rate'] == 22030
    assert audio['queued'] == audio['submitted'] == audio['completed'] > 0
    assert audio['stopped'] == 1 and not (audio['error'] or pixels['simd_errors'])
    blits = [dict(zip(('count','submit_us','wait_us','border_us','total_us'),map(int,row)))
             for row in re.findall(r'^BLIT n=(\d+) submit=(\d+) wait=(\d+) other=(\d+) total=(\d+)$', log, re.M)]
    assert [b['count'] for b in blits] == list(range(500, live['frames'] + 1, 500))
    assert all(b['submit_us'] + b['wait_us'] + b['border_us'] <= b['total_us'] for b in blits)
    checkpoints = [(int(n), int(t)) for n, t in
                   re.findall(r'^PROGRESS frames=(\d+) elapsed_us=(\d+)$', log, re.M)]
    assert [n for n, _ in checkpoints] == list(range(250, live['frames'] + 1, 250))
    (start, t0), (stop, t1) = checkpoints[-2:]
    assert t0 < t1 <= live['elapsed_us']
    state = one(r'^UAE_MACHINE dispatches=(\d+) cycles=(\d+) hash=(\w+) pc=(\w+) frames=6000 ')
    digest = one(r'^([a-f0-9]{32})  RAM:ZZUAE-Boot.rgb565$')
    assert state[2] == 'd5d4eb80' and digest == 'c88d3439c15090b0fffeaf4b74e03fee'
    return dict(mode=mode, geometry=geometry, depth=depth, live=live, boot_us=boot['elapsed_us'], skipped=draw['skipped'], audio=audio,
                simd_errors=pixels['simd_errors'], blit_samples=blits,
                emulated_fps=round(6000000000 / boot['elapsed_us'], 3),
                presented_fps=round(live['frames'] * 1000000 / live['elapsed_us'], 3),
                copy_wait_us_per_frame=round(live['copy_wait_us'] / live['frames'], 2),
                last_complete_interval=dict(start=start, stop=stop, start_us=t0, stop_us=t1,
                                            fps=round((stop - start) * 1000000 / (t1 - t0), 3)),
                dispatches=int(state[0]), cycles=int(state[1]), frame_hash=state[2],
                pc=state[3], rgb565_md5=digest, clean_exit=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    log = args.log.read_text()
    record = parse(log)
    if 'COMBAT stage=' in log:
        record['combat'] = combat_profile(log)
    player = 'ZZUAE-CopperTest' if (args.build / 'ZZUAE-CopperTest').is_file() else 'ZZUAE-JIT'
    for name in ('uae.elf', 'live.o', 'model-platform.o', player):
        record[name + '_sha256'] = hashlib.sha256((args.build / name).read_bytes()).hexdigest()
    print(json.dumps(record, indent=2))
