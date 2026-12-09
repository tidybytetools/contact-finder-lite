import contextlib, http.server, io, json, os, sys, threading, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import contact_finder_lite as c

PAGES = {
 "/": '<html><title>Acme Tools</title><a href="/contact">Contact us</a><a href="/about">About</a><a href="/private/team">Team</a>'
      '<a href="https://www.linkedin.com/company/acme-tools">in</a><a href="https://twitter.com/share?x=1">share</a>'
      '<img src="logo@2x.png"><p>sales@acme.test</p></html>',
 "/contact": '<a href="mailto:Help@Acme.test?subject=hi">mail</a><a href="tel:+1-512-555-0142">call</a>'
             '<p>jobs [at] acme [dot] test</p><a href="https://instagram.com/acmetools">ig</a>',
 "/about": '<p>Nothing here</p><a href="https://x.com/acmetools">x</a>',
 "/private/team": '<p>secret@acme.test</p>',
 "/robots.txt": "User-agent: *\nDisallow: /private/\n",
}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGES.get(self.path)
        if body is None:
            self.send_response(404); self.end_headers(); return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain" if self.path.endswith(".txt") else "text/html; charset=utf-8")
        self.end_headers(); self.wfile.write(body.encode())
    def log_message(self, *a): pass


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.s.server_port}/"
        c.time.sleep = lambda s: None

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()

    def test_scan(self):
        r = c.scan(self.url, max_pages=4, delay=0.5)
        self.assertEqual(r["emails"], ["help@acme.test", "jobs@acme.test", "sales@acme.test"])
        self.assertEqual(r["phones"], ["+15125550142"])
        self.assertEqual(sorted(r["socials"]), ["instagram", "linkedin", "x"])
        self.assertNotIn("secret@acme.test", r["emails"])  # robots.txt said no
        self.assertEqual(len(r["skipped_by_robots"]), 1)

    def test_page_limit(self):
        r = c.scan(self.url, max_pages=1, delay=0.5)
        self.assertEqual(r["emails"], ["sales@acme.test"])

    def test_cli(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(c.main([self.url, "--json"]), 0)
        self.assertIn("help@acme.test", json.loads(buf.getvalue())["emails"])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(c.main([self.url + "missing"]), 2)
            with self.assertRaises(SystemExit):
                c.main([self.url, "--max-pages", "50"])
            self.assertEqual(c.main(["ftp://x.com"]), 2)

    def test_clean_email(self):
        self.assertIsNone(c.clean_email("icon@2x.png"))
        self.assertIsNone(c.clean_email("a" * 41 + "0@x.com".replace("a", "f")))
        self.assertEqual(c.clean_email("Bob@Site.com."), "bob@site.com")


if __name__ == "__main__":
    unittest.main()
