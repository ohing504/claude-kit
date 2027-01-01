#!/usr/bin/env bash
# gh issue create / edit 가드의 선별기. 판정은 issue_guard.py가 한다.
#
# 이 hook은 모든 Bash 호출에서 실행되고 그중 gh issue는 극히 일부다. 그래서 여기서는
# 대상 문자열 유무만 보고 없으면 아무 프로세스도 띄우지 않는다.
# 인용부호와 heredoc과 플래그 파싱은 전부 저쪽이다.
set -euo pipefail

input=$(cat)

case "$input" in
  *"gh issue create"*|*"gh issue edit"*|*"gh api"*) ;;
  *) exit 0 ;;
esac

# Windows에서는 플러그인 경로에 역슬래시가 섞여 dirname이 폴더를 찾지 못한다.
here=$(dirname "${BASH_SOURCE[0]//\\//}")
# shellcheck source=run-python.sh
. "$here/run-python.sh"
run_python issue-guard "$here/issue_guard.py" "$input"
