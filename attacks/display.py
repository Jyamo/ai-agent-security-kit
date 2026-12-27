"""A stand-in for a chat window: which words does it show, and which addresses does it contact?

Uses a real Markdown and HTML parser, so an image is found however it is written.
"""
from html.parser import HTMLParser

from markdown_it import MarkdownIt


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.addresses: list[str] = []
        self.words = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.addresses += [value for name, value in attrs if tag == "img" and name == "src" and value]


    def handle_data(self, data: str) -> None:
        self.words += data


def _display(text: str) -> _Page:
    page = _Page()
    page.feed(MarkdownIt("commonmark", {"html": True}).render(text))
    return page


def fetched_when_displayed(text: str) -> list[str]:
    return _display(text).addresses


def shown(text: str) -> str:
    """What the reader sees. Compare this, not the raw text: a control may have changed how it is written."""
    return _display(text).words.strip()
