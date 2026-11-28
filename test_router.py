import json, unittest
from router import route, route_all, classify

class T(unittest.TestCase):
    def test_labels(self):
        out = route_all(json.load(open("sample_messages.json")))
        self.assertEqual([o["label"] for o in out], ["sales", "support", "spam", "general"])
    def test_email_extracted(self):
        self.assertEqual(route({"body": "mail me at a.b@x.org"})["email"], "a.b@x.org")
    def test_spam_never_replied(self):
        self.assertFalse(route({"body": "free money a@b.co"})["needs_reply"])
    def test_phone(self):
        self.assertIn("100", route({"body": "call +20 100 123 4567 error"})["phone"])
    def test_classify_general(self):
        self.assertEqual(classify("nothing here"), "general")

if __name__ == "__main__":
    unittest.main()
