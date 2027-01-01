#!/usr/bin/env python3
"""가드가 공유하는 hook 입출력. Windows에서 달라지는 인코딩과 경로를 여기서 맞춘다."""
import json
import os
import re
import sys
import tempfile

DRIVE = re.compile(r"^/([A-Za-z])(?=/|$)")


def read_payload():
    """hook 입력을 읽는다. JSON이 아니면 None. Windows의 기본 인코딩은 UTF-8이 아니다."""
    try:
        return json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except ValueError:
        return None


def write_result(result):
    # 한글을 이스케이프해 출력 인코딩과 무관하게 만든다
    print(json.dumps(result))


def native_path(path, windows=os.name == "nt"):
    """Git Bash 경로(`/c/Users`, `/tmp`)를 Windows의 python이 여는 경로로 바꾼다."""
    if not windows:
        return path
    if path == "/tmp" or path.startswith("/tmp/"):
        return tempfile.gettempdir() + path[len("/tmp"):]
    return DRIVE.sub(lambda m: m.group(1).upper() + ":", path)
