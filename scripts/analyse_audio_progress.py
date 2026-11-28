#!/usr/bin/env python3
"""Summarize bounded host audio snapshots without inferring audible quality."""
import argparse
import json
from pathlib import Path
import re


def fields(line):
    return {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', line)}


def analyse(text):
    snapshots = []
    progress = None
    final = None
    for line in text.splitlines():
        if line.startswith('PROGRESS '):
            progress = fields(line)
        elif line.startswith('AUDIO_PROGRESS '):
            if progress is None:
                raise ValueError('Audio snapshot has no preceding display timestamp')
            snapshot = {**progress, **fields(line)}
            for key in ('elapsed_us', 'gaps', 'nonzero_frames'):
                if snapshots and snapshot[key] < snapshots[-1][key]:
                    raise ValueError('Audio snapshots are not cumulative: ' + key)
            snapshots.append(snapshot)
            progress = None
        elif line.startswith('AUDIO_TASK '):
            final = fields(line)
    if not snapshots or final is None:
        raise ValueError('Expected periodic diagnostics and final audio counters')
    if final['gaps'] < snapshots[-1]['gaps']:
        raise ValueError('Final gap count precedes the last snapshot')
    first_nonzero = next((s for s in snapshots if s['nonzero_frames']), None)
    intervals = []
    previous = {'elapsed_us': 0, 'gaps': 0, 'nonzero_frames': 0}
    for snapshot in snapshots:
        intervals.append({
            'start_us': previous['elapsed_us'], 'end_us': snapshot['elapsed_us'],
            'gap_events': snapshot['gaps'] - previous['gaps'],
            'nonzero_pcm_frames': snapshot['nonzero_frames'] - previous['nonzero_frames'],
        })
        previous = snapshot
    return {
        'snapshots': snapshots,
        'intervals': intervals,
        'first_nonzero_snapshot_us': first_nonzero['elapsed_us'] if first_nonzero else None,
        'gaps_at_first_nonzero_snapshot': first_nonzero['gaps'] if first_nonzero else None,
        'gaps_after_first_nonzero_snapshot': final['gaps'] - first_nonzero['gaps'] if first_nonzero else None,
        'unsampled_tail_gaps': final['gaps'] - snapshots[-1]['gaps'],
        'final_audio': final,
        'scope': 'Interval totals; neither exact gap timing nor audible-quality acceptance.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    print(json.dumps(analyse(args.log.read_text()), indent=2))
