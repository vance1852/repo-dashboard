from datetime import datetime
from pathlib import Path
import pytest

from logtool.parsers import (
    NginxParser,
    ApacheParser,
    JsonParser,
    RegexParser,
)

DATA_DIR = Path(__file__).parent / "data"


class TestNginxParser:
    def test_parse_nginx_line(self):
        parser = NginxParser()
        line = '192.168.1.1 - - [01/Jan/2024:10:00:00 +0800] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla/5.0"'
        entry = parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "192.168.1.1"
        assert entry.status == 200
        assert entry.path == "/api/users"
        assert entry.method == "GET"
        assert entry.bytes == 1234
        assert entry.timestamp is not None
        assert entry.timestamp.day == 1
        assert entry.timestamp.hour == 10

    def test_parse_nginx_file(self):
        parser = NginxParser()
        entries = parser.parse_file(str(DATA_DIR / "nginx.log"))
        assert len(entries) == 10
        statuses = [e.status for e in entries if e.status is not None]
        assert 200 in statuses
        assert 404 in statuses
        assert 500 in statuses


class TestApacheParser:
    def test_parse_apache_line(self):
        parser = ApacheParser()
        line = '10.0.0.1 - admin [02/Feb/2024:14:00:00 +0800] "GET /index.html HTTP/1.1" 200 5000 "-" "Mozilla/5.0"'
        entry = parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "10.0.0.1"
        assert entry.status == 200
        assert entry.path == "/index.html"
        assert entry.method == "GET"
        assert entry.bytes == 5000

    def test_parse_apache_file(self):
        parser = ApacheParser()
        entries = parser.parse_file(str(DATA_DIR / "apache.log"))
        assert len(entries) == 4


class TestJsonParser:
    def test_parse_json_line(self):
        parser = JsonParser()
        line = '{"timestamp": "2024-01-15T08:00:00", "ip": "172.16.0.1", "status": 200, "path": "/api/users", "method": "GET", "response_time": 0.123, "bytes": 1024}'
        entry = parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "172.16.0.1"
        assert entry.status == 200
        assert entry.path == "/api/users"
        assert entry.method == "GET"
        assert entry.response_time == 0.123
        assert entry.bytes == 1024

    def test_parse_json_file(self):
        parser = JsonParser()
        entries = parser.parse_file(str(DATA_DIR / "json.log"))
        assert len(entries) == 5

    def test_invalid_json(self):
        parser = JsonParser()
        line = "not a json"
        entry = parser.parse_line(line)
        assert entry is None


class TestRegexParser:
    def test_parse_regex_line(self):
        pattern = r'^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (?P<ip>\S+) (?P<status>\d+) (?P<path>\S+) (?P<method>\S+) (?P<response_time>\S+) (?P<bytes>\d+)$'
        parser = RegexParser(pattern)
        line = "2024-03-01 12:00:00 192.168.10.1 200 /home GET 0.150 2048"
        entry = parser.parse_line(line)
        assert entry is not None
        assert entry.ip == "192.168.10.1"
        assert entry.status == 200
        assert entry.path == "/home"
        assert entry.method == "GET"
        assert entry.response_time == 0.150
        assert entry.bytes == 2048

    def test_parse_custom_file(self):
        pattern = r'^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (?P<ip>\S+) (?P<status>\d+) (?P<path>\S+) (?P<method>\S+) (?P<response_time>\S+) (?P<bytes>\d+)$'
        parser = RegexParser(pattern)
        entries = parser.parse_file(str(DATA_DIR / "custom.log"))
        assert len(entries) == 4
