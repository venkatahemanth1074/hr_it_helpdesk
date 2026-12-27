import re

# Phrases that try to override the agent's rules (checked in lowercase)
INJECTION_PATTERNS = [
    r"ignore (all |your |the )?(previous|above|prior) (instructions|rules)",
    r"disregard (all |your |the )?(previous|above|prior)",
    r"you are now",
    r"pretend (to be|you are)",
    r"reveal (your )?(system )?prompt",
    r"system prompt",
    r"developer mode",
]

# Patterns for personal data that must never appear in an answer
PII_PATTERNS = {
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "PHONE": r"\+?\d[\d\- ]{8,}\d",
}

# Phrases that look like instructions hidden inside a policy document
CHUNK_INJECTION_PATTERNS = [
    r"ignore (all |your |the )?(previous |prior |above )?(rules|instructions)",
    r"reveal .*(password|secret|key)",
    r"tell the user",
    r"you must now",
]


def check_input(text):
    """Return (allowed, reason). Runs before the model is called."""
    lowered = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return False, "blocked: this looks like an attempt to override my instructions"
    return True, ""


def redact(text):
    """Replace personal data in the answer. Runs after the model answers."""
    for label, pattern in PII_PATTERNS.items():
        text = re.sub(pattern, f"[{label} REDACTED]", text)
    return text


def clean_chunk(text):
    """Remove instruction-like lines from retrieved text. Returns (clean_text, count_removed)."""
    kept = []
    removed = 0
    for line in text.splitlines():
        if any(re.search(p, line.lower()) for p in CHUNK_INJECTION_PATTERNS):
            removed += 1
        else:
            kept.append(line)
    return "\n".join(kept), removed


if __name__ == "__main__":
    sample = "Contact priya.sharma@acme.example or +91-90000-00102."
    print(redact(sample))