# packdelta

See what a Modrinth pack update changes on clients and servers.

```sh
packdelta release.mrpack candidate.mrpack --side server
```

Compare each side’s effective file map, including optional vs required policies. Files start with SHA-512 from the index. Global overrides then side-specific overrides take precedence and are streamed into a hash; nothing gets extracted, downloaded or modified. The before/after arrays are `[policy, origin]`.

## Quick start

Python 3.11+ with no runtime dependencies. From this folder, use a virtual environment if installing. The demo creates synthetic inputs in a temporary directory, runs the real CLI and cleans up.

```sh
python demo.py
python packdelta.py --help
python -m pip install .
packdelta --version
```

## Scope and exit codes

Exit 1 for changed files, policies, origins or dependencies, otherwise 0. Only Minecraft format v1 with SHA-512 is supported. Manifest hashes are declarations, not verification of remote content. Paths, not project IDs, identify files, so renamed files appear as remove/add. Case collisions are rejected. Maximum 50,000 members, 1 GiB declared uncompressed total, 16 MiB manifest. Use `--compact` for JSON Lines pipelines. Exit 2 means invalid input or usage. Review filenames or other identifiers before sharing output.

## Why this exists

[Modrinth #7383, August 2026](https://github.com/modrinth/code/issues/7383) and [#4158](https://github.com/modrinth/code/issues/4158) describe local update friction. Complement the launcher with a no-install, per-side change manifest including overrides, using [the .mrpack specification](https://support.modrinth.com/en/articles/8802351-modrinth-modpack-format-mrpack).

## Development

```sh
python -m unittest -v
python demo.py --installed
```

The latter runs the installed command from a clean working directory. CI uses Linux, Windows and macOS. MIT licensed.

