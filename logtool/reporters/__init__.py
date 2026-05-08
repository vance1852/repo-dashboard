from logtool.reporters.terminal_reporter import TerminalReporter
from logtool.reporters.json_reporter import JsonReporter
from logtool.reporters.html_reporter import HtmlReporter

REPORTERS = {
    "terminal": TerminalReporter,
    "json": JsonReporter,
    "html": HtmlReporter,
}


def get_reporter(fmt: str = "terminal"):
    cls = REPORTERS.get(fmt)
    if cls is None:
        raise ValueError(f"Unknown output format: {fmt}. Supported: {', '.join(REPORTERS.keys())}")
    return cls()
