# shellcheck shell=bash
# 선별기가 source하는 공용 함수. 판정부를 실행할 python을 찾아 넘긴다.

# run_python <가드 이름> <판정부 경로> <hook 입력>
run_python() {
  local python
  # Windows의 python3은 실행하면 스토어 안내만 내는 빈 프로그램일 수 있어 실행해 보고 고른다.
  for python in python3 python py; do
    if "$python" -c '' >/dev/null 2>&1; then
      exec "$python" "$2" <<<"$3"
    fi
  done
  # jq도 없을 수 있어 printf로 JSON을 직접 출력한다
  printf '{"systemMessage":"%s: python이 없어 검사를 건너뜁니다.","hookSpecificOutput":{"hookEventName":"PreToolUse"}}\n' "$1"
}
