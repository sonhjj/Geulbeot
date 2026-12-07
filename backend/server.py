"""Geulbeot workspace storage. Run with Python 3."""
import argparse
from contextlib import closing
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sqlite3
from urllib.request import Request, urlopen
from uuid import UUID

DB = Path(__file__).resolve().parent / "data" / "workspaces.sqlite3"
LIMIT = 4 * 1024 * 1024


def connect():
    return sqlite3.connect(DB, timeout=10)


def valid_id(value):
    return isinstance(value, str) and str(UUID(value)) == value.lower()


def valid_workspace(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("draft"), str):
        return False
    chats = doc.get("conversations")
    if not isinstance(chats, list):
        return False
    seen = set()
    for chat in chats:
        if not isinstance(chat, dict) or not valid_id(chat.get("id")):
            return False
        cid = chat["id"].lower()
        if cid in seen or not isinstance(chat.get("exchanges"), list):
            return False
        seen.add(cid)
        turns = set()
        for turn in chat["exchanges"]:
            if not isinstance(turn, dict) or not valid_id(turn.get("id")):
                return False
            tid = turn["id"].lower()
            if tid in turns or not all(isinstance(turn.get(k), str) for k in ("prompt", "reply")):
                return False
            turns.add(tid)
    return True


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def respond(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/gemini/chat":
            return self.respond(404, {"error": "unknown_path"})
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, {"error": "expected_json"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= LIMIT:
                return self.respond(413, {"error": "invalid_size"})
            body = json.loads(self.rfile.read(size))
            messages = body["messages"]
            if not isinstance(messages, list) or not messages or not all(
                isinstance(m, dict) and m.get("role") in ("user", "assistant", "system")
                and isinstance(m.get("content"), str) for m in messages
            ):
                raise ValueError()
            tokens = body["maxOutputTokens"]
            if type(tokens) is not int or not 1 <= tokens <= 4096:
                raise ValueError()
            payload = dict(messages=messages, max_tokens=tokens, temperature=body["temperature"])
            if body.get("responseMimeType") == "application/json":
                payload["response_format"] = {"type": "json_object"}
        except (ValueError, KeyError, TypeError):
            return self.respond(400, {"error": "invalid_chat"})
        request = Request("http://127.0.0.1:8081/v1/chat/completions",
                          data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=115) as response:
                choice = json.load(response)["choices"][0]
            text = choice["message"]["content"]
            reason = "MAX_TOKENS" if choice["finish_reason"] == "length" else "STOP"
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            return self.respond(503, {"error": "local_model_unavailable"})
        self.respond(200, {"text": text, "finishReason": reason})

    def workspace(self, write):
        if self.path != "/v1/workspace":
            return self.respond(404, {"error": "unknown_path"})
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return self.respond(401, {"error": "unauthorized"})
        digest = hashlib.sha256(auth[7:].encode()).hexdigest()
        with closing(connect()) as db, db:
            row = db.execute("SELECT revision, document FROM workspace WHERE token=?", (digest,)).fetchone()
            if row is None:
                return self.respond(401, {"error": "unauthorized"})
            if not write:
                return self.respond(200, {"revision": row[0], "workspace": json.loads(row[1])})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length > LIMIT:
                    return self.respond(413, {"error": "workspace_too_large"})
                if length <= 0:
                    raise ValueError()
                payload = json.loads(self.rfile.read(length))
                revision = payload["revision"]
                doc = payload["workspace"]
                if type(revision) is not int or not 0 <= revision < 2**63-1 or not valid_workspace(doc):
                    raise ValueError()
            except (ValueError, TypeError, KeyError, RecursionError):
                return self.respond(400, {"error": "invalid_workspace"})
            updated = db.execute("UPDATE workspace SET revision=revision+1, document=? WHERE token=? AND revision=?",
                                 (json.dumps(doc), digest, revision))
            if not updated.rowcount:
                return self.respond(409, {"error": "revision_changed"})
            db.commit()
            self.respond(200, {"revision": revision + 1})

    def do_GET(self):
        self.workspace(False)

    def do_PUT(self):
        self.workspace(True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["serve", "create-user"])
    args = parser.parse_args()
    os.umask(0o077)
    DB.parent.mkdir(exist_ok=True)
    with closing(connect()) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS workspace(token TEXT PRIMARY KEY, revision INTEGER NOT NULL, document TEXT NOT NULL)")
        if args.action == "create-user":
            token = secrets.token_urlsafe(32)
            db.execute("INSERT INTO workspace VALUES(?, 0, ?)", (hashlib.sha256(token.encode()).hexdigest(),
                       json.dumps({"draft": "", "conversations": []})))
            db.commit()
            print(token)
    if args.action == "serve":
        ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
