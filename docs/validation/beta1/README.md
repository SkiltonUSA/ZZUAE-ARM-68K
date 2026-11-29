# ZZUAE 1.0.0 Beta release checks

This is a launcher/package release. Validated emulator players remain byte-for-byte
identical to v0.6.4-beta; their embedded build versions remain intact.
[Exact package identities](../../installer-refresh-inputs.json).
No new core performance, audio listening or game compatibility result is claimed.

## Local checks

- M68k launcher build passes with warnings treated as errors.
- Signed catalogue verification and deliberate tampering rejection pass using the
  native C verifier used by the installer.
- Component hashes, archive extraction/repacking, README/licence/credits and
  installed-entry-point checks pass. Existing install recipes are preserved.
- Retained runtime executables match the previous public release exactly.

## Physical installation

Fresh installation, repeated installation and production upgrade pass on the A4000TX. All selected executable/README hashes match the package; configuration hashes are preserved. Final package changes README documentation only; initial fresh/repeat checks retained; final production reinstall and installed-file hashes verified. The installed MUI launcher opens and closes cleanly; Core1 remains idle.

Existing personal media and saves are retained. Firmware, startup and global AHI
settings are not changed. The separate rollback copy contains previous application
executables, configuration and package receipts.

Known unfinished features remain documented in the main README and roadmap.
