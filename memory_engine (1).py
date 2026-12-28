"""VAIT V1: rank authorized notes without changing the database."""
import re

STOP = set("a an the i me my you your is are was were be do does did can could would should what which who when where why how it of to for in on and or about tell please".split())


def words(text):
    return set(re.findall(r"\w+", text.lower())) - STOP


def retrieve_notes(c, user, question, folders, keys):
    query = words(question)
    broad = bool(query & {"briefing", "recap", "overview"})
    ranked = []
    for folder in folders:
        owner = "shared" if folder == "Shared VAIT" else user
        folder_hit = bool(query & words(keys.get(folder, "")))
        rows = c.execute(
            "SELECT rowid, title, body FROM notes WHERE owner=? AND folder=?",
            (owner, folder),
        )
        for rowid, title, body in rows:
            score = (5 * len(query & words(title))
                     + 2 * len(query & words(body))
                     + int(folder_hit))
            if score or broad:
                ranked.append((score, rowid, folder, title, body))

    ranked.sort(key=lambda r: (r[0], r[1]), reverse=True)
    result, size = [], 0
    for _, _, folder, title, body in ranked:
        entry = f"{folder}: {title} - {body}"[:1000]
        if size + len(entry) > 6000:
            break
        result.append((folder, entry))
        size += len(entry)
    return result
