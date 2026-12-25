import json, threading, unittest, urllib.request
from http.server import HTTPServer
from isha_markdown_notes_api import NoteStore, render_markdown, make_handler
class StoreT(unittest.TestCase):
    def test_crud(self):
        s=NoteStore(); n=s.create("A","body")
        self.assertEqual(s.get(n["id"])["title"],"A")
        s.update(n["id"],title="B"); self.assertEqual(s.get(n["id"])["title"],"B")
        self.assertTrue(s.delete(n["id"])); self.assertIsNone(s.get(n["id"]))
    def test_search(self):
        s=NoteStore(); s.create("Raft notes","consensus"); s.create("Other","x")
        self.assertEqual(len(s.search("raft")),1)
    def test_markdown(self):
        h=render_markdown("# Hi\n**bold** and `code`\n- one\n- two")
        self.assertIn("<h1>Hi</h1>",h); self.assertIn("<strong>bold</strong>",h); self.assertIn("<li>one</li>",h)
    def test_markdown_escapes_html(self):
        self.assertNotIn("<script>",render_markdown("<script>alert(1)</script>"))
class ApiT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store=NoteStore(); cls.srv=HTTPServer(("127.0.0.1",0),make_handler(cls.store))
        cls.port=cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def req(self,method,path,data=None):
        r=urllib.request.Request(f"http://127.0.0.1:{self.port}{path}",method=method,
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(r) as resp: return resp.status,json.loads(resp.read())
    def test_api_flow(self):
        code,note=self.req("POST","/notes",{"title":"T","body":"# Hi"})
        self.assertEqual(code,201)
        code,got=self.req("GET",f"/notes/{note['id']}/html")
        self.assertIn("<h1>Hi</h1>",got["html"])
        code,_=self.req("DELETE",f"/notes/{note['id']}"); self.assertEqual(code,200)
if __name__=="__main__": unittest.main()
