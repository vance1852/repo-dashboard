import os
import pytest
from logtool.parsers.nginx_parser import NginxParser
from logtool.parsers.apache_parser import ApacheParser
from logtool.parsers.json_parser import JsonParser
from logtool.parsers.regex_parser import RegexParser

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_logs")


class TestNginxParser:
    def setup_method(self):
        self.parser = NginxParser()

    def test_parse_valid_line(self):
        line = '192.168.1.1 - - [08/Jan/2024:10:00:01 +0800] "GET /api/users HTTP/1.1" 200 1234 "https://example.com/" "Mozilla/5.0" 0.052'
        entry = self.parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "192.168.1.1"
        assert entry.method == "GET"
        assert entry.path == "/api/users"
        assert entry.status == 200
        assert entry.size == 1234
        assert entry.response_time == 0.052
        assert entry.timestamp is not None

    def test_parse_invalid_line(self):
        line = "this is not a valid nginx log"
        entry = self.parser.parse_line(line)
        assert entry is None

    def test_parse_file(self):
        filepath = os.path.join(SAMPLE_DIR, "nginx_access.log")
        entries = self.parser.parse_file(filepath)
        assert len(entries) == 16
        assert all(e.ip for e in entries)

    def test_parse_status_codes(self):
        filepath = os.path.join(SAMPLE_DIR, "nginx_access.log")
        entries = self.parser.parse_file(filepath)
        statuses = {e.status for e in entries}
        assert 200 in statuses
        assert 401 in statuses
        assert 500 in statuses
        assert 502 in statuses
        assert 503 in statuses


class TestApacheParser:
    def setup_method(self):
        self.parser = ApacheParser()

    def test_parse_valid_line(self):
        line = '172.16.0.1 - frank [08/Jan/2024:11:00:01 +0800] "GET /index.html HTTP/1.1" 200 2326 "https://example.com/" "Mozilla/5.0"'
        entry = self.parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "172.16.0.1"
        assert entry.method == "GET"
        assert entry.path == "/index.html"
        assert entry.status == 200
        assert entry.size == 2326

    def test_parse_file(self):
        filepath = os.path.join(SAMPLE_DIR, "apache_access.log")
        entries = self.parser.parse_file(filepath)
        assert len(entries) == 10
        statuses = {e.status for e in entries}
        assert 200 in statuses
        assert 404 in statuses
        assert 301 in statuses
        assert 500 in statuses


class TestJsonParser:
    def setup_method(self):
        self.parser = JsonParser()

    def test_parse_valid_line(self):
        line = '{"timestamp":"2024-01-08T12:00:01","ip":"10.10.1.1","method":"GET","path":"/api/v2/users","status":200,"size":2048,"response_time":0.045}'
        entry = self.parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "10.10.1.1"
        assert entry.method == "GET"
        assert entry.path == "/api/v2/users"
        assert entry.status == 200
        assert entry.size == 2048
        assert entry.response_time == 0.045
        assert entry.timestamp is not None

    def test_parse_invalid_json(self):
        entry = self.parser.parse_line("not json")
        assert entry is None

    def test_parse_file(self):
        filepath = os.path.join(SAMPLE_DIR, "json_app.log")
        entries = self.parser.parse_file(filepath)
        assert len(entries) == 8

    def test_custom_field_map(self):
        parser = JsonParser(field_map={"timestamp": "ts", "ip": "client_ip"})
        line = '{"ts":"2024-01-08T12:00:01","client_ip":"1.2.3.4","method":"GET","path":"/","status":200,"size":100}'
        entry = parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "1.2.3.4"
        assert entry.timestamp is not None


class TestRegexParser:
    def setup_method(self):
        self.parser = RegexParser(
            r"(?P<ip>\S+) \[(?P<time>[^\]]+)\] (?P<method>\S+) (?P<path>\S+) (?P<status>\d+) (?P<size>\d+) (?P<response_time>[\d.]+)"
        )

    def test_parse_valid_line(self):
        line = "10.0.0.1 [2024-01-08 13:00:01] GET /home 200 4096 0.045"
        entry = self.parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "10.0.0.1"
        assert entry.method == "GET"
        assert entry.path == "/home"
        assert entry.status == 200
        assert entry.size == 4096
        assert entry.response_time == 0.045

    def test_parse_invalid_line(self):
        line = "random text without pattern"
        entry = self.parser.parse_line(line)
        assert entry is None

    def test_parse_file(self):
        filepath = os.path.join(SAMPLE_DIR, "custom.log")
        entries = self.parser.parse_file(filepath)
        assert len(entries) == 8

    def test_invalid_regex(self):
        with pytest.raises(ValueError, match="Invalid regex"):
            RegexParser("[invalid")
