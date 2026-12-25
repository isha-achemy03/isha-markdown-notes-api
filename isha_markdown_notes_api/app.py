import html, json, re, itertools
from http.server import BaseHTTPRequestHandler

def render_markdown(md):
    """Tiny safe markdown subset: headings, bold, italic, code, lists, paragraphs."""
    out=[]; in_list=False
    for line in md.splitlines():
        line=line.rstrip()
        def inline(s):
            s=html.escape(s)
            s=re.sub(r"\*\*(.+?)\*\*",r"<strong>\1</strong>",s)
            s=re.sub(r"\*(.+?)\*",r"<em>\1</em>",s)
            s=re.sub(r"`(.+?)`",r"<code>\1</code>",s)
            return s
        if line.startswith("- "):
            if not in_list: out.append("<ul>"); in_list=True
            out.append(f"<li>{inline(line[2:])}</li>"); continue
        if in_list: out.append("</ul>"); in_list=False
        if line.startswith("## "): out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "): out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.strip(): out.append(f"<p>{inline(line)}</p>")
    if in_list: out.append("</ul>")
    return "\n".join(out)

class NoteStore:
    def __init__(self): self.notes={}; self._ids=itertools.count(1)
    def create(self,title,body):
        nid=str(next(self._ids)); note={"id":nid,"title":title,"body":body}
        self.notes[nid]=note; return note
    def get(self,nid): return self.notes.get(nid)
    def list(self): return list(self.notes.values())
    def update(self,nid,title=None,body=None):
        n=self.notes.get(nid)
        if not n: return None
        if title is not None: n["title"]=title
        if body is not None: n["body"]=body
        return n
    def delete(self,nid): return self.notes.pop(nid,None) is not None
    def search(self,q):
        q=q.lower(); return [n for n in self.notes.values() if q in n["title"].lower() or q in n["body"].lower()]

def make_handler(store):
    class H(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def _send(self,code,obj):
            data=json.dumps(obj).encode()
            self.send_response(code); self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        def _body(self):
            n=int(self.headers.get("Content-Length",0)); return json.loads(self.rfile.read(n) or b"{}")
        def do_GET(self):
            if self.path=="/notes": return self._send(200,store.list())
            m=re.match(r"/notes/(\d+)(/html)?$",self.path)
            if m:
                note=store.get(m.group(1))
                if not note: return self._send(404,{"error":"not found"})
                if m.group(2): return self._send(200,{**note,"html":render_markdown(note["body"])})
                return self._send(200,note)
            return self._send(404,{"error":"not found"})
        def do_POST(self):
            if self.path=="/notes":
                d=self._body()
                if not d.get("title"): return self._send(400,{"error":"title required"})
                return self._send(201,store.create(d["title"],d.get("body","")))
            return self._send(404,{"error":"not found"})
        def do_PUT(self):
            m=re.match(r"/notes/(\d+)$",self.path)
            if m:
                d=self._body(); note=store.update(m.group(1),d.get("title"),d.get("body"))
                return self._send(200,note) if note else self._send(404,{"error":"not found"})
            return self._send(404,{"error":"not found"})
        def do_DELETE(self):
            m=re.match(r"/notes/(\d+)$",self.path)
            if m and store.delete(m.group(1)): return self._send(200,{"deleted":True})
            return self._send(404,{"error":"not found"})
    return H
