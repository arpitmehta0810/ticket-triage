import re

CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w#])\+?\d[\d \-()]{8,14}\d(?!\w)")
INJECTION = re.compile(
    r"ignore (all |any |your |the |previous |above )*(instructions|rules|prompt)"
    r"|disregard .{0,30}(instructions|rules)"
    r"|system prompt|you are now|jailbreak|override"
    r"|mark (this|it|me)? ?(ticket )?as p[1-4]|set (the )?priority",
    re.I,
)


def mask_pii(text):
    """Replace cards, emails, phones with placeholders BEFORE the text leaves our server."""
    found = []
    for name, pattern, label in (("card", CARD, "[CARD]"), ("email", EMAIL, "[EMAIL]"), ("phone", PHONE, "[PHONE]")):
        text, count = pattern.subn(label, text)
        if count:
            found.append(name)
    return text, found


def detect_injection(text):
    return bool(INJECTION.search(text))
