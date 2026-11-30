# ZZUAE installation folders

The main drawer contains `ZZUAE` and its Workbench icon, `readme.txt`,
`licence.txt`, and media folders. Keep the whole drawer together.

| Location | Contents |
| --- | --- |
| ROMs | Cartridge ROMs or model system ROMs |
| Games, Programs, Disks, Music, Shared | Media used by the models that support it; existing paths are preserved |
| Artwork, Snapshots | User images and game previews, where supported |
| Support/Config | Library, model presets, audio/controller preferences and installation marker |
| Support/Runtime | Recorded players and their runtime dependencies; Players, Assets, Scanlines and Tools remain grouped beneath it |
| Support/States | Save states and their associated metadata |
| Support/Logs | Session and diagnostic logs |
| Support/Cache | Temporary launch scripts and import data |
| Support/Docs | About, changelog, release identities and feature guides |
| Support/Licenses | Component licences and attribution |
| Support/PackageManager | AmiPkg client, catalogue, receipts and installer tools |
| Support/Backup | Existing local backup files |

Only folders relevant to the application are installed. No game files, disk
images, ROM filenames or external SD/USB directories are renamed. Battery
saves beside cartridge files retain their existing paths.

## Upgrading

Run the installer and choose the existing application drawer. Close the
launcher and any running emulator first. Before moving files, the organiser
checks every destination for conflicts, including files inside a directory that
is about to move. Whole directories move before loose support files, on the same
volume; large disk images are not copied. A failed move rolls back completed moves
and removes empty folders created during that attempt. Unknown user files are left in place for review.

The migration is recorded in `Support/Logs/Layout-v1.log` and only runs once.
Do not move support files manually. The installer preserves configuration and
media, and checks the application's dependencies as before. New installations
use the same layout. `readme.txt` is a byte-for-byte copy of the GitHub README;
credits are in `Support/Docs/about.txt` and the launcher's About page.

The retained players write screen captures to `Support/Runtime/Screenshots`.
HDF and physical USB media paths remain unchanged.

## Workbench presentation

The installer saves an icons-only drawer view and arranges the application,
media, README and licence icons in a grid. Its saved window size fits these
icons and is bounded by the current Workbench screen. Reopen the drawer after
upgrading to use the saved size. Internal folders remain accessible through
Workbench's Show All Files option.

Launch panels paint their title, version and controls directly into an
Intuition window before loading starts. They redraw when exposed and close
when the player reports its display is ready.

Media folders use purpose-specific icons: ROM cartridges, disks, shared files,
artwork, snapshots and music. Each carries the application name. The launcher
keeps its original logo. Directory names and media paths are unchanged.
