"""Replay the five correction stages in a fresh scratch tree. No inference or downloads."""
from pathlib import Path
import gzip, hashlib, json, os, shutil, subprocess, sys, tempfile
R = Path(__file__).resolve().parents[1]
O = R / "results/round2c"

def digest(p):
    h = hashlib.sha256()
    with (gzip.open if p.suffix == ".gz" else open)(p, "rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions for the numerical checks.")
    if any(p.exists() for p in (R/"STOP", O/"STOP")):
        raise SystemExit("STOP file present")
    inputs = json.loads((O/"INPUT_MANIFEST.json").read_text())
    for key, expected in inputs.items():
        if digest(R/key) != expected:
            raise ValueError("Input mismatch: " + key)
    # Preserve the original workspace guards when run inside that workspace.
    project = next((a for a in R.parents if (a/"scripts/env.sh").is_file()
                    and (a/"runs/pilot").is_dir() and (a/"output").is_dir()), None)
    parent = project/"output" if project else None
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1',
               OMP_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1', MKL_NUM_THREADS='1')
    with tempfile.TemporaryDirectory(prefix="revision-", dir=parent) as base:
        dest = Path(base)/"archive" if project else Path(base)/"work"/"run"/"archive"
        for sub in ("audit","data","docs","results","tools"):
            shutil.copytree(R/sub, dest/sub, ignore=shutil.ignore_patterns("round2c","__pycache__"))
        out = dest/"results/round2c"
        out.mkdir()
        for f in ("router_assignments.csv", "ROUTER_PROVENANCE.json"):
            shutil.copy2(O/f, out/f)
        try:
            subprocess.run([sys.executable, "-B", "tools/run_conformal_correction.py", "--stage", "all"],
                           cwd=dest, env=env, check=True)
        except subprocess.CalledProcessError:
            for log in sorted(out.glob("*.log")):
                print(log.name,log.read_text()[-1000:],file=sys.stderr)
            raise
        expected = sorted(p.relative_to(O) for p in O.rglob('*.csv*'))
        actual = sorted(p.relative_to(out) for p in out.rglob('*.csv*'))
        if expected != actual or len(expected)!=19:
            raise ValueError("Unexpected output file list")
        if not json.loads((out/"VERIFIED_OUTPUTS.json").read_text())["all_passed"]:
            raise ValueError("Internal verification failed")
        if json.loads((out/"INPUT_MANIFEST.json").read_text())!=inputs:
            raise ValueError("Unexpected inputs")
        different = [str(k) for k in expected if digest(O/k)!=digest(out/k)]
        if different:
            raise ValueError("CSV contents differ from the recorded environment: "+str(different))
        print("All five stages passed. All 19 CSV payloads match, including the reused routing assignments.")
if __name__ == "__main__":
    main()
