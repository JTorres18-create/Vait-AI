import re

def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))

def categorize(text, keys):
    terms = words(text)
    scores = {
        folder: len(terms & words(keywords))
        for folder, keywords in keys.items()
        if folder != "Shared VAIT"
    }

    best = max(scores.values(), default=0)
    winners = [f for f, s in scores.items() if s == best]

    if best == 0 or len(winners) != 1:
        return "Personal"

    return winners[0]

def extract_memory(message, keys):
    match = re.match(
        r"^(?:please\s+)?remember(?:\s+that\s+|\s*:\s*)(.+)$",
        message.strip(),
        re.IGNORECASE | re.DOTALL
    )

    if not match:
        return None

    body = " ".join(match.group(1).split())

    if not body or len(body) > 3000 or body.endswith("?"):
        return None

    if re.search(
        r"\b(password|api key|private key|secret key|ssn)\b",
        body, re.IGNORECASE
    ):
        return None

    return {
        "folder": categorize(body, keys),
        "title": "Conversation memory",
        "body": body
    }


def normalize_memory(text):
    return " ".join(
        re.findall(r"\w+", text.casefold())
    )


def is_duplicate(c, user, body):
    target = normalize_memory(body)

    rows = c.execute(
        "SELECT body FROM notes WHERE owner=?",
        (user,)
    )

    return any(
        normalize_memory(row[0]) == target
        for row in rows
    )
