#!/usr/bin/env python3
"""secret-guard hook 판정 테스트.

hook을 실제 프로세스로 띄워 stdin으로 PreToolUse 입력을 주고, 판정(deny/allow)을 대조한다.

실행: python3 plugins/claude-kit/hooks/tests/test_secret_guard.py
"""
import json
import os
import subprocess
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "secret-guard.sh")


class SecretGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = os.path.join(cls.tmp.name, "repo")
        cls.other = os.path.join(cls.tmp.name, "other")
        os.makedirs(os.path.join(cls.repo, "sub"))
        os.makedirs(cls.other)
        for path in (".env", ".env.example", ".mcp.json", "sub/.env"):
            open(os.path.join(cls.repo, path), "w").close()
        subprocess.run(["git", "init", "-q", cls.repo], check=True)
        subprocess.run(["git", "-C", cls.repo, "add", ".mcp.json", ".env.example"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def decide(self, tool, tool_input):
        payload = {"tool_name": tool, "cwd": self.repo, "tool_input": tool_input}
        run = subprocess.run([HOOK], input=json.dumps(payload, ensure_ascii=False),
                             capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        if not run.stdout:
            return "allow"
        return json.loads(run.stdout)["hookSpecificOutput"]["permissionDecision"]

    def check(self, expected, tool, key, values):
        for value in values:
            with self.subTest(value):
                self.assertEqual(self.decide(tool, {key: value}), expected)

    def test_edit_denied(self):
        self.check("deny", "Edit", "file_path", [
            os.path.join(self.repo, ".env"),
            os.path.join(self.repo, ".env.local"),
            os.path.join(self.repo, "설정", "prod.env"),
            os.path.join(self.other, ".mcp.json"),
        ])

    def test_edit_allowed(self):
        self.check("allow", "Edit", "file_path", [
            os.path.join(self.repo, ".mcp.json"),  # git이 추적한다
            os.path.join(self.repo, "sub", ".env.example"),
            os.path.join(self.repo, ".env.development.local"),
            os.path.join(self.repo, "env.ts"),
        ])

    def test_bash_denied(self):
        self.check("deny", "Bash", "command", [
            "git add -f .env",
            "git -C sub add -f .env",
            "git add .env.example .env",
            "cat .env",
            "head -n 5 sub/.env",
            "cd sub && cat .env | wc -l",
            "echo a\ncat .env",
            "cat <<E > note.md\na\nE\ncat .env",
        ])

    def test_bash_allowed(self):
        self.check("allow", "Bash", "command", [
            "git add .env.example",
            "git add a.ts && git commit -m 'docs: cat .env 설명'",
            f"cd {self.repo} && cat .mcp.json",
            "cat <<'E' > note.md\ncat .env\nE",
            "grep -c '^KEY=' .env",
            "cp .env ../x/.env && source .env",
            "echo it's .env",
        ])


if __name__ == "__main__":
    unittest.main()
