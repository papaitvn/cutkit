"""Real-time status for Cutkit Studio: dvcommon.status + render.py progress parsing (no real render)."""
import json, os, shutil, sys, tempfile, time, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import dvcommon as C   # noqa: E402
import render as R     # noqa: E402


class Status(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="st-")
        C._STATUS_LAST.clear()

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def read(self):
        return json.load(open(os.path.join(self.work, "status.json"), encoding="utf-8"))

    def activity(self):
        p = os.path.join(self.work, "activity.jsonl")
        return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []

    def test_status_file_and_activity_only_on_change(self):
        C.status(self.work, "render", label="Đang dựng hình", percent=12)
        C.status(self.work, "render", label="Đang dựng hình", percent=40.26, frame=100, frames=300)
        C.status(self.work, "render", label="Đang dựng hình", percent=80)
        st = self.read()
        self.assertEqual((st["stage"], st["state"], st["percent"]), ("render", "running", 80.0))
        self.assertEqual(st["pid"], os.getpid())
        self.assertEqual(len(self.activity()), 1)                         # percent ticks do not spam the activity log
        C.status(self.work, "render", "done", label="Đã dựng xong", percent=100, output="/x/out.mp4")
        act = self.activity()
        self.assertEqual(len(act), 2)
        self.assertEqual((act[-1]["state"], act[-1]["output"]), ("done", "/x/out.mp4"))
        self.assertFalse([f for f in os.listdir(self.work) if f.endswith(".tmp")])   # atomic write leaves nothing behind

    def test_progress_is_read_from_the_renderer_output(self):
        script = ("import sys,time,json\n"
                  "print('[INFO] Extracting frames from video 300/300'); sys.stdout.flush()\n"      # must NOT count as progress
                  "print('  ████░░  25%  Starting browsers (0/2 ready)'); sys.stdout.flush()\n"
                  "for code,done,pct in (('compile',None,5),('start_browsers',1,25),('capture',30,32),('capture',150,58),('capture',300,90),('encode',None,97)):\n"
                  "    d={'code':code,'pct':pct}\n"
                  "    if done is not None: d.update(done=done,total=300)\n"
                  "    print('@hf-progress '+json.dumps(d)); sys.stdout.flush(); time.sleep(0.4)\n"
                  "print('a real warning line')\n")
        seen = []
        orig = C.status

        def spy(work, stage, state="running", label=None, percent=None, **kw):
            seen.append((kw.get("step"), percent, kw.get("frame"), label))
            return orig(work, stage, state, label, percent, **kw)
        C.status = spy
        try:
            rc = R.run_with_progress([sys.executable, "-c", script], self.work, self.work, 300, "plan.json", time.time())
        finally:
            C.status = orig
        self.assertEqual(rc, 0)
        pcts = [p for _, p, _, _ in seen if p is not None]
        self.assertEqual(pcts, sorted(pcts))                               # never goes backwards
        self.assertAlmostEqual(max(pcts), 12 + 80 * 0.97, places=1)        # follows the renderer's own percent, 12–92 % band
        self.assertIn(("capture", 12 + 80 * 0.58, 150, "Đang chụp từng khung hình"), [(a, round(b, 1), c, d) for a, b, c, d in seen if b is not None])
        self.assertFalse([x for x in seen if x[2] == 300 and x[0] != "capture"])        # the «300/300» info line was ignored
        steps = [a["text"] for a in self.activity()]
        self.assertIn("Đang chụp từng khung hình", steps)
        self.assertIn("Đang nén video", steps)

    def test_no_machine_progress_means_unknown_not_guessed(self):
        rc = R.run_with_progress([sys.executable, "-c", "print('[3/3] finishing'); print('frames 2688/2688'); print('pass 2/2')"],
                                 self.work, self.work, 300, "plan.json", time.time())
        self.assertEqual(rc, 0)
        self.assertIn(self.read()["percent"], (None, 12.0))               # unknown or the stage start – never a jump to 92 %


class Busy(unittest.TestCase):
    def test_a_shell_that_only_mentions_render_is_not_a_render(self):
        import subprocess
        # a shell whose command line contains the words, sleeping – the old pgrep -f check called this "busy"
        p = subprocess.Popen(["/bin/sh", "-c", "sleep 3; : hyperframes render scripts/render.py remotion render"])
        try:
            time.sleep(0.3)
            self.assertNotIn(p.pid, C.render_busy())
        finally:
            p.kill(); p.wait()

    def test_a_real_render_process_is_seen(self):
        import subprocess
        d = tempfile.mkdtemp(prefix="busy-")
        try:
            f = os.path.join(d, "render.py")
            open(f, "w").write("import time; time.sleep(3)\n")
            p = subprocess.Popen([sys.executable, f, "plan.json"])
            try:
                time.sleep(0.4)
                self.assertIn(p.pid, C.render_busy())
            finally:
                p.kill(); p.wait()
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
