"""Slash commands (/cutkit:setup …): generated files match their sources; Studio-only commands never reach Free."""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import gen_commands  # noqa: E402

FREE = ("setup", "make-video", "styles", "revise", "check")
RELEASE = os.path.join(ROOT, "pro", "tools", "release_free.py")


def _release():
    spec = importlib.util.spec_from_file_location("release_free", RELEASE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Commands(unittest.TestCase):
    def test_generated_files_match_sources(self):
        self.assertEqual(gen_commands.check(ROOT), [], "run: .venv/bin/python -I scripts/gen_commands.py")

    def test_five_free_commands_for_every_agent(self):
        files = gen_commands.outputs(ROOT)
        for n in FREE:
            for p in (f"skills/{n}/SKILL.md", f"agent/codex/cutkit-{n}/SKILL.md",
                      f"agent/codex/cutkit-{n}/agents/openai.yaml", f"agent/antigravity/cutkit-{n}/SKILL.md"):
                self.assertIn(p, files)
        self.assertIn("name: setup\n", files["skills/setup/SKILL.md"])
        self.assertIn("$ARGUMENTS", files["skills/make-video/SKILL.md"])           # Claude Code only
        self.assertNotIn("$ARGUMENTS", files["agent/codex/cutkit-make-video/SKILL.md"])
        self.assertIn("`/cutkit:make-video`", files["skills/styles/SKILL.md"])        # {cmd:…} spelled per agent
        self.assertIn("`$cutkit-make-video`", files["agent/codex/cutkit-styles/SKILL.md"])
        self.assertIn("`/cutkit-make-video`", files["agent/antigravity/cutkit-styles/SKILL.md"])
        self.assertIn("allow_implicit_invocation: false", files["agent/codex/cutkit-check/agents/openai.yaml"])

    def test_bodies_hold_no_argument_placeholders(self):
        for c in gen_commands.sources(ROOT):
            self.assertNotRegex(c["body"], r"\$ARGUMENTS|\$\d", c["src"])

    @unittest.skipIf(os.path.exists(RELEASE), "Cutkit Free only")
    def test_free_has_no_studio_command(self):
        self.assertEqual([c["name"] for c in gen_commands.sources(ROOT) if c["edition"] != "free"], [])
        self.assertFalse(os.path.exists(os.path.join(ROOT, "skills", "studio")))

    @unittest.skipUnless(os.path.exists(RELEASE), "needs Cutkit Pro (pro/tools/release_free.py)")
    def test_free_export_keeps_free_commands_and_drops_studio(self):
        rel = _release()
        studio = gen_commands.studio_outputs(ROOT)
        self.assertIn("skills/studio/SKILL.md", studio)
        for p in studio + ["pro/agent/commands/studio.md"]:
            self.assertTrue(rel.is_private(p), p)
        for p in gen_commands.outputs(ROOT):
            if p not in studio:
                self.assertFalse(rel.is_private(p), p)
        for c in gen_commands.sources(ROOT):
            if c["edition"] == "free":
                self.assertFalse(rel.is_private(c["src"]), c["src"])
        # What the export writes (public files through free_text) is again exactly what the generator makes in Free.
        with tempfile.TemporaryDirectory() as tmp:
            public = [p for p in gen_commands.outputs(ROOT) if not rel.is_private(p)]
            public += [c["src"] for c in gen_commands.sources(ROOT) if not rel.is_private(c["src"])]
            for p in public:
                dst = os.path.join(tmp, p)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                txt = open(os.path.join(ROOT, p), encoding="utf-8").read()
                with open(dst, "w", encoding="utf-8") as f:
                    f.write(rel.free_text(txt) if p.endswith((".md", ".txt")) else txt)
            self.assertEqual(gen_commands.check(tmp), [])
            self.assertEqual(sorted(c["name"] for c in gen_commands.sources(tmp)), sorted(FREE))
            setup = open(os.path.join(tmp, "skills", "setup", "SKILL.md"), encoding="utf-8").read()
            self.assertNotIn("<!-- pro -->", setup)
            self.assertIn(".env.local", setup)                                       # the Free line is revealed
            self.assertNotIn("studio.py", open(os.path.join(tmp, "skills", "revise", "SKILL.md"), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
