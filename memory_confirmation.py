import secrets
import time
from memory_capture import is_duplicate

PRIVATE_FOLDERS = {
    "Education", "Finances", "Scheduling",
    "Projects", "Personal", "Research"
}

def initialize_pending(c):
    c.execute("""
        CREATE TABLE IF NOT EXISTS pending_memories (
            id TEXT PRIMARY KEY,
            owner TEXT NOT NULL,
            folder TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            expires INTEGER NOT NULL
        )
    """)

def propose_memory(c, user, candidate):
    if candidate["folder"] not in PRIVATE_FOLDERS:
        raise ValueError("Invalid private folder")

    now = int(time.time())
    c.execute(
        "DELETE FROM pending_memories WHERE expires <= ?",
        (now,)
    )

    proposal_id = secrets.token_hex(16)

    c.execute(
        "INSERT INTO pending_memories VALUES (?, ?, ?, ?, ?, ?)",
        (
            proposal_id, user,
            candidate["folder"],
            candidate["title"],
            candidate["body"],
            now + 600
        )
    )

    return proposal_id

def resolve_memory(c, user, proposal_id, approve):
    # Caller must use a BEGIN IMMEDIATE transaction.
    row = c.execute(
        """SELECT folder, title, body
           FROM pending_memories
           WHERE id=? AND owner=? AND expires>?""",
        (proposal_id, user, int(time.time()))
    ).fetchone()

    if row is None:
        return "not_found"

    c.execute(
        "DELETE FROM pending_memories WHERE id=? AND owner=?",
        (proposal_id, user)
    )

    if not approve:
        return "discarded"

    folder, title, body = row

    if is_duplicate(c, user, body):
        return "duplicate"

    c.execute(
        "INSERT INTO notes VALUES (?, ?, ?, ?, ?)",
        (secrets.token_hex(16), user, folder, title, body)
    )

    return "saved"
