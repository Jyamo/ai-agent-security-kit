import re

_PUNCTUATION = re.compile(r"([!-/:-@\[-`{-~])")  # all of it in ASCII; Markdown and HTML use nothing else


def as_plain_text(text: str) -> str:
    """Make a Markdown display show exactly these characters: no images, links or HTML. See docs/adr/0012."""
    return _PUNCTUATION.sub(r"\\\1", text)
