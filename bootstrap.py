"""Prepare the public runtime and its four locked dependencies."""
import subprocess
import sys

from protocol import ROOT, RUNTIME

CHECKOUT = ROOT / "deps" / "runtime"


def git(*args):
    return subprocess.check_output(["git", "-C", str(CHECKOUT), *args], text=True, timeout=120).strip()


def verify(path=CHECKOUT):
    if not (path / ".git").is_dir():
        raise RuntimeError("run bootstrap.py first")
    if git("rev-parse", "HEAD") != RUNTIME or git("status", "--porcelain", "--untracked-files=all"):
        raise RuntimeError("runtime must be clean and at the locked revision")


def main():
    if not CHECKOUT.exists():
        CHECKOUT.parent.mkdir(exist_ok=True)
        subprocess.run(["git", "clone", "--quiet", "-c", "core.longpaths=true", "--no-checkout",
                        "https://github.com/Droptops/agent-integrity-runtime.git", str(CHECKOUT)],
                       check=True, timeout=120)
        git("checkout", "--quiet", "--detach", RUNTIME)
    verify()
    subprocess.run([sys.executable, "-B", "-m", "integrity_runtime.sources", "--fetch"],
                   cwd=CHECKOUT, check=True, timeout=750)


if __name__ == "__main__":
    main()
