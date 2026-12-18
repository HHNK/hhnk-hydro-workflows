import json
from pathlib import Path

from hooks.detect_secrets_baseline import baseline_argument, write_baseline_as_on_linux

SECRET = {"type": "Secret Keyword", "hashed_secret": "abc", "is_verified": False}


def _baseline(results: dict) -> dict:
    return {"version": "1.5.0", "results": results}


def test_a_baseline_written_on_windows_is_rewritten_with_forward_slashes_sorted_and_lf(tmp_path: Path) -> None:
    """Backslash paths and CRLF become what a Linux run writes: / paths, sorted by them, LF endings."""
    path = tmp_path / ".secrets.baseline"
    windows = _baseline(
        {
            "src\\pkg_b\\a.py": [{**SECRET, "filename": "src\\pkg_b\\a.py", "line_number": 3}],
            "src\\pkg\\a.py": [{**SECRET, "filename": "src\\pkg\\a.py", "line_number": 7}],
        }
    )
    path.write_bytes((json.dumps(windows, indent=2) + "\n").replace("\n", "\r\n").encode())

    write_baseline_as_on_linux(path)

    linux = _baseline(
        {
            "src/pkg/a.py": [{**SECRET, "filename": "src/pkg/a.py", "line_number": 7}],
            "src/pkg_b/a.py": [{**SECRET, "filename": "src/pkg_b/a.py", "line_number": 3}],
        }
    )
    assert path.read_bytes() == (json.dumps(linux, indent=2) + "\n").encode()


def test_a_baseline_already_as_on_linux_is_left_untouched(tmp_path: Path) -> None:
    """A baseline that needs no change is not written, so the hook leaves no modified file behind."""
    path = tmp_path / ".secrets.baseline"
    path.write_bytes((json.dumps(_baseline({"a.py": [{**SECRET, "filename": "a.py"}]}), indent=2) + "\n").encode())
    before = path.stat().st_mtime_ns

    write_baseline_as_on_linux(path)

    assert path.stat().st_mtime_ns == before


def test_the_baseline_argument_is_read_in_both_forms() -> None:
    assert baseline_argument(["--baseline", "security/.secrets.baseline", "a.py"]) == Path("security/.secrets.baseline")
    assert baseline_argument(["--baseline=b.json", "a.py"]) == Path("b.json")
    assert baseline_argument(["a.py"]) is None


def test_the_baseline_argument_is_read_as_argparse_reads_it() -> None:
    """The last of a repeated flag counts, and an abbreviation names it too."""
    assert baseline_argument(["--baseline", "a.json", "--baseline", "b.json"]) == Path("b.json")
    assert baseline_argument(["--baselin", "c.json"]) == Path("c.json")
