import argparse
import hashlib
import json
import re
import zipfile


def check(path):
    if (
        not isinstance(path, str)
        or "\\" in path
        or ":" in path
        or any(p in {"", ".", ".."} for p in path.split("/"))
    ):
        raise ValueError("invalid relative pack path")
    return path


def load(path):
    with zipfile.ZipFile(path) as src:
        items = [x for x in src.infolist() if not x.is_dir()]
        if len(items) > 50000 or sum(x.file_size for x in items) > 1024**3:
            raise ValueError("archive exceeds scan budget")
        names = {check(x.filename).casefold() for x in items}
        if len(items) != len(names) or "modrinth.index.json" not in src.namelist():
            raise ValueError("ambiguous archive or missing manifest")
        if src.getinfo("modrinth.index.json").file_size > 16 * 1024**2:
            raise ValueError("manifest exceeds 16 MiB")
        data = json.loads(src.read("modrinth.index.json"))
        if data["formatVersion"] != 1 or data["game"] != "minecraft":
            raise ValueError("expected Minecraft mrpack v1")
        maps = {"client": {}, "server": {}}
        seen = {}
        for file in data["files"]:
            name = check(file["path"])
            sha = file["hashes"]["sha512"].lower()
            if name.casefold() in seen or not re.fullmatch("[0-9a-f]{128}", sha):
                raise ValueError("bad SHA-512 or duplicate manifest path")
            seen[name.casefold()] = name
            for side, files in maps.items():
                policy = file.get("env", {}).get(side, "required")
                if policy not in {"required", "optional", "unsupported"}:
                    raise ValueError("unknown install policy")
                if policy != "unsupported":
                    files[name] = (sha, policy, "manifest")
        for group in ("overrides", "client-overrides", "server-overrides"):
            for item in items:
                if not item.filename.startswith(group + "/"):
                    continue
                name = check(item.filename.split("/", 1)[1])
                if seen.setdefault(name.casefold(), name) != name:
                    raise ValueError("case collision in override")
                with src.open(item) as f:
                    sha = hashlib.file_digest(f, "sha512").hexdigest()
                for side, files in maps.items():
                    if group in {"overrides", side + "-overrides"}:
                        files[name] = (sha, "required", group)
        deps = data["dependencies"]
        if not isinstance(deps, dict) or not all(
            isinstance(v, str) for v in deps.values()
        ):
            raise ValueError("expected dependency versions")
        return maps, deps


def run(args):
    old, deps = load(args.before)
    new, current = load(args.after)
    delta = {
        k: [deps.get(k), current.get(k)]
        for k in sorted(deps.keys() | current.keys())
        if deps.get(k) != current.get(k)
    }
    changes = []
    for side in old:
        if args.side not in ("both", side):
            continue
        for path in sorted(old[side].keys() | new[side].keys()):
            a, b = old[side].get(path), new[side].get(path)
            if a == b:
                continue
            reasons = (
                ["added" if b else "removed"]
                if not (a and b)
                else [
                    k
                    for k, x, y in zip(("content", "policy", "origin"), a, b)
                    if x != y
                ]
            )
            changes.append(
                {
                    "side": side,
                    "path": path,
                    "changes": reasons,
                    "before": a and a[1:],
                    "after": b and b[1:],
                }
            )
    return {"dependencies": delta, "files": changes}, bool(delta or changes)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="See what a Modrinth pack update changes on clients and servers."
    )
    parser.add_argument("--version", action="version", version="packdelta 0.1.0")
    parser.add_argument("--compact", action="store_true", help="emit single-line JSON")
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--side", choices=["client", "server", "both"], default="both")
    args = parser.parse_args(argv)
    try:
        data, flagged = run(args)
        print(json.dumps(data, indent=None if args.compact else 2, allow_nan=False))
        return 1 if flagged else 0
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        OSError,
        OverflowError,
        RecursionError,
        zipfile.BadZipFile,
        RuntimeError,
    ) as exc:
        parser.error(
            str(exc)
            if isinstance(exc, (ValueError, OSError))
            else "invalid input structure: " + type(exc).__name__
        )


if __name__ == "__main__":
    raise SystemExit(main())
