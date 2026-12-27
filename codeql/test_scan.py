"""Tests for scan.py: `task codeql:test` runs them inside the container."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import scan


def report(*results: dict) -> dict:
    return {"runs": [{"results": list(results)}]}


def result(rule: str, uri: str, line: int) -> dict:
    place = {"artifactLocation": {"uri": uri}, "region": {"startLine": line}}
    return {
        "ruleId": rule,
        "message": {"text": "Do this\ninstead."},
        "locations": [{"physicalLocation": place}],
    }


class Findings(unittest.TestCase):
    def test_each_finding_is_one_line_in_file_order(self) -> None:
        found = report(result("b", "app/z.py", 9), result("a", "app/z.py", 2))

        self.assertEqual(
            scan.findings(found, "backend"),
            [
                "backend/app/z.py:2:1: a: Do this instead.",
                "backend/app/z.py:9:1: b: Do this instead.",
            ],
        )


class ScanFolders(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        for patch in (
            mock.patch.object(scan, "REPO", self.repo),
            mock.patch.object(scan, "LANGUAGES", {"backend": ("python", "python")}),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def test_fails_when_something_is_found(self) -> None:
        (self.repo / "backend").mkdir()
        for found, code in ((report(result("a", "x.py", 1)), 1), (report(), 0)):
            with mock.patch.object(scan, "scan", return_value=found):
                self.assertEqual(scan.scan_folders(["backend"], self.repo), code)

    def test_a_missing_layer_is_an_error_not_a_pass(self) -> None:
        with self.assertRaises(scan.ScanError):
            scan.scan_folders(["backend"], self.repo)

    def test_a_folder_without_rules_is_an_error_not_a_pass(self) -> None:
        with self.assertRaisesRegex(scan.ScanError, "no rules for db"):
            scan.scan_folders(["db"], self.repo)

    def test_scans_the_folder_it_is_given_or_all_of_them(self) -> None:
        with mock.patch.object(scan, "scan_folders", return_value=0) as scanned:
            scan.main(["backend"])
            scan.main([])
        given = [call.args[0] for call in scanned.call_args_list]
        self.assertEqual(given, [["backend"], ["backend"]])

    def test_a_codeql_failure_is_not_a_clean_result(self) -> None:
        with mock.patch.object(
            scan, "scan_folders", side_effect=scan.ScanError("broken")
        ):
            self.assertEqual(scan.main([]), 2)


if __name__ == "__main__":
    unittest.main()
