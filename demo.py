import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def pack(file, policy="required", config=b"1", path="mods/ocean.jar"):
    data = {
        "formatVersion": 1,
        "game": "minecraft",
        "versionId": "demo",
        "name": "Example",
        "dependencies": {"minecraft": "1.21.1"},
        "files": [
            {
                "path": path,
                "hashes": {"sha512": "a" * 128, "sha1": "b" * 40},
                "fileSize": 100,
                "downloads": ["https://example.org/ocean.jar"],
                "env": {"client": policy, "server": "unsupported"},
            }
        ],
    }
    with zipfile.ZipFile(file, "w") as z:
        z.writestr("modrinth.index.json", json.dumps(data))
        z.writestr("overrides/config/game.cfg", b"0")
        z.writestr("server-overrides/config/game.cfg", config)


def build(root):
    pack(root / "old.mrpack")
    pack(root / "new.mrpack", "optional", b"2")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        build(root)
        cli = (
            ["packdelta"]
            if "--installed" in sys.argv
            else [
                sys.executable,
                str(Path(__file__).with_name("packdelta.py").resolve()),
            ]
        )
        args = ["old.mrpack", "new.mrpack"]
        print("Example: packdelta " + " ".join(args), file=sys.stderr, flush=True)
        result = subprocess.run(
            cli + args, check=False, cwd=root, stdout=subprocess.PIPE, text=True
        )
        if result.returncode != 1:
            raise SystemExit("Unexpected demo exit code: " + str(result.returncode))
        json.loads(result.stdout)
        print(result.stdout, end="")
