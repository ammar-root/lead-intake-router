"""Lead intake router.

Takes inbound messages (JSON webhook payloads or a JSON file), extracts the
useful fields, classifies each one (sales / support / spam) and writes a
routed result. Classification is rule based by default. If OPENAI_API_KEY is
set, an optional LLM step can replace it (see classify_llm).

Usage:
    python router.py sample_messages.json            # prints routed JSON
    python router.py --serve 8080                    # tiny webhook server
"""
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"\+?\d[\d\s-]{7,14}\d")
RULES = {
    "spam": ["crypto", "winner", "free money", "click here", "seo rank"],
    "support": ["error", "not working", "refund", "broken", "can't login", "problem"],
    "sales": ["price", "quote", "pricing", "buy", "demo", "how much", "proposal"],
}


def extract(msg: dict) -> dict:
    text = f"{msg.get('subject', '')} {msg.get('body', '')}"
    email = msg.get("email") or (EMAIL_RE.search(text).group(0) if EMAIL_RE.search(text) else None)
    phone = PHONE_RE.search(text)
    return {"name": msg.get("name"), "email": email, "phone": phone.group(0) if phone else None, "text": text.strip()}


def classify(text: str) -> str:
    low = text.lower()
    for label in ("spam", "support", "sales"):  # spam first so it never gets routed
        if any(k in low for k in RULES[label]):
            return label
    return "general"


def classify_llm(text: str) -> str:  # optional, not used by tests
    import urllib.request
    body = json.dumps({
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "Classify as sales, support, spam or general. One word.\n" + text}],
    }).encode()
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", body,
                                 {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                                  "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip().lower()


def route(msg: dict) -> dict:
    lead = extract(msg)
    label = classify(lead["text"])
    queue = {"sales": "sales-inbox", "support": "support-inbox", "spam": "discard", "general": "triage"}[label]
    return {**lead, "label": label, "queue": queue, "needs_reply": label in ("sales", "support") and bool(lead["email"])}


def route_all(msgs):
    return [route(m) for m in msgs]


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        out = json.dumps(route(data)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--serve":
        HTTPServer(("127.0.0.1", int(sys.argv[2])), Handler).serve_forever()
    elif len(sys.argv) == 2:
        print(json.dumps(route_all(json.load(open(sys.argv[1]))), indent=2, ensure_ascii=False))
    else:
        print(__doc__)
