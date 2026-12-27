"""Scan the app with CodeQL and print each finding on one line.

Runs inside the codeql container, from the repo root:
  python3 codeql/scan.py            scan the whole app; exit 1 when anything is found
  python3 codeql/scan.py backend    scan one folder, with the rules for its language
  python3 codeql/scan.py --test     check the rules against their good and bad examples

The full reports are kept in codeql/results/ for the SARIF Viewer in VS Code.
Standard library only.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
# Layer folder -> CodeQL language, and the start of its rule and test folders.
LANGUAGES = {
    # >>> layer:api
    "backend": ("python", "python"),
    # <<< layer:api
    # >>> layer:web
    "frontend": ("javascript-typescript", "typescript"),
    # <<< layer:web
}


class ScanError(Exception):
    """CodeQL itself failed, so there is no result to trust."""


def codeql(*args: str) -> str:
    """Run one CodeQL command and return its output; raise with it on failure."""
    result = subprocess.run(
        ["codeql", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ScanError(f"codeql {' '.join(args[:2])} failed:\n{result.stdout}")
    return result.stdout


def limits() -> list[str]:
    """How much of the machine CodeQL may use."""
    return ["--threads=4", f"--ram={os.environ.get('CODEQL_RAM_MB', '3000')}"]


def scan(folder: str, work: Path, results: Path) -> dict:
    """Scan one layer and return its SARIF report."""
    language, name = LANGUAGES[folder]
    database, report = str(work / name), results / f"{folder}.sarif"
    codeql(
        "database",
        "create",
        database,
        f"--language={language}",
        "--build-mode=none",
        f"--source-root={REPO / folder}",
        f"--codescanning-config={HERE / 'config.yml'}",
        *limits(),
    )
    codeql(
        "database",
        "analyze",
        database,
        str(HERE / f"{name}-policy" / f"{name}-policy.qls"),
        f"--additional-packs={HERE}",
        "--format=sarif-latest",
        f"--output={report}",
        *limits(),
    )
    return json.loads(report.read_text(encoding="utf-8"))


def findings(report: dict, folder: str) -> list[str]:
    """Every finding as `path:line:column: rule: message`, in file order."""
    found = []
    for run in report["runs"]:
        for result in run.get("results", []):
            place = result["locations"][0]["physicalLocation"]
            region = place.get("region", {})
            path = f"{folder}/{place['artifactLocation']['uri']}"
            message = " ".join(result["message"]["text"].split())
            found.append(
                (path, region.get("startLine", 1), region.get("startColumn", 1))
                + (result["ruleId"], message)
            )
    return [
        f"{path}:{line}:{column}: {rule}: {message}"
        for path, line, column, rule, message in sorted(found)
    ]


def scan_folders(folders: list[str], results: Path) -> int:
    """Scan these folders; 0 when clean, 1 when something was found."""
    unknown = [folder for folder in folders if folder not in LANGUAGES]
    if unknown:
        raise ScanError(
            f"no rules for {', '.join(unknown)}; choose from {', '.join(LANGUAGES)}"
        )
    found = []
    with tempfile.TemporaryDirectory() as work:
        for folder in folders:
            if not (REPO / folder).is_dir():
                raise ScanError(f"{folder}/ is missing, so it was not scanned")
            print(f"codeql: scanning {folder}", flush=True)
            found += findings(scan(folder, Path(work), results), folder)
    if not found:
        print("codeql: no findings")
        return 0
    print("\n".join(found))
    print(
        f"error: codeql found {len(found)} problem(s). Change the code, not the rule."
    )
    return 1


def test_rules() -> int:
    """Run every rule on its examples; 1 when one no longer finds what it should."""
    with tempfile.TemporaryDirectory() as work:
        copy = Path(work) / "codeql"
        # CodeQL writes next to the tests, and the repo is mounted read-only.
        subprocess.run(["cp", "-r", str(HERE), str(copy)], check=True)
        for _, name in LANGUAGES.values():
            print(f"codeql: testing the {name} rules", flush=True)
            tests = str(copy / f"{name}-tests")
            print(codeql("test", "run", tests, f"--additional-packs={copy}", *limits()))
    return 0


def main(argv: list[str]) -> int:
    """Command-line entry point. 2 means that CodeQL failed, not the code."""
    try:
        if argv == ["--test"]:
            return test_rules()
        results = Path(os.environ.get("CODEQL_RESULTS", "/results"))
        return scan_folders(argv or list(LANGUAGES), results)
    except ScanError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
