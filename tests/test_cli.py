import os
import json
import tempfile
import pytest
from logtool.cli import main


SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_logs")


class TestCLI:
    def test_analyze_nginx(self, capsys):
        filepath = os.path.join(SAMPLE_DIR, "nginx_access.log")
        import sys

        old_argv = sys.argv
        try:
            sys.argv = ["logtool", "analyze", filepath, "--format", "nginx"]
            main()
        finally:
            sys.argv = old_argv
        captured = capsys.readouterr()
        assert "Overview" in captured.out
        assert "Total Requests" in captured.out

    def test_analyze_json_output(self, capsys):
        filepath = os.path.join(SAMPLE_DIR, "nginx_access.log")
        import sys

        old_argv = sys.argv
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            tmpfile = f.name
        try:
            sys.argv = [
                "logtool",
                "analyze",
                filepath,
                "--format",
                "nginx",
                "--output",
                "json",
                "--output-file",
                tmpfile,
            ]
            main()
        finally:
            sys.argv = old_argv
        with open(tmpfile, "r") as f:
            data = json.load(f)
        assert data["total_requests"] == 16
        os.unlink(tmpfile)

    def test_analyze_html_output(self, capsys):
        filepath = os.path.join(SAMPLE_DIR, "apache_access.log")
        import sys

        old_argv = sys.argv
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w") as f:
            tmpfile = f.name
        try:
            sys.argv = [
                "logtool",
                "analyze",
                filepath,
                "--format",
                "apache",
                "--output",
                "html",
                "--output-file",
                tmpfile,
            ]
            main()
        finally:
            sys.argv = old_argv
        with open(tmpfile, "r") as f:
            content = f.read()
        assert "<!DOCTYPE html>" in content
        os.unlink(tmpfile)

    def test_analyze_json_format(self, capsys):
        filepath = os.path.join(SAMPLE_DIR, "json_app.log")
        import sys

        old_argv = sys.argv
        try:
            sys.argv = ["logtool", "analyze", filepath, "--format", "json"]
            main()
        finally:
            sys.argv = old_argv
        captured = capsys.readouterr()
        assert "Overview" in captured.out

    def test_analyze_regex_format(self, capsys):
        filepath = os.path.join(SAMPLE_DIR, "custom.log")
        import sys

        old_argv = sys.argv
        try:
            sys.argv = [
                "logtool",
                "analyze",
                filepath,
                "--format",
                "regex",
                "--regex",
                r"(?P<ip>\S+) \[(?P<time>[^\]]+)\] (?P<method>\S+) (?P<path>\S+) (?P<status>\d+) (?P<size>\d+) (?P<response_time>[\d.]+)",
            ]
            main()
        finally:
            sys.argv = old_argv
        captured = capsys.readouterr()
        assert "Overview" in captured.out

    def test_no_command(self, capsys):
        import sys

        old_argv = sys.argv
        try:
            sys.argv = ["logtool"]
            main()
        finally:
            sys.argv = old_argv
