from test_memory_api import MemoryAPITests
from workspace_app import db

class FinalPrivacyTests(MemoryAPITests):

    def test_pending_privacy(self):
        pid = self.propose()

        mine = self.jose.get("/api/memory/proposals")
        other = self.joan.get("/api/memory/proposals")

        self.assertEqual(mine.status_code, 200)
        self.assertEqual(mine.json()[0]["id"], pid)
        self.assertEqual(other.json(), [])
        self.assertEqual(
            self.anonymous.get("/api/memory/proposals").status_code,
            401
        )

    def test_expired_cleanup(self):
        pid = self.propose()

        with db(self.path) as c:
            c.execute(
                "UPDATE pending_memories SET expires=0 WHERE id=?",
                (pid,)
            )

        self.assertEqual(
            self.jose.get("/api/memory/proposals").json(), []
        )

        with db(self.path) as c:
            count = c.execute(
                "SELECT COUNT(*) FROM pending_memories WHERE id=?",
                (pid,)
            ).fetchone()[0]

        self.assertEqual(count, 0)

if __name__ == "__main__":
    import unittest
    unittest.main()
