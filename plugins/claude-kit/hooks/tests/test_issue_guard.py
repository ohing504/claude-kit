#!/usr/bin/env python3
"""issue-guard hook 판정 테스트.

hook을 실제 프로세스로 띄워 stdin으로 PreToolUse 입력을 주고, 판정(deny/allow)을
대조한다. 구현 언어가 바뀌어도 이 파일은 그대로 쓴다.

실행: python3 plugins/claude-kit/hooks/tests/test_issue_guard.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "issue-guard.sh")

WHY = "## 왜\n이유\n\n"
PARLEY = "## 착수 전 합의할 것\n- 무엇을 정할지\n\n"


def body(total, *blocks):
    """블록을 앞에 두고 전체가 정확히 total자가 되게 채운다."""
    head = "".join(blocks)
    return head + "가" * (total - len(head))


LONG = body(1700, WHY)                  # 기본 상한 1,600자 초과
SHORT = body(300, WHY)
MID = body(1500, WHY)                   # 옛 상한 초과, 새 상한 이하
PARLEYED = body(1850, WHY, PARLEY)      # `## 착수 전 합의할 것`이 있어 1,900자까지 허용
UNPARLEYED = body(1850, WHY)            # 같은 길이인데 그 블록이 없다
NO_WHY = "가" * 300                     # `## 왜`가 없다


class GuardCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.files = {}
        for name, text in (("long", LONG), ("short", SHORT), ("mid", MID),
                           ("parleyed", PARLEYED), ("unparleyed", UNPARLEYED),
                           ("no_why", NO_WHY)):
            path = os.path.join(cls.tmp.name, f"{name}.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            cls.files[name] = path
        cls.long_file = cls.files["long"]
        cls.short_file = cls.files["short"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_hook(self, command, transcript=None, cwd=None):
        payload = {"tool_input": {"command": command}}
        if transcript:
            payload["transcript_path"] = transcript
        if cwd:
            payload["cwd"] = cwd
        proc = subprocess.run(
            [shutil.which("bash"), HOOK],  # Windows는 이름만 주면 WSL의 bash를 띄운다
            input=json.dumps(payload),
            capture_output=True, encoding="utf-8", check=False,
        )
        self.assertEqual(proc.returncode, 0, f"hook 비정상 종료: {proc.stderr}")
        return json.loads(proc.stdout) if proc.stdout.strip() else {}

    def verdict(self, command, transcript=None, cwd=None):
        """hook을 실행해 'deny' 또는 'allow'를 돌려준다."""
        out = self.run_hook(command, transcript, cwd)
        return out.get("hookSpecificOutput", {}).get("permissionDecision", "allow")

    def system_message(self, command, transcript=None, cwd=None):
        return self.run_hook(command, transcript, cwd).get("systemMessage")

    def write_transcript(self, *user_messages):
        path = os.path.join(self.tmp.name, "transcript.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            for m in user_messages:
                f.write(json.dumps({"type": "user", "message": {"content": m}}) + "\n")
        return path


class MentionIsNotInvocation(GuardCase):
    """명령을 실행하지 않고 문자열로 언급만 하는 경우는 판정 대상이 아니다."""

    def test_commit_message_mentions_flags(self):
        cmd = ("git commit -m \"$(cat <<'MSGEOF'\n"
               "fix: 본문 길이 가드 확장\n\n"
               "- gh issue edit --body-file 로 상한을 우회할 수 있었다\n"
               "- --body-file - 는 검사 불가라 차단\n"
               "MSGEOF\n)\"")
        self.assertEqual(self.verdict(cmd), "allow")

    def test_mention_at_line_start(self):
        cmd = ("git commit -m \"$(cat <<'MSGEOF'\n"
               f"gh issue create --body-file {self.long_file} 형태를 막는다\n"
               "MSGEOF\n)\"")
        self.assertEqual(self.verdict(cmd), "allow")

    def test_mention_inside_quotes_same_line(self):
        self.assertEqual(
            self.verdict(f"echo 'run gh issue create --body-file {self.long_file}'"),
            "allow")

    def test_grep_for_the_hook(self):
        self.assertEqual(self.verdict("grep -rn 'gh issue create' plugins/"), "allow")

    def test_commit_message_mentions_gh_api(self):
        self.assertEqual(self.verdict("git commit -m 'fix: gh api 우회 경로 차단'"),
                         "allow")

    def test_body_containing_eof_does_not_close_the_heredoc(self):
        """닫는 태그는 여는 줄에서 읽는다. 아무 `EOF`로 닫으면 본문 뒤쪽이
        실행부로 새어 나와 언급이 호출로 읽힌다."""
        cmd = ("git commit -m \"$(cat <<'MSGEOF'\n"
               "fix: heredoc 처리\n"
               "EOF\n"
               f"gh issue create -F {self.long_file}\n"
               "MSGEOF\n)\"")
        self.assertEqual(self.verdict(cmd), "allow")

    def test_mention_does_not_warn(self):
        """언급을 호출로 읽으면 grep 한 번에 이슈 요청 경고가 뜬다."""
        t = self.write_transcript("이 함수 리팩터링해줘")
        self.assertIsNone(self.system_message("grep -rn 'gh issue create' plugins/", t))


class BodyLengthOverLimit(GuardCase):
    """본문이 상한을 넘으면 차단한다. 본문 전달 형태를 모두 덮는다."""

    def test_create_body_file(self):
        self.assertEqual(self.verdict(f"gh issue create --body-file {self.long_file}"),
                         "deny")

    def test_edit_body_file(self):
        self.assertEqual(self.verdict(f"gh issue edit 12 --body-file {self.long_file}"),
                         "deny")

    def test_invocation_after_separator(self):
        self.assertEqual(self.verdict(f"git status && gh issue edit 12 -F {self.long_file}"),
                         "deny")

    def test_chain_measures_every_body_file(self):
        """마지막 하나만 재면 앞의 긴 본문이 통과한다."""
        self.assertEqual(
            self.verdict(f"gh issue create -F {self.long_file} && "
                         f"gh issue create -F {self.short_file}"),
            "deny")

    def test_heredoc_body(self):
        cmd = f"gh issue edit 12 --body \"$(cat <<'EOF'\n{LONG}\nEOF\n)\""
        self.assertEqual(self.verdict(cmd), "deny")

    def test_inline_body(self):
        self.assertEqual(self.verdict(f"gh issue create -b '{LONG}'"), "deny")

    def test_chain_measures_every_inline_body(self):
        """첫 하나만 재면 체인 뒤쪽의 긴 본문이 통과한다."""
        self.assertEqual(
            self.verdict(f"gh issue create -b '{SHORT}' && gh issue create -b '{LONG}'"),
            "deny")

    def test_command_substitution_invocation(self):
        """`URL=$(gh issue create ...)` 형태로도 실제 실행된다."""
        self.assertEqual(
            self.verdict(f"URL=$(gh issue create -F {self.long_file})"), "deny")

    def test_env_prefixed_invocation(self):
        self.assertEqual(
            self.verdict(f"env GH_TOKEN=x gh issue create --body-file {self.long_file}"),
            "deny")

    def test_two_heredocs_on_one_line(self):
        """첫 하나만 추적하면 뒤에 열린 본문이 실행부에 남아 길이를 재지 못한다."""
        cmd = ("gh issue create --title \"$(cat <<'A')\" --body \"$(cat <<'B')\"\n"
               "짧은 제목\nA\n" + LONG + "\nB")
        self.assertEqual(self.verdict(cmd), "deny")

    def test_indented_heredoc_closes_so_the_next_call_is_judged(self):
        """`<<-`는 닫는 태그 앞의 탭을 무시한다. 탭을 안 벗기면 본문이 닫히지
        않아 뒤따르는 호출이 전부 본문으로 먹힌다."""
        cmd = ("cat <<-'EOF' > /dev/null\n"
               "\t메모\n"
               "\tEOF\n"
               f"gh issue create -F {self.long_file}")
        self.assertEqual(self.verdict(cmd), "deny")

    def test_here_string_does_not_swallow_next_line(self):
        """`<<<`는 heredoc이 아니다. 여는 줄로 오인하면 다음 줄의 호출이 판정에서 빠진다."""
        self.assertEqual(
            self.verdict(f"grep foo <<<bar\ngh issue create --body-file {self.long_file}"),
            "deny")


class LimitDependsOnParleyBlock(GuardCase):
    """`## 착수 전 합의할 것`이 있는 이슈는 상한이 더 높다."""

    def test_mid_length_passes_new_limit(self):
        """옛 상한 1,200자에는 실측상 대부분이 걸렸다 — 열린 이슈 30건의 최대가 1,199자."""
        self.assertEqual(
            self.verdict(f"gh issue create -F {self.files['mid']}"), "allow")

    def test_parley_block_raises_limit(self):
        self.assertEqual(
            self.verdict(f"gh issue create -F {self.files['parleyed']}"), "allow")

    def test_same_length_without_parley_block_is_denied(self):
        self.assertEqual(
            self.verdict(f"gh issue create -F {self.files['unparleyed']}"), "deny")

    def test_parley_block_does_not_lift_the_upper_limit(self):
        over = PARLEY + "가" * 2000
        self.assertEqual(self.verdict(f"gh issue create -b '{WHY}{over}'"), "deny")

    def test_deny_reason_keeps_unresolved_in_the_body(self):
        """안내가 미결을 ADR로 보내면 합의할 것이 본문에서 사라진다."""
        out = self.run_hook(f"gh issue create -F {self.long_file}")
        reason = out["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertNotIn("미결과 결정", reason)
        self.assertIn("착수 전 합의할 것", reason)


class WhyBlockIsRequired(GuardCase):
    """`## 왜`가 없으면 제목만 되풀이한 본문이 통과해 착수 세션이 손해를 재지 못한다."""

    def test_create_without_why_is_denied(self):
        self.assertEqual(
            self.verdict(f"gh issue create -F {self.files['no_why']}"), "deny")

    def test_edit_without_why_warns_only(self):
        """옛 규격으로 열린 이슈를 고치는 경로다. 막으면 정리 자체를 못 한다."""
        cmd = f"gh issue edit 12 -F {self.files['no_why']}"
        self.assertEqual(self.verdict(cmd), "allow")
        self.assertIn("## 왜", self.system_message(cmd) or "")

    def test_inline_body_without_why_is_denied(self):
        """본문 파일 경로만 검사하면 인라인으로 우회된다."""
        self.assertEqual(self.verdict(f"gh issue create -b '{NO_WHY}'"), "deny")

    def test_heredoc_body_without_why_is_denied(self):
        cmd = f"gh issue create --body \"$(cat <<'EOF'\n{NO_WHY}\nEOF\n)\""
        self.assertEqual(self.verdict(cmd), "deny")

    def test_title_does_not_trigger_why_block_deny(self):
        """제목은 본문보다 짧다. 가장 긴 본문 하나만 구조를 본다."""
        cmd = ("gh issue create --title \"$(cat <<'A')\" --body \"$(cat <<'B')\"\n"
               "짧은 제목\nA\n" + SHORT + "\nB")
        self.assertEqual(self.verdict(cmd), "allow")


class UnmeasurablePaths(GuardCase):
    """길이를 잴 수 없는 전달 경로는 막는다 — 재지 못하면 상한이 없는 것과 같다."""

    def test_stdin_body_file(self):
        self.assertEqual(
            self.verdict(f"cat {self.long_file} | gh issue create --body-file -"),
            "deny")

    def test_gh_api_with_body_field(self):
        self.assertEqual(
            self.verdict('gh api repos/o/r/issues -f title=T -f body="$(cat x.md)"'),
            "deny")

    def test_gh_api_after_issue_command_in_chain(self):
        """앞의 issue 호출만 보고 넘기면 뒤의 api 우회가 통과한다."""
        self.assertEqual(
            self.verdict(f"gh issue create -F {self.short_file} && "
                         'gh api repos/o/r/issues -f body="$(cat x.md)"'),
            "deny")

    def test_gh_api_with_input_file(self):
        """`--input`은 임의 JSON이라 본문이 들어 있어도 길이를 잴 수 없다."""
        self.assertEqual(
            self.verdict("gh api repos/o/r/issues --input payload.json"), "deny")

    def test_comments_in_path_name_is_not_an_exemption(self):
        """면제는 코멘트 엔드포인트에만. 경로 이름에 comments가 있다고 통과시키지 않는다."""
        self.assertEqual(
            self.verdict('gh api repos/o/r/issues -f body="$(cat docs/comments.md)"'),
            "deny")


class RestBodyFile(GuardCase):
    """`gh api`의 `-F body=@<path>`는 파일을 읽어 `gh issue`와 같은 검사를 한다.

    클라우드 세션은 GraphQL이 막혀 `gh issue create`가 동작하지 않는다. 이슈를 쓰는
    경로가 REST뿐이라, 이 경로를 막으면 그 환경에서는 이슈를 아예 못 만든다.
    """

    def test_create_within_limit(self):
        self.assertEqual(
            self.verdict(f"gh api repos/o/r/issues -f title=T -F body=@{self.short_file}"),
            "allow")

    def test_create_over_limit(self):
        self.assertEqual(
            self.verdict(f"gh api repos/o/r/issues -f title=T -F body=@{self.long_file}"),
            "deny")

    def test_create_without_why_is_denied(self):
        nw = self.files["no_why"]
        self.assertEqual(
            self.verdict(f"gh api -X POST repos/o/r/issues -f title=T -F body=@{nw}"),
            "deny")

    def test_edit_without_why_warns_only(self):
        cmd = f"gh api -X PATCH repos/o/r/issues/3 -F body=@{self.files['no_why']}"
        self.assertEqual(self.verdict(cmd), "allow")
        self.assertIn("## 왜", self.system_message(cmd) or "")

    def test_edit_over_limit(self):
        self.assertEqual(
            self.verdict(f"gh api -X PATCH repos/o/r/issues/3 -F body=@{self.long_file}"),
            "deny")

    def test_long_field_form(self):
        self.assertEqual(
            self.verdict(f"gh api repos/o/r/issues -f title=T --field body=@{self.long_file}"),
            "deny")

    def test_quoted_field(self):
        self.assertEqual(
            self.verdict(f"gh api repos/o/r/issues -f title=T -F 'body=@{self.long_file}'"),
            "deny")

    def test_relative_path_resolved_against_cwd(self):
        self.assertEqual(
            self.verdict("gh api repos/o/r/issues -f title=T -F body=@long.md",
                         cwd=self.tmp.name),
            "deny")

    def test_file_written_by_same_command(self):
        cmd = (f"cat > body.md <<'EOF'\n{LONG}\nEOF\n"
               "gh api repos/o/r/issues -f title=T -F body=@body.md")
        self.assertEqual(self.verdict(cmd, cwd=os.path.join(self.tmp.name, "none")),
                         "deny")

    def test_stdin_is_denied(self):
        self.assertEqual(
            self.verdict(f"cat {self.short_file} | gh api repos/o/r/issues -f title=T -F body=@-"),
            "deny")

    def test_inline_body_beside_file_is_denied(self):
        """파일 필드 옆에 인라인 본문이 있으면 GitHub는 뒤의 값을 쓴다. 잴 수 없다."""
        self.assertEqual(
            self.verdict(f"gh api repos/o/r/issues -F body=@{self.short_file} "
                         '-f body="$(cat x.md)"'),
            "deny")

    def test_raw_field_at_sign_is_not_a_file(self):
        """`-f`는 `@`를 파일로 읽지 않는다. 그 값은 인라인 본문이다."""
        self.assertEqual(
            self.verdict(f"gh api repos/o/r/issues -f title=T -f body=@{self.short_file}"),
            "deny")

    def test_title_field_is_not_a_body_file(self):
        """`gh issue` 체인 뒤의 `gh api -F` 필드를 본문 파일로 읽지 않는다."""
        cmd = (f"gh issue create -F {self.short_file} && "
               "gh api repos/o/r/issues/3/labels -F labels[]=now")
        self.assertEqual(self.verdict(cmd), "allow")
        self.assertIsNone(self.system_message(cmd))

    def test_line_continuation_keeps_body_in_the_call(self):
        """줄을 이어 쓴 인자도 같은 호출이다. 끊어 읽으면 뒤 줄의 인라인 본문이 통과한다."""
        self.assertEqual(
            self.verdict('gh api repos/o/r/issues -f title=T \\\n  -f body="$(cat x.md)"'),
            "deny")

    def test_separator_inside_quoted_title(self):
        """제목 안의 `|`에서 호출을 끊으면 뒤의 body 필드가 판정에서 빠진다."""
        self.assertEqual(
            self.verdict(f'gh api repos/o/r/issues -f title="A | B" -F body=@{self.long_file}'),
            "deny")

    def test_warns_when_user_did_not_ask(self):
        t = self.write_transcript("이 함수 리팩터링해줘")
        cmd = f"gh api repos/o/r/issues -f title=T -F body=@{self.short_file}"
        self.assertIsNotNone(self.system_message(cmd, t))

    def test_silent_when_user_asked(self):
        t = self.write_transcript("이슈로 남겨줘")
        cmd = f"gh api repos/o/r/issues -f title=T -F body=@{self.short_file}"
        self.assertIsNone(self.system_message(cmd, t))


class BodyFilePathResolution(GuardCase):
    """본문 파일 경로가 절대경로로만 오지 않는다. 실측상 35%가 상대경로거나 셸 변수다."""

    def test_relative_path_resolved_against_cwd(self):
        self.assertEqual(self.verdict("gh issue create -F long.md", cwd=self.tmp.name),
                         "deny")

    def test_variable_assigned_in_same_command(self):
        """실측상 셸 변수 213건 중 206건이 같은 명령 안에서 할당된다."""
        self.assertEqual(
            self.verdict(f"SP={self.tmp.name} && gh issue create -F $SP/long.md"),
            "deny")

    def test_braced_variable(self):
        self.assertEqual(
            self.verdict(f"SP={self.tmp.name}\ngh issue create -F ${{SP}}/long.md"),
            "deny")

    def test_unresolvable_path_warns_but_allows(self):
        """차단하면 정상 흐름을 막는다. 잴 수 없었다는 사실만 보이게 한다."""
        cmd = "gh issue create -F $UNKNOWN_DIR/body.md"
        self.assertEqual(self.verdict(cmd), "allow")
        self.assertIn("길이를 검사하지 못했습니다", self.system_message(cmd) or "")

    def test_unreachable_path_warns(self):
        cmd = "cd sub && gh issue create -F body.md"
        self.assertEqual(self.verdict(cmd, cwd=self.tmp.name), "allow")
        self.assertIn("길이를 검사하지 못했습니다", self.system_message(cmd, cwd=self.tmp.name) or "")

    def test_file_written_by_same_command_does_not_warn(self):
        """hook은 실행 전에 돈다. 같은 명령이 만들 파일은 아직 없는 게 정상이고,
        그 본문은 heredoc 경로로 이미 잰다."""
        cmd = (f"cat > body.md <<'EOF'\n{SHORT}\nEOF\ngh issue create -F body.md")
        self.assertEqual(self.verdict(cmd, cwd=self.tmp.name), "allow")
        self.assertIsNone(self.system_message(cmd, cwd=self.tmp.name))

    def test_unrelated_F_flag_is_not_a_body_file(self):
        """`git commit -F`는 이슈 본문이 아니다. gh 호출 구간 밖의 플래그를 읽으면
        그 파일 길이로 이슈 생성이 막힌다."""
        self.assertEqual(
            self.verdict(f"gh issue create -F {self.short_file} && "
                         f"git commit -F {self.long_file}"),
            "allow")


class AllowedInvocations(GuardCase):
    """정상 길이와 본문을 쓰지 않는 호출은 통과한다."""

    def test_create_within_limit(self):
        self.assertEqual(self.verdict(f"gh issue create --body-file {self.short_file}"),
                         "allow")

    def test_edit_within_limit(self):
        self.assertEqual(self.verdict(f"gh issue edit 12 --body-file {self.short_file}"),
                         "allow")

    def test_edit_label_only(self):
        self.assertEqual(self.verdict("gh issue edit 12 --add-label now"), "allow")

    def test_api_read(self):
        self.assertEqual(self.verdict("gh api repos/o/r/issues --jq '.[].number'"),
                         "allow")

    def test_api_state_change(self):
        self.assertEqual(self.verdict("gh api repos/o/r/issues/3 -f state=closed"),
                         "allow")

    def test_api_comment_is_not_gated(self):
        """코멘트는 길이 규격 대상이 아니다."""
        self.assertEqual(
            self.verdict(f'gh api repos/o/r/issues/3/comments -f body="$(cat {self.long_file})"'),
            "allow")

    def test_issue_list(self):
        self.assertEqual(self.verdict("gh issue list --label now"), "allow")

    def test_unrelated_heredoc_before_short_issue(self):
        """이슈 본문과 무관한 heredoc은 재지 않는다."""
        cmd = (f"cat > notes.md <<'EOF'\n{LONG}\nEOF\n"
               f"gh issue create -F {self.short_file}")
        self.assertEqual(self.verdict(cmd), "allow")


class UnrequestedCreateWarning(GuardCase):
    """직전 발화에 이슈 요청이 없으면 경고한다 — 차단은 하지 않는다."""

    def test_warns_when_user_did_not_ask(self):
        t = self.write_transcript("이 함수 리팩터링해줘")
        self.assertEqual(self.verdict(f"gh issue create -F {self.short_file}", t), "allow")
        self.assertIsNotNone(self.system_message(f"gh issue create -F {self.short_file}", t))

    def test_silent_when_user_asked(self):
        t = self.write_transcript("이슈로 남겨줘")
        self.assertIsNone(self.system_message(f"gh issue create -F {self.short_file}", t))

    def test_edit_never_warns(self):
        """edit은 기존 이슈 정리라 요청 발화가 없는 게 정상이다."""
        t = self.write_transcript("이 함수 리팩터링해줘")
        self.assertIsNone(self.system_message(f"gh issue edit 12 -F {self.short_file}", t))


if __name__ == "__main__":
    unittest.main(verbosity=2, argv=[sys.argv[0]] + sys.argv[1:])
