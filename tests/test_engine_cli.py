"""Engine command `cutkit` + `cutkit mcp` (plan § 3.3–3.4): argument parsing, the stepper on a fixture folder walked
step by step, and an MCP tools/list round trip (official SDK when installed, and the built-in server).
No render, no network. Runs with CUTKIT_PRO=none (open core: the engine never imports Studio or pro code)."""
import ast
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from cutkit import cli, commands, workflow  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "video-steps")
LAUNCHER = os.path.join(ROOT, "bin", "cutkit")
TOOLS = {"cutkit_status", "cutkit_start", "cutkit_next", "brief_set", "footage_scan", "style_pick", "style_show", "style_choose",
         "script_approve", "voice_audition", "sample_make", "film_check", "render_start", "job_status", "review_run", "revise_note",
         "rule_add"}                     # plan § 3.4 names


def jread(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def env(home):
    e = dict(os.environ, CUTKIT_HOME=home, CUTKIT_PRO="none")
    e.pop("CUTKIT_MCP_IMPL", None)
    return e


class Parsing(unittest.TestCase):
    def p(self, *argv):
        return cli.parser().parse_args(list(argv))

    def test_verbs(self):
        self.assertEqual(self.p("doctor").cmd, "doctor")
        self.assertTrue(self.p("setup", "--run").run)
        a = self.p("styles", "pick", "căn", "hộ", "ven", "sông", "--json")
        self.assertEqual((a.action, " ".join(a.rest), a.json), ("pick", "căn hộ ven sông", True))
        self.assertEqual(self.p("styles").action, "list")
        a = self.p("new", "Căn hộ", "--brief", "x", "--duration", "30", "--platform", "tiktok")
        self.assertEqual((a.name, a.duration, a.platform), ("Căn hộ", 30, "tiktok"))
        self.assertEqual(self.p("next", "work/a").work, "work/a")
        self.assertTrue(self.p("check", "a", "--review").review)
        a = self.p("render", "a", "--quality", "draft", "--check-only")
        self.assertEqual((a.quality, a.check_only, a.wait), ("draft", True, False))
        self.assertEqual(self.p("job", "a").cmd, "job")
        self.assertEqual(self.p("status").cmd, "status")
        self.assertEqual(self.p("sample", "a", "--id", "B", "--seconds", "8").seconds, 8.0)
        self.assertEqual(self.p("voices", "a", "--gender", "female").gender, "female")
        self.assertEqual(self.p("revise", "a", "--note", "chữ to hơn", "--at", "3.5").at, "3.5")
        self.assertEqual(self.p("approve", "a").what, "script")
        self.assertEqual(self.p("mcp").cmd, "mcp")

    def test_bad_input_is_refused(self):
        with self.assertRaises(SystemExit):
            self.p("render")
        with self.assertRaises(SystemExit):
            self.p("render", "a", "--quality", "ultra")
        with self.assertRaises(SystemExit):
            self.p("fly")


class Stepper(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="ck-home-")
        self._env = {k: os.environ.get(k) for k in ("CUTKIT_HOME", "CUTKIT_PRO", "ELEVENLABS_API_KEY")}
        os.environ.update(CUTKIT_HOME=self.home, CUTKIT_PRO="none", ELEVENLABS_API_KEY="test-key")
        self.w = os.path.join(self.home, "work", "can-ho-mau")
        shutil.copytree(FIXTURE, self.w)

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.home, ignore_errors=True)

    def put(self, rel, data):
        p = os.path.join(self.w, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False))
        t = time.time() + len(os.listdir(self.w))         # strictly increasing mtimes without sleeping
        os.utime(p, (t, t))
        return p

    def state(self):
        return workflow.next_step("can-ho-mau")       # bare slug → $CUTKIT_HOME/work/<slug>

    def test_walk_every_step(self):
        n = self.state()
        self.assertEqual((n["state"], n["who"]), ("describe", "agent"))
        self.assertIn("1 cảnh", n["say"])
        clips = jread(os.path.join(self.w, "ingest", "clips.json"))
        clips["clips"][0]["desc"] = "mặt tiền toà nhà lúc hoàng hôn"
        self.put("ingest/clips.json", clips)
        n = self.state()
        self.assertEqual((n["state"], n["who"]), ("style", "user"))
        self.assertEqual([d.get("tool") for d in n["do"]], ["style_pick", "style_choose"])
        self.assertIn("LOOK-01", n["rules"])
        self.assertIn("ven sông", n["do"][0]["args"]["brief"])        # the brief is passed on to the style pick
        self.assertTrue(commands.styles("choose", work=self.w, id="gon")["ok"])
        self.assertFalse(commands.styles("choose", work=self.w, id="khong-co")["ok"])
        self.assertEqual(self.state()["state"], "script")
        self.put("script.txt", "Chiều nay mình dẫn bạn xem căn hộ hai phòng ngủ nhìn thẳng ra sông.\n")
        n = self.state()
        self.assertEqual((n["state"], n["who"]), ("approve_script", "user"))
        self.assertTrue(n["ask"] and n["ask"][0]["options"])
        self.assertTrue(commands.approve(self.w, "script")["ok"])
        self.assertEqual(self.state()["state"], "voice_pick")
        self.put("script.txt", "Chiều nay mình dẫn bạn xem căn hộ hai phòng ngủ.\n")        # edited after approval → approve again
        self.assertEqual(self.state()["state"], "approve_script")
        commands.approve(self.w, "script")
        ch = jread(os.path.join(self.w, "choices.json"))
        self.put("choices.json", dict(ch, voice="tung-dang"))
        self.assertEqual(self.state()["state"], "voice")
        self.put("voice/manifest.json", {"mode": "take", "sections": []})
        self.assertEqual(self.state()["state"], "timing")
        self.put("timeline.json", {"voice": []})
        n = self.state()
        self.assertEqual(n["state"], "film")
        self.assertTrue(n["guide"].endswith(os.path.join("looks", "README.md")))
        self.put("plan.json", {"version": 1, "slug": "can-ho-mau", "template": "look-hf", "film": "film.json"})
        self.assertEqual(self.state()["state"], "film")                # look-hf plan without film.json is not done
        self.put("film.json", {"look": "gon", "scenes": []})
        n = self.state()
        self.assertEqual(n["state"], "render")
        self.assertEqual([d["tool"] for d in n["do"]], ["film_check", "render_start"])
        self.put("render/can-ho-mau.mp4", "x")
        n = self.state()
        self.assertEqual(n["state"], "review")
        self.assertEqual(n["videos"], [os.path.join(self.w, "render", "can-ho-mau.mp4")])
        self.assertTrue(commands.revise(self.w, note="chữ mở đầu to hơn", at="1.5")["ok"])
        n = self.state()
        self.assertEqual(n["state"], "revise")
        self.assertEqual(n["facts"]["openNotes"], 1)
        notes = jread(os.path.join(self.w, "notes.json"))
        self.put("notes.json", [dict(x, done=True) for x in notes])
        self.put("approvals.json", dict(jread(os.path.join(self.w, "approvals.json")),
                                        final={"version": "v1", "by": "người dùng", "at": "2026-11-27T10:00:00"}))
        self.assertEqual(self.state()["state"], "done")
        self.put("film.json", {"look": "gon", "scenes": [{"scene": "mo-anh"}]})        # edited after the render → render again
        self.assertEqual(self.state()["state"], "render")
        self.assertEqual(self.state()["done"][:3], ["footage", "ingest", "describe"])

    def test_footage_ingest_and_brief(self):
        os.remove(os.path.join(self.w, "ingest", "clips.json"))
        n = self.state()
        self.assertEqual((n["state"], n["who"]), ("footage", "user"))
        src = tempfile.mkdtemp(prefix="ck-src-", dir=self.home)
        meta = jread(os.path.join(self.w, "studio.json"))
        self.put("studio.json", dict(meta, footage=src))
        self.assertEqual(self.state()["state"], "ingest")
        self.put("ingest/clips.json", {"clips": [{"id": "c1", "desc": "a"}]})
        os.remove(os.path.join(self.w, "brief.txt"))
        self.assertEqual(self.state()["state"], "brief")
        self.assertTrue(commands.brief(self.w, "Quán cà phê nhỏ đầu ngõ", platform="tiktok")["ok"])
        self.assertEqual(self.state()["state"], "style")

    def test_running_and_failed_work(self):
        self.put("status.json", {"stage": "render", "state": "running", "label": "Đang dựng hình", "percent": 42.0,
                                 "pid": os.getpid(), "updatedAt": "2026-11-27T10:00:00"})
        n = self.state()
        self.assertEqual((n["state"], n["who"]), ("wait", "machine"))
        self.assertIn("42%", n["say"])
        self.put("status.json", {"stage": "render", "state": "failed", "label": "Dựng hình", "error": "thiếu ảnh c01",
                                 "pid": 1, "updatedAt": "2999-01-01T00:00:00"})
        n = self.state()
        self.assertEqual(n["state"], "fix")
        self.assertIn("thiếu ảnh c01", n["say"])

    def test_missing_folder_and_not_yet(self):
        n = workflow.next_step(os.path.join(self.home, "work", "khong-co"))
        self.assertEqual((n["ok"], n["state"]), (False, "missing"))
        r = commands.approve(self.w, "final")
        self.assertTrue(r["notYet"])
        self.assertTrue(r["say"].startswith("Chưa làm được"))

    def test_new_video(self):
        r = commands.new("Căn hộ ven sông – giới thiệu", brief="Căn hộ hai phòng ngủ", platform="tiktok", duration=30)
        self.assertTrue(r["ok"])
        self.assertEqual(os.path.basename(r["work"]), "can-ho-ven-song-gioi-thieu")
        self.assertEqual(jread(os.path.join(r["work"], "brief.json")), {"platform": "tiktok", "duration": 30})
        self.assertEqual(r["next"]["state"], "footage")
        r2 = commands.new("Căn hộ ven sông – giới thiệu")
        self.assertTrue(r2["work"].endswith("-2"))                   # never overwrites an existing video


class CommandLine(unittest.TestCase):
    def test_launcher_json_and_exit_codes(self):
        home = tempfile.mkdtemp(prefix="ck-home-")
        try:
            r = subprocess.run([LAUNCHER, "new", "Thử lệnh", "--brief", "Tiệm bánh mì", "--json"], capture_output=True, text=True,
                               env=env(home), timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(r.stdout)
            self.assertEqual(out["next"]["state"], "footage")
            r = subprocess.run([LAUNCHER, "next", "thu-lenh"], capture_output=True, text=True, env=env(home), timeout=60)
            self.assertIn("[footage]", r.stdout)
            r = subprocess.run([LAUNCHER, "approve", "thu-lenh", "final", "--json"], capture_output=True, text=True, env=env(home), timeout=60)
            self.assertEqual(r.returncode, 3)                         # «not yet» has its own exit code
        finally:
            shutil.rmtree(home, ignore_errors=True)


class Jobs(unittest.TestCase):
    def test_background_job_and_ok_codes(self):
        from cutkit import jobs
        w = tempfile.mkdtemp(prefix="ck-job-")
        try:
            py = commands.kit.python()
            jobs.start(w, "review", [[py, "-I", "-c", "print('đo xong'); raise SystemExit(1)"]], "Duyệt hình", ok_codes=(0, 1))
            for _ in range(100):
                j = jobs.latest(w)
                if j["state"] != "running":
                    break
                time.sleep(0.1)
            self.assertEqual((j["state"], j["exitCode"]), ("done", 1))        # a check that found problems is a result
            self.assertIn("đo xong", "\n".join(j["tail"]))
            jobs.start(w, "ingest", [[py, "-I", "-c", "raise SystemExit(3)"]], "Quét")
            for _ in range(100):
                j = jobs.latest(w)
                if j["state"] != "running":
                    break
                time.sleep(0.1)
            self.assertEqual((j["state"], j["exitCode"]), ("failed", 3))
        finally:
            shutil.rmtree(w, ignore_errors=True)


class OpenCore(unittest.TestCase):
    def test_engine_never_imports_studio_or_pro(self):
        banned = {"studio", "ui", "agent", "trial", "taste", "pro", "critic", "learn_ref", "cutkit_studio"}
        for f in glob.glob(os.path.join(ROOT, "engine", "cutkit", "**", "*.py"), recursive=True):
            tree = ast.parse(open(f, encoding="utf-8").read())
            for node in ast.walk(tree):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                    [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else [])
                for n in names:
                    self.assertNotIn(n.split(".")[0], banned, f"{os.path.basename(f)} imports {n}")
            if os.path.dirname(f) != os.path.join(ROOT, "engine", "cutkit"):
                continue                             # moved steps: import ban only (kbcore still resolves the pro/ knowledge dir)
            docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
                    and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
            for node in ast.walk(tree):          # no path into pro/ in code (docstrings may name the rule)
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                    self.assertFalse(node.value == "pro" or node.value.startswith("pro/"), f"{os.path.basename(f)}: {node.value!r}")


class AppRoot(unittest.TestCase):
    """M2 Nuitka test: one explicit app root and child steps as `cutkit step …` – both block compiling otherwise."""

    def test_only_app_py_looks_at_its_own_file(self):
        for f in glob.glob(os.path.join(ROOT, "engine", "cutkit", "**", "*.py"), recursive=True):
            if os.path.basename(f) == "app.py":
                continue
            tree = ast.parse(open(f, encoding="utf-8").read())
            used = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "__file__"]
            self.assertEqual(used, [], f"{f} uses __file__ – read cutkit.app.ROOT")

    def test_no_child_runs_a_script_file(self):
        for f in glob.glob(os.path.join(ROOT, "engine", "cutkit", "**", "*.py"), recursive=True):
            src = open(f, encoding="utf-8").read()
            self.assertNotRegex(src, r'sys\.executable,\s*"-I",\s*os\.path\.join\(', f)
            self.assertNotRegex(src, r'"scripts",\s*"\w+\.py"', f)

    def test_app_root_comes_from_cutkit_app(self):
        alt = tempfile.mkdtemp(prefix="ck-app-")
        try:
            r = subprocess.run([commands.kit.python(), "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); from cutkit import app; "
                                "from cutkit.core import dvcommon as C; print(app.ROOT); print(C.ROOT)", os.path.join(ROOT, "engine")],
                               capture_output=True, text=True, env=dict(os.environ, CUTKIT_APP=alt), timeout=60)
            self.assertEqual(r.stdout.split(), [alt, alt], r.stderr)
        finally:
            shutil.rmtree(alt, ignore_errors=True)

    def test_step_cmd_is_cutkit_step(self):
        from cutkit import app
        cmd = app.step_cmd("render", "plan.json", "--workers", "2")
        self.assertEqual(cmd[-5:], ["step", "render", "plan.json", "--workers", "2"])
        self.assertEqual(app.cutkit_cmd("x")[:1], [os.environ["CUTKIT_BIN"]] if os.environ.get("CUTKIT_BIN") else [app.python()])
        with self.assertRaises(KeyError):
            app.step_cmd("rm")

    def test_steps_and_old_paths_both_run(self):
        r = subprocess.run([LAUNCHER, "step", "validate", "--help"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("usage: validate.py", r.stdout)
        r = subprocess.run([commands.kit.python(), "-I", os.path.join(ROOT, "scripts", "film_check.py"), "--help"],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)     # shim: the old path still works
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import dvcommon      # noqa: E402 – via the shim: the very same module object as the engine's
        from cutkit.core import dvcommon as real
        self.assertIs(dvcommon, real)


class Mcp(unittest.TestCase):
    def roundtrip(self, impl):
        home = tempfile.mkdtemp(prefix="ck-home-")
        e = env(home)
        if impl:
            e["CUTKIT_MCP_IMPL"] = impl
        p = subprocess.Popen([LAUNCHER, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=e)
        try:
            def ask(i, method, params=None):
                p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}) + "\n")
                p.stdin.flush()
                while True:
                    line = p.stdout.readline()
                    self.assertTrue(line, p.stderr.read() if p.poll() is not None else "server closed")
                    msg = json.loads(line)
                    if msg.get("id") == i:
                        return msg
            init = ask(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}})
            self.assertEqual(init["result"]["serverInfo"]["name"], "cutkit")
            p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
            tools = ask(2, "tools/list")["result"]["tools"]
            self.assertEqual({t["name"] for t in tools}, TOOLS)
            self.assertTrue(all(t["inputSchema"]["type"] == "object" for t in tools))
            res = ask(3, "tools/call", {"name": "cutkit_next", "arguments": {"work": os.path.join(home, "work", "khong-co")}})["result"]
            body = json.loads(res["content"][0]["text"])
            self.assertEqual(body["state"], "missing")
            res = ask(4, "tools/call", {"name": "cutkit_nope", "arguments": {}})["result"]
            self.assertTrue(res["isError"])
        finally:
            p.stdin.close()
            p.wait(timeout=20)
            p.stdout.close()
            p.stderr.close()
            shutil.rmtree(home, ignore_errors=True)

    def test_builtin_server(self):
        self.roundtrip("builtin")

    def test_sdk_server(self):
        if subprocess.run([commands.kit.python(), "-I", "-c", "import mcp.server.lowlevel"], capture_output=True).returncode:
            self.skipTest("official mcp SDK not installed in .venv")
        self.roundtrip(None)


if __name__ == "__main__":
    unittest.main()
