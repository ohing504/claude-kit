#!/usr/bin/env bash
# 비밀 파일 가드의 선별기. 판정은 secret_guard.py가 한다.
#
# 모든 Bash, Edit, Write 호출에서 실행되므로 대상 문자열이 없으면 python을 띄우지 않는다.
set -euo pipefail

input=$(cat)

case "$input" in
  *".env"*|*".mcp.json"*) ;;
  *) exit 0 ;;
esac

# Windows에서는 플러그인 경로에 역슬래시가 섞여 dirname이 폴더를 찾지 못한다.
here=$(dirname "${BASH_SOURCE[0]//\\//}")

# Windows의 python3은 실행하면 스토어 안내만 내는 빈 프로그램일 수 있어 실행해 보고 고른다.
for python in python3 python py; do
  if "$python" -c '' >/dev/null 2>&1; then
    exec "$python" "$here/secret_guard.py" <<<"$input"
  fi
done

printf '{"systemMessage":"secret-guard: python이 없어 비밀 파일 검사를 건너뜁니다.","hookSpecificOutput":{"hookEventName":"PreToolUse"}}\n'
