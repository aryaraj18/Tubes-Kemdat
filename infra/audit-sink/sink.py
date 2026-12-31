"""
BAGIAN ANGGOTA 4 -- penampung log audit MinIO (webhook). Menulis tiap kejadian sebagai satu baris JSON
ke /audit/minio_audit.jsonl (siapa mengunduh/mengunggah apa, kapan).
"""
import json, time
from http.server import BaseHTTPRequestHandler, HTTPServer

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        isi = self.rfile.read(n).decode("utf-8", "replace")
        try:
            event = json.loads(isi)
        except ValueError:
            event = isi
        with open("/audit/minio_audit.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"diterima": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "event": event}) + "\n")
        self.send_response(200); self.end_headers()
    def log_message(self, *a): pass

HTTPServer(("0.0.0.0", 8080), H).serve_forever()
