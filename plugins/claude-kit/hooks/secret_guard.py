#!/usr/bin/env python3
"""비밀 파일(.env, .mcp.json)의 편집, 출력, 스테이징을 막는 가드의 판정부.

편집하거나 출력하면 값이 세션 기록에 남고, git add -f로 커밋되면 이력에서 지우기 어렵다.

막지 않는 것:
  git이 이미 추적하는 파일.  값이 저장소에 공개돼 있어 비밀 파일이 아니다.
  예시 파일.                 .env.example, .env.sample, .env.template, .env.default.
  .env.development.local.    로컬 개발용 값만 둔다.
  복사, source, 키 이름이나 개수만 세는 명령.

실수를 막는 장치다. 다른 프로그램으로 파일을 읽는 것까지는 막지 않는다.

호출은 secret-guard.sh가 한다. 그쪽은 대상 문자열 유무만 보고 여기로 넘긴다.
"""
import json
import os
import re
import shlex
import subprocess
import sys

from gh_command import split_heredocs

ALLOWED_SUFFIX = re.compile(r"\.(example|sample|template|default|development\.local)$")
READERS = {"cat", "bat", "head", "tail", "less", "more"}
SEPARATOR = re.compile(r"^[;&|()]+$")
ASSIGNMENT = re.compile(r"^\w+=")


def join(cwd, path):
    return os.path.join(cwd, os.path.expanduser(path))


def is_secret(path, cwd):
    name = os.path.basename(path)
    if not (name == ".mcp.json" or name.startswith(".env.") or name.endswith(".env")):
        return False
    if ALLOWED_SUFFIX.search(name):
        return False
    try:
        tracked = subprocess.run(
            ["git", "-C", os.path.dirname(join(cwd, path)), "ls-files", "--error-unmatch", "--", name],
            capture_output=True)
    except OSError:
        return True
    return tracked.returncode != 0


def split_commands(command):
    """실행되는 부분을 명령마다 단어 목록으로 나눈다."""
    executed, _ = split_heredocs(command)
    lexer = shlex.shlex(executed.replace("\\\n", " ").replace("\n", " ; "),
                        posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:  # 따옴표가 닫히지 않았다
        tokens = executed.split()
    commands = [[]]
    for token in tokens:
        if SEPARATOR.match(token):
            commands.append([])
        else:
            commands[-1].append(token)
    return commands


def judge_bash(command, cwd):
    for words in split_commands(command):
        while words and ASSIGNMENT.match(words[0]):
            words = words[1:]
        if not words:
            continue
        program, args = os.path.basename(words[0]), words[1:]
        if program == "cd" and args:
            cwd = join(cwd, args[0])
        elif program == "git":
            base = cwd
            if args[:1] == ["-C"] and len(args) > 1:
                base, args = join(cwd, args[1]), args[2:]
            if args[:1] == ["add"]:
                for arg in args[1:]:
                    if is_secret(arg, base):
                        return f"비밀 파일 스테이징을 막았습니다({arg}). 커밋되면 이력에서 지우기 어렵습니다."
        elif program in READERS:
            for previous, arg in zip(words, args):
                if not previous.startswith(">") and is_secret(arg, cwd):
                    return (f"비밀 파일 출력을 막았습니다({arg}). 값이 세션 기록에 남습니다. "
                            "키가 있는지만 보려면 grep -c '^KEY=' <파일>을 씁니다.")
    return None


def judge(payload):
    tool_input = payload.get("tool_input") or {}
    cwd = payload.get("cwd") or os.getcwd()
    if payload.get("tool_name") == "Bash":
        return judge_bash(tool_input.get("command") or "", cwd)
    path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    if path and is_secret(path, cwd):
        return f"비밀 파일 편집을 막았습니다({path}). 값이 세션 기록에 남으므로 사용자가 직접 편집합니다."
    return None


def main():
    try:
        # Windows의 기본 인코딩은 UTF-8이 아니다
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except ValueError:
        return 0
    reason = judge(payload)
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
