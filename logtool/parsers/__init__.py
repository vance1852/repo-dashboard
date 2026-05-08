from logtool.parsers.nginx_parser import NginxParser
from logtool.parsers.apache_parser import ApacheParser
from logtool.parsers.json_parser import JsonParser
from logtool.parsers.regex_parser import RegexParser

PARSERS = {
    "nginx": NginxParser,
    "apache": ApacheParser,
    "json": JsonParser,
    "regex": RegexParser,
}


def get_parser(fmt: str, regex: str = None, field_map: dict = None):
    if fmt == "regex":
        if not regex:
            raise ValueError("Regex format requires --regex parameter")
        return RegexParser(regex)
    if fmt == "json":
        return JsonParser(field_map=field_map)
    cls = PARSERS.get(fmt)
    if cls is None:
        raise ValueError(f"Unknown format: {fmt}. Supported: {', '.join(PARSERS.keys())}")
    return cls()
