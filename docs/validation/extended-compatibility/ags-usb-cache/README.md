# AGS USB read-cache experiment

A small host cache reduces USB read-service cost, but this test does not show a
repeatable audio or meaningful end-to-end speed improvement. It stays behind
an experimental build flag; the installed player and public 0.6.3 package are
unchanged.

## Measurement

All runs use A600, the 68020 interpreter, 2 MiB Chip + 8 MiB Fast RAM,
3,000 PAL guest frames, Paula at requested 22,050 Hz, a 50 FPS windowed display
cap, scanlines off, joystick off and the same read-only AGS card on USBSD:2.
The ZZ9000 stays at 800 MHz KEEP. Runs were ordered reference, first candidate,
revised candidate, reference to check for order effects.

| Run | Physical reads serving guest requests | Read-service time | Audio gap events | Live run time |
|---|---:|---:|---:|---:|
| Reference | 836 | 1.888 s | 35 | 60.910 s |
| Initial cache | 560 | 1.516 s | 30 | 60.855 s |
| Final cache | 560 | 1.543 s | 27 | 60.874 s |
| Reference repeat | 836 | 1.888 s | 27 | 60.946 s |

The cache serves 276 requests without physical I/O: **33% fewer device reads**
and **18–20% less read-service time** in these runs. It fetches 2,067,456 bytes
instead of 1,800,704, about 15% more data. Initialization/RDB reads are outside
these guest-request counts. Cache-hit lookup time is included in service time.
The run has a native PAL cadence target; it is not an uncapped FPS benchmark.

The final pair records the same 27 gaps. The small total-time differences do
not justify claiming faster gameplay, improved sound or default promotion.
USB servicing consumes only about 1.89 seconds of the reference run; it cannot
explain the entire startup transition. [Earlier audio-phase evidence](../ags-audio-phases/README.md).
No listening approval was collected.

## Correctness and scope

All four runs finish with identical guest CPU summaries (dispatches, cycles,
trace hash, PC and guest frame count), 296,251 non-zero PCM frames and identical
final RGB565 bytes. All 1,323,008 queued stereo PCM frames complete. All runs
record 836 guest reads, zero writes/errors, verified Fast RAM, restored
register/cache witnesses and released allocations.

The first candidate's error path was tightened before the final run. The final
adapter returns a terminal status for device/abort errors, so these do not
start a second blocking read. The normal uninstrumented executable reproduces
the installed build byte for byte; the diagnostic retains its ARM payload.
[Build identities and commands](results.json). Source snapshots identify the
initial candidate separately from the final source in the repository.

## Implementation

`ZZUAE_USB_READ_CACHE` enables four session-local 16 KiB slots in host memory,
with LRU replacement and 2 KiB forward reads for small requests. Larger reads
retain their requested size. Misses fill cache storage directly; the existing
copy to shared DDR consumes it without an additional cache-to-staging copy.
The cache applies only to the physical read-only USB path, not writable images,
PCMCIA or floppy data. It is independent of the ARM translation cache.

Requests are bounded by media size and retain 64-bit offsets. End-of-media
prefetch is shortened. Failed reads publish no cache data and invalidate old
entries. When a speculative read fails without a device/timeout error, the
requested extent may be retried exactly. Device/abort errors return immediately.
The cache resets on each successful USB open. Do not remove, replace or modify
the card from another application during a session; this is not a hot-swap or
cross-application cache-coherency implementation.

`ZZUAE_STORAGE_DIAGNOSTIC` keeps a bounded 2,048-record read trace in host memory
and reports overflow explicitly. Records are printed after disk close, not in
the live audio path. The trace records address, size, start time, elapsed time
and success; it contains no disk-sector contents. Periodic audio diagnostics
remain enabled in both experimental players.

## Tests and reproduction

Native ASan/UBSan checks cover high offsets, media boundaries, byte parity for
5,000 varying requests, LRU replacement, exact retry, partial/failed-read
invalidation, terminal-error refusal and new-session reset. A replay of the
836 physical requests predicts the observed 276 hits/560 reads and matches
all synthetic sector bytes. The bounded trace test verifies capacity and
explicit dropped-record accounting.

```sh
clang -std=c99 -Wall -Wextra -Werror -fsanitize=address,undefined \
  -Iamiga/uae4arm tests/amiga/uae4arm/usb_read_cache.c -o /tmp/uae-cache-test
/tmp/uae-cache-test
clang -std=c99 -Wall -Wextra -Werror -fsanitize=address,undefined \
  -Iamiga/uae4arm tests/amiga/uae4arm/storage_trace.c -o /tmp/uae-trace-test
/tmp/uae-trace-test
python3 scripts/build_audio_diagnostic.py --workspace /path/to/workspace \
  --base /path/to/recorded/model-memory-build --output /path/to/fresh/output \
  --storage-trace --usb-read-cache
```

Omit `--usb-read-cache` for the trace-only control. Use fresh output folders.
Neither flag is enabled in normal builds. Wider media/game tests and audible
acceptance are required before considering production use.
