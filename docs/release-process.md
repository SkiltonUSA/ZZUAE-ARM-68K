# Release checklist

Before publishing a new release:

1. Increment the normal product version. Match the launcher, AmiPkg catalogue,
   release title/tag and main README; do not add a date to the release version.
2. Add a changelog entry describing new behaviour, fixes, compatibility changes
   and remaining limits. Distinguish newly implemented features from corrections
   to old documentation.
3. Update the main README feature/compatibility tables and download links.
   Link the user guide for each feature that needs setup instructions. Check
   launcher labels and help text against the same behaviour.
4. Record build inputs and SHA-256 hashes in an isolated release directory.
   Preserve installed/tested binaries; never reuse their output directory for
   experimental builds. Identify retained player/core builds explicitly.
5. Run relevant tests; distinguish native, instruction-model and physical tests.
   Do not present source availability or a passing build as hardware validation.
6. Verify dependency checks, signatures, archive contents and README links.
   Publish only after the release notes and main README describe that package.

7. Push the release commit to the default branch and publish a matching
   GitHub release. Confirm that the tag and `main` resolve to that commit.
   A deployment to the Amiga or a push to a presentation branch leaves
   the public README and Releases page unchanged.
8. Check the rendered GitHub README for the current version, launcher
   screenshot and direct download. Compare each uploaded asset's SHA-256
   with the local file. Only then record publication in the handoff.

Historical measurements retain their original build/version labels.

Run `python3 scripts/check_release_docs.py --launcher <release-executable>`
before packaging. Also pass `--installer <release.lha>` to verify the exact installed launcher
path, version, hash, README and absence of duplicate launcher locations.
Signature and extraction validation remain separate required checks.

Every AmiPkg installer and component LHA must include `readme.txt` copied
byte-for-byte from the current main README, `licence.txt` containing the
project licence, and `about.txt` with credits. Retain all component licence
notices. Root component-archive documents stay outside the application
copyTree, so they do not consume installed-file receipt slots. The release
checker verifies these documents against the source repository.

## Organised installation layout

For 1.0.2 Beta, use the signed 1.0.0 Beta LHA as the base. Stage the tested
`ZZUAE` launcher and `ZZUAE-JIT` executable alongside `ZZOrganize` and
`ZZDocIcons` in an isolated output directory. Verify them against the
[production record](production-102.json) before signing. A fresh build of
the launcher and helpers alone cannot reproduce this release.

```sh
python3 scripts/package_layout_release.py --base /path/to/accepted-amipkg.lha \
  --output-dir "$PWD/.context/layout-release" --version 1.0.2 \
  --signing-key /private/release.key --signer /path/to/amipkg-repo-sign \
  --lha /path/to/lha
```

The repacker replaces the 68020 player and records updated and retained hashes in
`Support/Docs/Release-builds.json`. Validate fresh installation, repeat
installation, migration, preserved preferences, player launch/exit and package
receipts on the Amiga. Folder details: [installation layout](installation-layout.md).
