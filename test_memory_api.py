import unittest
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from workspace_app import create_app, set_password, db

class MemoryAPITests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name) / "test.sqlite3")

        set_password(self.path, "Jose", "SyntheticTest123!")
        set_password(self.path, "Joan", "SyntheticTest456!")

        app = create_app(
            path=self.path,
            secure_cookie=False,
            reply=lambda user, messages, context: str(context)
        )

        self.jose = TestClient(app)
        self.joan = TestClient(app)
        self.anonymous = TestClient(app)

        for client, user, password in [
            (self.jose, "Jose", "SyntheticTest123!"),
            (self.joan, "Joan", "SyntheticTest456!")
        ]:
            client.headers["X-VAIT-Workspace"] = "1"
            response = client.post("/api/login", json={
                "profile": user,
                "password": password
            })
            self.assertEqual(response.status_code, 200)

    def propose(self):
        response = self.jose.post("/api/chat", json={
            "message": "Remember that I want to attend Georgia Tech for college."
        })
        self.assertEqual(response.status_code, 200)
        return response.json()["memory_proposal"]["id"]

    def resolve(self, client, pid, approve):
        return client.post(
            f"/api/memory/proposals/{pid}/resolve",
            json={"approve": approve}
        )

    def test_memory_lifecycle(self):
        pid = self.propose()
        self.assertEqual(self.jose.get(
            "/api/notes/Education").json(), [])

        result = self.resolve(self.jose, pid, True)
        self.assertEqual(result.json()["status"], "saved")

        notes = self.jose.get("/api/notes/Education").json()
        self.assertEqual(len(notes), 1)

        response = self.jose.post("/api/chat", json={
            "message": "What is my college goal?"
        })
        self.assertIn("Georgia Tech", response.json()["response"])

    def test_user_isolation(self):
        pid = self.propose()
        self.assertEqual(
            self.resolve(self.joan, pid, True).status_code, 404
        )
        self.assertEqual(
            self.resolve(self.jose, pid, True).json()["status"],
            "saved"
        )
        self.assertEqual(
            self.joan.get("/api/notes/Education").json(), []
        )

    def test_discard(self):
        pid = self.propose()
        self.assertEqual(
            self.resolve(self.jose, pid, False).json()["status"],
            "discarded"
        )
        self.assertEqual(
            self.jose.get("/api/notes/Education").json(), []
        )

    def test_duplicate(self):
        self.resolve(self.jose, self.propose(), True)
        result = self.resolve(self.jose, self.propose(), True)
        self.assertEqual(result.json()["status"], "duplicate")

    def test_security_and_expiration(self):
        pid = self.propose()

        self.anonymous.headers["X-VAIT-Workspace"] = "1"
        self.assertEqual(
            self.resolve(self.anonymous, pid, True).status_code, 401
        )

        self.assertEqual(
            self.resolve(self.jose, pid, "true").status_code, 422
        )

        with db(self.path) as c:
            c.execute(
                "UPDATE pending_memories SET expires=0 WHERE id=?",
                (pid,)
            )

        self.assertEqual(
            self.resolve(self.jose, pid, True).status_code, 404
        )

if __name__ == "__main__":
    unittest.main()
