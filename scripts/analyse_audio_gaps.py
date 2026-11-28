#!/usr/bin/env python3
"""Validate gap traces and separate silent buffers from nonzero PCM neighbours."""
import argparse
import json
from pathlib import Path
import re


def fields(line):
    return {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', line)}


def analyse(text):
    def one(prefix):
        rows = [fields(line) for line in text.splitlines() if line.startswith(prefix)]
        if len(rows) != 1:
            raise ValueError('Expected exactly one ' + prefix)
        return rows[0]

    task = one('AUDIO_TASK ')
    summary = one('AUDIO_GAP_SUMMARY ')
    pcm = one('AUDIO_PCM ')
    events = [fields(line) for line in text.splitlines() if line.startswith('AUDIO_GAP ')]
    names = ('silent', 'signal_to_silent', 'silent_to_signal', 'signal')
    if summary['dropped'] or summary['recorded'] != len(events):
        raise ValueError('Incomplete gap trace')
    counts = dict.fromkeys(names, 0)
    normal = dict.fromkeys(names, 0)
    forced = closing = previous = 0
    for event in events:
        frame, flags = event['frame'], event['flags']
        if frame < previous or frame >= summary['frames'] or flags & ~15:
            raise ValueError('Invalid gap event')
        previous = frame
        name = names[flags & 3]
        counts[name] += 1
        forced += bool(flags & 4)
        closing += bool(flags & 8)
        if not flags & 12:
            normal[name] += 1
    if any(counts[name] != summary[name] for name in names):
        raise ValueError('Gap classes disagree with events')
    if (len(events) != task['gaps'] or forced != summary['forced'] or
            closing != summary['closing'] or summary['frames'] != task['submitted']):
        raise ValueError('Gap trace disagrees with audio accounting')
    return {
        'summary': summary,
        'normal_submission_classes': normal,
        'nonzero_neighbour_events': [e for e in events if e['flags'] & 3],
        'audio': task,
        'pcm': pcm,
        'scope': 'Adjacent delivered buffers, not audible gap duration. Frame positions '
                 'are cumulative submitted PCM, not wall-clock time. Forced/drain '
                 'events remain included in the original total.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    print(json.dumps(analyse(args.log.read_text()), indent=2))
