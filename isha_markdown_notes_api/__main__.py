from http.server import HTTPServer
from .app import NoteStore, make_handler, render_markdown
if __name__=="__main__":
    store=NoteStore(); store.create("Welcome","# Hello\nThis is **markdown** notes.")
    print(render_markdown(store.get("1")["body"]))
    print("Serving on http://127.0.0.1:8000/notes (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1",8000),make_handler(store)).serve_forever()
