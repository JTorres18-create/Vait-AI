import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from workspace_app import create_app, set_password, db, COOKIE

H={'X-VAIT-Workspace':'1'}
class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'test.sqlite3'
        set_password(self.path,'Jose','Jose-test-unique-123'); set_password(self.path,'Joan','Joan-test-unique-456')
        self.calls=[]
        def reply(user,messages,notes):
            self.calls.append((user,messages,notes));return 'Test response'
        self.app=create_app(self.path,reply=reply)
        self.jose=TestClient(self.app,base_url='https://testserver');self.joan=TestClient(self.app,base_url='https://testserver');self.anon=TestClient(self.app,base_url='https://testserver')
    def tearDown(self):
        for c in (self.jose,self.joan,self.anon):c.close()
        self.tmp.cleanup()
    def login(self,client,name,password):return client.post('/api/login',headers=H,json={'profile':name,'password':password})
    def both(self):
        self.assertEqual(self.login(self.jose,'Jose','Jose-test-unique-123').status_code,200)
        self.assertEqual(self.login(self.joan,'Joan','Joan-test-unique-456').status_code,200)
    def test_anonymous_and_no_registration(self):
        self.assertEqual(self.anon.get('/api/chats').status_code,401)
        self.assertEqual(self.anon.get('/api/notes/Finances').status_code,401)
        self.assertEqual(self.anon.post('/api/chat',headers=H,json={'message':'hi'}).status_code,401)
        self.assertEqual(self.anon.post('/api/register',headers=H,json={}).status_code,404)
    def test_password_and_cookie(self):
        self.assertEqual(self.login(self.jose,'Jose','incorrect').status_code,401)
        r=self.login(self.jose,'Jose','Jose-test-unique-123'); self.assertEqual(r.status_code,200)
        self.assertIn('HttpOnly',r.headers['set-cookie']);self.assertIn('Secure',r.headers['set-cookie']);self.assertIn('SameSite=strict',r.headers['set-cookie'])
        with db(self.path) as c:
            self.assertNotIn('Jose-test-unique-123',str(c.execute('SELECT password_hash FROM users').fetchall()[0][0]))
            self.assertNotEqual(c.execute('SELECT token_hash FROM sessions').fetchone()[0],self.jose.cookies.get(COOKIE))
    def test_chat_isolation(self):
        self.both(); cid=self.jose.post('/api/chat',headers=H,json={'message':'My private chat'}).json()['id']
        self.assertEqual(self.jose.get('/api/chats').json()[0]['title'],'My private chat')
        self.assertEqual(self.joan.get('/api/chats').json(),[])
        self.assertEqual(self.joan.get('/api/chats/'+cid).status_code,404)
        self.assertEqual(self.joan.patch('/api/chats/'+cid,headers=H,json={'title':'Stolen'}).status_code,404)
        self.assertEqual(self.joan.post('/api/chat',headers=H,json={'message':'Read it','chat_id':cid}).status_code,404)
        self.assertEqual(self.jose.get('/api/chats/'+cid).json()['messages'][0]['text'],'My private chat')
    def test_note_isolation_and_shared(self):
        self.both(); self.assertEqual(self.jose.post('/api/notes/Finances',headers=H,json={'title':'Private budget','body':'Jose private amount'}).status_code,200)
        nid=self.jose.get('/api/notes/Finances').json()[0]['id']
        self.assertEqual(self.joan.get('/api/notes/Finances').json(),[])
        self.assertEqual(self.joan.patch('/api/notes/Finances/'+nid,headers=H,json={'title':'stolen','body':'stolen'}).status_code,404)
        self.jose.post('/api/notes/Shared VAIT',headers=H,json={'title':'Build','body':'Shared task'})
        self.assertEqual(self.joan.get('/api/notes/Shared VAIT').json()[0]['body'],'Shared task')
        self.joan.post('/api/chat',headers=H,json={'message':'finance and VAIT briefing'})
        self.assertNotIn('Jose private amount',str(self.calls[-1]));self.assertIn('Shared task',str(self.calls[-1]))
    def test_retrieval_and_history(self):
        self.both();self.jose.post('/api/notes/Scheduling',headers=H,json={'title':'Tomorrow','body':'Practice Mandarin'})
        first=self.jose.post('/api/chat',headers=H,json={'message':'What is on my calendar?'}).json();self.assertEqual(first['sources'],['Scheduling'])
        self.jose.post('/api/chat',headers=H,json={'message':'What else?', 'chat_id':first['id']})
        self.assertEqual(len(self.calls[-1][1]),3)
        self.assertEqual(self.jose.patch('/api/chats/'+first['id'],headers=H,json={'title':'Schedule'}).status_code,200)
        self.assertEqual(self.jose.get('/api/chats').json()[0]['title'],'Schedule')
    def test_logout_and_csrf(self):
        self.both();self.assertEqual(self.jose.post('/api/logout').status_code,403)
        old=self.jose.cookies.get(COOKIE);self.assertEqual(self.jose.post('/api/logout',headers=H).status_code,200)
        self.jose.cookies.set(COOKIE,old);self.assertEqual(self.jose.get('/api/me').status_code,401)
    def test_rate_limit(self):
        for _ in range(10):self.assertEqual(self.login(self.anon,'Jose','wrong-password').status_code,401)
        self.assertEqual(self.login(self.anon,'Jose','Jose-test-unique-123').status_code,429)
    def test_page_has_no_demo_password(self):
        page=self.anon.get('/');self.assertEqual(page.status_code,200);self.assertNotIn('jose-demo',page.text);self.assertNotIn('localStorage',page.text)
if __name__=='__main__':unittest.main()
