# Local LoHiAvanti source inventory and optional private snapshot

Keep the scan, report and any snapshot outside the public repository. The optional snapshot is for local dependency review.

This utility runs locally with Python 3.10 or newer. It reads the source project, reports eligible files and excluded asset sizes, and can create a new local source folder. It makes no network calls, invokes no Git commands, uses no credentials and launches no game, script or generator from the project. It does not upload anything. Run it from the folder containing `stage_lohi.py`.

## Inspect first

The default scan writes a JSON summary to standard output and creates no snapshot.

```sh
python3 -B stage_lohi.py "$HOME/Downloads/LoHiAvanti"
```

Check `review_required`, `dependency_manifests`, `missing_lohi_streets_manifests` and `groups`. The report includes eligible source paths for review findings and files of 5 MiB or more. A flagged credential is described by category and relative file name only. The scanner omits source lines and matching values. Keep the report local.

An exit status of 2 signals a review finding or filesystem issue. A possible credential, non-text input in an eligible path, source file over 32 MiB, malformed project descriptor or missing main module blocks publication of the folder. Missing optional package manifests are listed for follow-up. If a finding needs remediation, use a separate trusted project copy for review. Never paste credentials into a chat or commit them. The pattern checks can miss unusual secrets or flag ordinary code. Review the staged files before any private import.

## Create a fresh folder

Use a local, trusted, unsynced parent directory. The example uses a new child of the home folder outside the active project. The parent must exist. A destination that already exists, even an empty directory, is refused.

```sh
python3 -B stage_lohi.py "$HOME/Downloads/LoHiAvanti" --snapshot "$HOME/LoHiAvanti-source-review"
```

Look for `"mode": "snapshot"` and a successful exit. The utility rechecks file identity, length, timestamps and SHA-256 digests across three passes. It rereads the staged files and uses a single exclusive directory move to publish the result. Detected source changes cancel the attempt. Retry at a quiet editing boundary. There is no lock on the game or filesystem-wide snapshot, so edits made after a file’s final check may be absent. The output is a point-in-time copy and has no automatic synchronization.

## Scope

- The allowlist includes `LoHiAvanti.uproject`, the launcher, project and plugin source, shader text, selected INI configuration, generator scripts and JSON inputs under Tools or Scripts, and common dependency metadata.
- Under Saved, only `Browser/lohi-streets/package.json` and `Browser/lohi-streets/package-lock.json` are eligible. They retain their relative paths. Check that any later Git ignore rules preserve those two paths.
- Excluded material includes saves, browser profiles, local settings, secret files, hidden files, symlinks, multiply linked source files, caches, builds, node_modules, binary plugins, ThirdParty, Review and unrelated root entries. Skipped directory counts refer to pruned entries. The tool does not enumerate the contents of pruned private directories.
- Content and plugin Content files are counted by asset group using logical sizes. Their payloads are never read. Totals include a count of files at least 100 MiB in each group. No game assets, Unreal Engine installation, compiled modules, large binaries or full playable build are included. Keep the original project and source assets intact.

## Validation

```sh
python3 -B test_stage.py -v
```

Eight synthetic tests passed on Linux, including file additions, modification, removal, symlink replacement, late destination creation, asset accounting and redaction. The Mac branch uses the operating system’s exclusive `renamex_np` operation and still needs verification on the target Mac. Unsupported exclusive moves fail closed.
