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
# shellcheck source=run-python.sh
. "$here/run-python.sh"
run_python secret-guard "$here/secret_guard.py" "$input"
