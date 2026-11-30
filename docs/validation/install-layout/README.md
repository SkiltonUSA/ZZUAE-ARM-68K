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
