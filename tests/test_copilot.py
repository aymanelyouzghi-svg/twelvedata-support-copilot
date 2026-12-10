"""Run with:  python -m unittest discover tests"""
import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "health"))

from copilot.assistant import draft_reply  # noqa: E402
from copilot.diagnostics import diagnose, extract_signals  # noqa: E402
from copilot.kb import KnowledgeBase  # noqa: E402
from copilot.td_client import MockTwelveDataClient  # noqa: E402
import monitor  # noqa: E402


class TestKnowledgeBase(unittest.TestCase):
    def test_loads_all_articles(self):
        self.assertGreaterEqual(len(KnowledgeBase().articles), 9)

    def test_rate_limit_ticket_finds_credits_article(self):
        top = KnowledgeBase().search("429 too many requests", k=1)[0][0]
        self.assertEqual(top.slug, "credits-and-limits")


class TestDiagnostics(unittest.TestCase):
    def test_extracts_codes_symbols_and_bad_interval(self):
        s = extract_signals("Got 404 for TSLAX and EUR/USD with interval=1d via the API")
        self.assertEqual(s.error_codes, [404])
        self.assertIn("EUR/USD", s.symbols)
        self.assertIn("TSLAX", s.symbols)
        self.assertNotIn("API", s.symbols)
        self.assertEqual(s.bad_intervals, {"1d": "1day"})

    def test_mock_live_checks(self):
        r = diagnose("429 errors on AAPL", client=MockTwelveDataClient())
        joined = " ".join(r.findings)
        self.assertIn("8/8", joined)
        self.assertIn("Apple Inc.", joined)

    def test_unknown_symbol_flagged(self):
        r = diagnose("404 for ZZZZ", client=MockTwelveDataClient())
        self.assertTrue(any("no match" in f for f in r.findings))

    def test_500_escalates(self):
        self.assertTrue(diagnose("I get a 500 error").escalate)


class TestAssistant(unittest.TestCase):
    def test_offline_reply_never_asks_for_full_key(self):
        d = draft_reply("401 unauthorized", use_llm=False)
        self.assertIn("remove your API key", d.reply)
        self.assertIn("authentication", d.sources)

    def test_unanswerable_ticket_escalates(self):
        d = draft_reply("qwerty zxcv", use_llm=False)
        self.assertTrue(d.escalate)


class TestHealthMonitor(unittest.TestCase):
    def setUp(self):
        self.accounts = {a.customer_id: a for a in monitor.load(monitor.DEFAULT_CSV)}

    def test_stopped_usage_is_at_risk(self):
        self.assertEqual(self.accounts["C005"].status, "AT RISK")

    def test_stable_account_is_healthy(self):
        self.assertEqual(self.accounts["C006"].status, "HEALTHY")

    def test_rate_limited_growing_account_is_expansion(self):
        self.assertTrue(self.accounts["C004"].expansion)

    def test_webhook_payload_slack_and_discord(self):
        received = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(204)
                self.end_headers()

            def log_message(self, *a):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/hook"
        text = monitor.alert_text(self.accounts["C005"])
        monitor.post_webhook(url, text, "slack")
        monitor.post_webhook(url, text, "discord")
        server.shutdown()
        server.server_close()
        self.assertIn("Delta FX Signals", received[0]["text"])
        self.assertIn("**Delta FX Signals**", received[1]["content"])


if __name__ == "__main__":
    unittest.main()
