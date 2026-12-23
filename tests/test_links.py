"""Run from the repo root: python3 -m unittest discover tests"""
import ssl
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bldg.links import ascii_url, check  # noqa: E402


class Links(unittest.TestCase):
    def test_accents_are_encoded_once(self):
        self.assertEqual(ascii_url("https://es.wikipedia.org/wiki/C\u00f3rdoba"), "https://es.wikipedia.org/wiki/C%C3%B3rdoba")
        self.assertEqual(ascii_url("https://es.wikipedia.org/wiki/C%C3%B3rdoba?a=b&c=d%20e"), "https://es.wikipedia.org/wiki/C%C3%B3rdoba?a=b&c=d%20e")
        self.assertEqual(ascii_url("https://espa\u00f1a.es/a"), "https://xn--espaa-rta.es/a")

    def failing(self, code):
        def fetcher(url):
            error = ssl.SSLCertVerificationError(1, "certificate verify failed")
            error.verify_code = code
            raise urllib.error.URLError(error)
        source = {"id": "s", "url": "https://example.org"}
        check(source, today="2026-01-01", fetcher=fetcher)
        return source["status"]

    def test_incomplete_certificate_needs_a_browser_but_an_expired_one_is_suspect(self):
        self.assertEqual(self.failing(20), "needs_browser")
        self.assertEqual(self.failing(10), "suspect")
