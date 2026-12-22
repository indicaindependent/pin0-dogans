import http.client, json, os, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
T = tempfile.mkdtemp(); os.environ["DOGANS_CONF"] = os.path.join(T, "conf")
from pin0_dogans import config, gate as G, todash, web
from pin0_dogans.calla import Calla
from pin0_dogans.sandbox import Refused, Sandbox

class Base(unittest.TestCase):
    def setUp(self):
        self.conf = dict(config.DEFAULTS, sandbox=tempfile.mkdtemp(dir=T))
        self.sb = Sandbox(self.conf["sandbox"]); self.c = Calla(self.sb, self.conf)

class TestSandbox(Base):
    def test_confinement(self):
        for bad in ["../x", "/etc/passwd", "a/../../b"]:
            with self.assertRaises(Refused): self.sb.inside(bad, self.sb.root / "projects")
    def test_names(self):
        for bad in ["", "A", "../x", "a b", "x" * 41]:
            with self.assertRaises(Refused): self.sb.project(bad)
    def test_only_allowed_tools(self):
        with self.assertRaises(Refused): self.sb.run(["bash", "-c", "id"], self.sb.root)
        with self.assertRaises(Refused): self.sb.run(["sh"], self.sb.root)

class TestCalla(Base):
    def test_new_and_write(self):
        self.c.new("site", "static"); self.assertTrue((self.sb.project("site") / "index.html").exists())
        self.c.write_files("site", [{"path": "pages/a.html", "content": "<p>a</p>"}])
        with self.assertRaises(Refused): self.c.write_files("site", [{"path": "../../evil", "content": "x"}])
        with self.assertRaises(Refused): self.c.write_files("site", [{"path": "node_modules/x.js", "content": "x"}])
        with self.assertRaises(Refused): self.c.new("site", "static")
    def test_static_build_is_noop(self):
        self.c.new("s2", "static"); self.assertEqual(self.c.build("s2")[0], 0)

class TestGate(Base):
    def test_tickets(self):
        g = G.Gate(ttl=1); t = g.propose("publish", {"project": "x"}, "model"); self.assertTrue(t["strong"])
        self.assertEqual(g.take(t["id"])["action"], "publish")
        with self.assertRaises(Refused): g.take(t["id"])
        with self.assertRaises(Refused): g.propose("rm -rf", {}, "model")
        t2 = g.propose("build", {}, "operator"); time.sleep(1.1)
        with self.assertRaises(Refused): g.take(t2["id"])
    def test_pass(self):
        h = G.hash_pass("correct horse battery"); self.assertTrue(G.check_pass("correct horse battery", h)); self.assertFalse(G.check_pass("nope", h))

class TestTodash(Base):
    def test_open(self):
        calls = []
        msg = todash.open_console(self.sb, self.conf, "python", which=lambda n: "/usr/bin/xterm" if n == "xterm" else None, popen=lambda a, **k: calls.append((a, k)))
        self.assertIn("python", msg); argv, kw = calls[0]
        self.assertEqual(argv[:2], ["/usr/bin/xterm", "-e"]); self.assertEqual(kw["env"]["DISPLAY"], ":0"); self.assertTrue(argv[2].endswith("venv/bin/python"))
    def test_no_terminal(self):
        with self.assertRaises(Refused): todash.open_console(self.sb, self.conf, "python", which=lambda n: None, popen=None)
    def test_node_needs_install(self):
        with self.assertRaises(Refused): todash.command(self.sb, "node")

class FakeModel(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        out = {"choices": [{"message": {"content": "Here: " + json.dumps({"files": [{"path": "index.html", "content": "<h1>drafted</h1>"}]})}}]}
        b = json.dumps(out).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

class TestWeb(Base):
    def test_flow(self):
        m = ThreadingHTTPServer(("127.0.0.1", 0), FakeModel); threading.Thread(target=m.serve_forever, daemon=True).start()
        self.conf["model_url"] = "http://127.0.0.1:%d/v1/chat/completions" % m.server_port
        config.CONF_DIR.mkdir(parents=True, exist_ok=True); (config.CONF_DIR / "passphrase").write_text(G.hash_pass("a long passphrase"))
        s = ThreadingHTTPServer(("127.0.0.1", 0), web.make_handler(self.conf, self.sb, G.Gate())); threading.Thread(target=s.serve_forever, daemon=True).start()
        host = "127.0.0.1:%d" % s.server_port; ck = {}
        def req(method, path, body=None, origin=True):
            c = http.client.HTTPConnection(host); h = {"Content-Type": "application/json"}
            if origin: h["Origin"] = "http://" + host
            if ck: h["Cookie"] = "calla=" + ck["v"]
            c.request(method, path, json.dumps(body) if body is not None else None, h); r = c.getresponse(); d = r.read()
            sc = r.getheader("Set-Cookie")
            if sc: ck["v"] = sc.split("calla=")[1].split(";")[0]
            return r.status, (json.loads(d) if d[:1] in (b"{", b"[") else d), r.getheader("Content-Security-Policy")
        st, _, csp = req("GET", "/"); self.assertEqual(st, 200); self.assertIn("default-src 'none'", csp)
        self.assertEqual(req("GET", "/api/state")[0], 401)
        self.assertEqual(req("POST", "/api/login", {"p": "wrong"})[0], 401)
        self.assertEqual(req("POST", "/api/login", {"p": "a long passphrase"}, origin=False)[0], 403)
        self.assertEqual(req("POST", "/api/login", {"p": "a long passphrase"})[0], 200)
        st, t, _ = req("POST", "/api/propose", {"action": "new", "args": {"project": "demo", "template": "static"}}); self.assertEqual(st, 200)
        self.assertFalse((self.sb.root / "projects" / "demo").exists())   # nothing ran yet
        st, r, _ = req("POST", "/api/confirm", {"id": t["id"]}); self.assertEqual(st, 200); self.assertIn("created", r["result"])
        st, d, _ = req("POST", "/api/draft", {"project": "demo", "prompt": "a heading"}); self.assertEqual(d["origin"], "model")
        self.assertNotIn("drafted", (self.sb.project("demo") / "index.html").read_text())   # draft wrote nothing
        self.assertTrue(d["strong"])
        st, r, _ = req("POST", "/api/confirm", {"id": d["id"]}); self.assertEqual(st, 403)   # model draft needs the passphrase
        st, d, _ = req("POST", "/api/draft", {"project": "demo", "prompt": "a heading"})
        st, r, _ = req("POST", "/api/confirm", {"id": d["id"], "p": "a long passphrase"}); self.assertIn("wrote 1", r["result"])
        st, t, _ = req("POST", "/api/propose", {"action": "delete", "args": {"project": "demo"}})
        st, r, _ = req("POST", "/api/confirm", {"id": t["id"], "p": "bad"}); self.assertEqual(st, 403); self.assertTrue(self.sb.project("demo").exists())
        st, t, _ = req("POST", "/api/propose", {"action": "delete", "args": {"project": "demo"}})
        st, r, _ = req("POST", "/api/confirm", {"id": t["id"], "p": "a long passphrase"}); self.assertEqual(r["result"], "deleted")
        s.shutdown(); m.shutdown()

class TestRc2(Base):
    def test_strong(self):
        g = G.Gate()
        self.assertTrue(g.propose("build", {"project": "x"}, "operator")["strong"])
        self.assertTrue(g.propose("write_files", {"project": "x", "files": [{"path": "a.html", "content": "x"}]}, "model")["strong"])
        self.assertTrue(g.propose("write_files", {"project": "x", "files": [{"path": "vite.config.js", "content": "x"}]}, "operator")["strong"])
        self.assertTrue(g.propose("write_files", {"project": "x", "files": [{"path": "package.json", "content": "{}"}]}, "operator")["strong"])
        t = g.propose("write_files", {"project": "x", "files": [{"path": "a.html", "content": "hi"}]}, "operator")
        self.assertFalse(t["strong"]); self.assertEqual(t["files"][0]["bytes"], 2); self.assertEqual(len(t["files"][0]["sha256"]), 64)
    def test_serve_refuses_lan_without_tls(self):
        c = dict(self.conf, bind="192.0.2.10", tls_cert=None)
        import unittest.mock as um
        with um.patch.object(web, "unsafe_user", return_value=None):
            with self.assertRaises(SystemExit): web.serve(c)
    def test_symlink_refused(self):
        import functools
        from pin0_dogans import serve as S
        root = Path(tempfile.mkdtemp(dir=T)); (root / "ok.txt").write_text("ok"); os.symlink("/etc/hostname", root / "leak.txt")
        S.H.allow = ("127.0.0.1",); s = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(S.H, directory=str(root)))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        def get(p):
            c = http.client.HTTPConnection("127.0.0.1", s.server_port); c.request("GET", p); r = c.getresponse(); r.read(); return r.status
        self.assertEqual(get("/ok.txt"), 200); self.assertEqual(get("/leak.txt"), 404); s.shutdown()
    def test_listen_addrs(self):
        from pin0_dogans.calla import listen_addrs
        s = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
        self.assertIn("127.0.0.1", listen_addrs(s.server_port)); s.server_close()

if __name__ == "__main__":
    unittest.main()
