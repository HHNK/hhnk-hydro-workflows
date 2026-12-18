"""detect-secrets' pre-commit hook, whose baseline reads the same whichever OS updated it.

detect-secrets writes each path with the OS's separator (``convert_local_os_path``) and the file with
``open(..., "w")``, so on Windows a baseline it updates holds ``\\`` paths and CRLF endings: every key then
differs from the baseline a Linux commit writes. This runs its hook, then writes the baseline back as a Linux
run would: ``/`` paths, sorted by them, LF endings.
"""

import argparse
import json
import sys
from pathlib import Path


# detect-secrets' hook returns this when it wrote the baseline, and only then
BASELINE_UPDATED = 3


def baseline_argument(argv: list[str]) -> Path | None:
    """Return the path ``--baseline`` names in the hook's arguments, read as detect-secrets' argparse reads it."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--baseline")
    baseline = parser.parse_known_args(argv)[0].baseline
    return None if baseline is None else Path(baseline)


def write_baseline_as_on_linux(path: Path) -> None:
    """Rewrite the baseline with ``/`` paths, sorted by them, and LF endings; leave it unwritten when it is so."""
    baseline = json.loads(path.read_text(encoding="utf-8"))
    results = {
        name.replace("\\", "/"): [{**secret, "filename": secret["filename"].replace("\\", "/")} for secret in secrets]
        for name, secrets in baseline["results"].items()
    }
    baseline["results"] = dict(sorted(results.items()))
    text = (json.dumps(baseline, indent=2) + "\n").encode()
    if path.read_bytes() != text:
        path.write_bytes(text)


def main(argv: list[str] | None = None) -> int:
    """Run detect-secrets' hook, then rewrite the baseline it may have updated."""
    argv = sys.argv[1:] if argv is None else argv
    # Imported here: the tests of the two functions above run without detect-secrets.
    from detect_secrets.pre_commit_hook import main as detect_secrets_hook

    status = detect_secrets_hook(argv)
    baseline = baseline_argument(argv)
    if status == BASELINE_UPDATED and baseline is not None:
        write_baseline_as_on_linux(baseline)
    return status


if __name__ == "__main__":
    sys.exit(main())
