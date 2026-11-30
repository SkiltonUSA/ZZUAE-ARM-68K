# ZZUAE 1.0.1 Beta — installation and launch feedback

The launcher now paints its launch panels in a native Intuition window.
The installer saves the application drawer's icon positions, icons-only view
and screen-bounded window size. It supports a user-selected destination name.
Player/core binaries remain the recorded release builds; this is not an
emulation-performance change.

## Checks

- Warnings-as-errors launcher/helper M68k builds and signed AmiPkg extraction/document checks pass.
- Sanitized path tests, physical migration ordering, collision refusal and rollback/retry checks pass.
- Earlier fresh/repeat installation checks established the directory layout; final presentation checks are recorded separately below.
- Startup title, version, artwork and text are visible on the physical Amiga.

![Startup panel](startup.png)

Purpose-specific media icons are built into the drawer helper. On the Amiga,
the common icon writer passes colour/transparent-pixel readback and saved
window geometry checks in a renamed test drawer. The icon library may reorder
the saved palette; validation compares colours rather than palette indices.

The final signed installer is installed in production. Executable and document
hashes match the package, AmiPkg doctor passes, and existing configuration
hashes are preserved. Each installer verifies saved drawer geometry and the
media icons after writing them.

The production drawer was closed and reopened on Workbench. All visible icons
fit its saved window and internal support files are hidden in icons-only view.

![Production Workbench drawer](drawer.png)

Startup and production drawer appearance are physically checked. A separate
in-session loading-panel capture remains pending; the loading and startup
panels use the same native renderer.

## Setup window follow-up

The status/log pane is 132 pixels high on screens at least 640 pixels tall,
with a 44-pixel compact fallback. The bold ZZOverclock heading sits inside
the frame to avoid the clipped frame-caption rendering. The installed
620×571 setup window is visually checked on the 1920×800 Workbench.

![Setup window](setup.png)

A600 boot without the USB HDF passes clean exit, register restoration and
owned-memory release (`loading-exit.log`); storage reports no accesses. The
first loading capture showed an empty panel, so loading appearance is still
not accepted. No new gameplay, audio-listening or performance claim.

The pane-update signed installer completed with RC 0. All 14 checked binaries/
documents match, configuration hashes are preserved, and AmiPkg doctor reports
both packages healthy. The previous installation evidence describes the earlier
presentation build; `verified.json` records the current installer hash.

The two explanatory clock lines have been removed. Refresh and Apply continue
to report status/errors to the top log pane; clock controls and checks are unchanged.

The installed clock wording cleanup passes all 14 recorded file checks, preserved
configuration checks and AmiPkg doctor. The updated setup screenshot shows the
620×547 window with both explanatory lines removed. See `clock-clean-install.log`,
`clock-clean-verification.log` and `clock-clean-verified.json`. This check opens
and closes the launcher only; it is not gameplay or loading-panel acceptance.

The later Launch-button update uses `.context/layout-101-launch-button`.
The 128-pixel red button has centred bold text and retains the existing launch
action. Physical setup screenshot confirms its appearance. Installation, all
14 file/configuration checks and AmiPkg doctor pass; see `launch-button-*.log`
and `launch-button-verified.json`. Players are retained unchanged.
