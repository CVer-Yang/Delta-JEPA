"""Assemble the LIBERO runtime from the pinned Roll-JEPA revision."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REV = "d28ba84fb8c3b9c050737dea12d4a5d9e40c422e"
URL = "https://github.com/teee000/Roll-JEPA.git"


def git(path, *args):
    subprocess.run(["git", "-C", str(path), "-c", "core.autocrlf=false", *args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="An existing extracted upstream tree")
    parser.add_argument("--out", type=Path, default=ROOT / "runtime")
    args = parser.parse_args()
    dest = args.out.resolve()
    if dest.exists():
        raise SystemExit(f"Choose a fresh output directory. Already exists: {dest}")
    hashes = json.loads((ROOT / "scripts/sources.json").read_text())
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tmp = Path(tmp)
        source = args.source
        if not source:
            source = tmp / "source"
            git(tmp, "init", "-q", "source")
            git(source, "fetch", "--depth=1", URL, REV)
            git(source, "checkout", "-q", "--detach", REV)
        stage = tmp / "assembled"
        stage.mkdir()
        for folder in ["utils", "dataloader", "scripts", "models"]:
            (stage / folder).mkdir()
            for file in (source / folder).glob("*.py"):
                shutil.copyfile(file, stage / folder / file.name)
        for file in ["eval_roll_jepa.py", "eval_parallel_roll_jepa.py", "train_roll_jepa.py"]:
            shutil.copyfile(source / file, stage / file)
        for name, pair in hashes.items():
            data = (stage / name).read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(data).hexdigest() != pair[0]:
                raise SystemExit(f"Upstream version mismatch: {name}. Use {REV}.")
            (stage / name).write_bytes(data)
        git(stage, "init", "-q")
        git(stage, "apply", "--unidiff-zero", "--whitespace=nowarn", str(ROOT / "delta_jepa.patch"))
        shutil.rmtree(stage / ".git")
        for name, pair in hashes.items():
            if hashlib.sha256((stage / name).read_bytes()).hexdigest() != pair[1]:
                raise SystemExit(f"Patch verification failed for {name}")
        for file in ["models/language.py", "models/refiner.py", "scripts/eval_plus.py"]:
            shutil.copyfile(ROOT / file, stage / file)
        shutil.copytree(ROOT / "configs", stage / "configs")
        for file in stage.rglob("*.py"):
            compile(file.read_bytes(), str(file), "exec")
        shutil.copyfile(stage / "train_roll_jepa.py", stage / "train_delta_jepa.py")
        shutil.copyfile(stage / "eval_parallel_roll_jepa.py", stage / "eval_delta_jepa.py")
        stage.rename(dest)
    print(f"Verified runtime ready at {dest}")


if __name__ == "__main__":
    main()
