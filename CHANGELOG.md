# Changelog

## [0.15.0](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.14.1...claude-kit--v0.15.0) (2027-01-01)


### Features

* **ai-doc-improver:** CLAUDE.md 점검에 실행 전제와 명령 대조를 추가한다 ([c1a5848](https://github.com/ohing504/claude-kit/commit/c1a584876b4bdc13267f45200eb5f75ff4d175c3))
* **hooks:** 비밀 파일의 편집, 출력, 스테이징을 막는다 ([#67](https://github.com/ohing504/claude-kit/issues/67)) ([ad73c1c](https://github.com/ohing504/claude-kit/commit/ad73c1ceb82818a1da10df9d57d599666e14c4be))


### Bug Fixes

* **deep-verify,memory-manager:** 없어진 스킬을 가리키는 문장을 지운다 ([#63](https://github.com/ohing504/claude-kit/issues/63)) ([a5bde14](https://github.com/ohing504/claude-kit/commit/a5bde142ff56135e57631f77265c2abf9d6f206b))
* **deep-verify:** 머리말 닫는 줄을 되살려 스킬이 다시 로드되게 한다 ([#65](https://github.com/ohing504/claude-kit/issues/65)) ([78d0410](https://github.com/ohing504/claude-kit/commit/78d0410fbe369dec60f63b7fb08048dd68fd3713))
* **hooks:** 이슈와 squash merge 검사가 Windows에서도 실행되게 한다 ([#68](https://github.com/ohing504/claude-kit/issues/68)) ([7180255](https://github.com/ohing504/claude-kit/commit/718025557d0a19be5545b3715edbb5e83d36ebd7))
* **memory-manager,html-to-image:** 설명에 언제 쓰는 스킬인지 적는다 ([#66](https://github.com/ohing504/claude-kit/issues/66)) ([e74f75c](https://github.com/ohing504/claude-kit/commit/e74f75c3277817510a81a126eb3ac108e27355b6))

## [0.14.1](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.14.0...claude-kit--v0.14.1) (2026-12-22)


### Bug Fixes

* **deep-verify:** 결함이 없을 때 재점검을 반복하지 않는다 ([#60](https://github.com/ohing504/claude-kit/issues/60)) ([6fd289b](https://github.com/ohing504/claude-kit/commit/6fd289b13bff77881bf0d7f72e81a2d772469cf1))

## [0.14.0](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.13.0...claude-kit--v0.14.0) (2026-12-21)


### Features

* **issue-guard:** gh api의 -F 본문 파일을 막지 않고 검사한다 ([#58](https://github.com/ohing504/claude-kit/issues/58)) ([7ab481b](https://github.com/ohing504/claude-kit/commit/7ab481bc427fa8fadeead767000694f01abe8355))

## [0.13.0](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.12.0...claude-kit--v0.13.0) (2026-12-02)


### Features

* **commit:** 본문에 diff로 아는 이름을 나열하지 않는다 ([#56](https://github.com/ohing504/claude-kit/issues/56)) ([4b267c9](https://github.com/ohing504/claude-kit/commit/4b267c98fe49a75c0a9e5023618ac86a16f27f7c))

## [0.12.0](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.11.0...claude-kit--v0.12.0) (2026-11-19)


### Features

* **git-issue, commit, iphone-notes-digest:** 이슈 분할, 라벨, Closes, 메모 추출 방식 규칙과 근거를 추가 ([9ec43df](https://github.com/ohing504/claude-kit/commit/9ec43dfaf67775cd025515207fb1da6e96f067d3))

## [0.11.0](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.10.0...claude-kit--v0.11.0) (2026-11-07)


### Features

* **squash-merge:** 머지 뒤 워크트리를 지우지 않고 메인 체크아웃에서만 로컬 브랜치 삭제와 base 동기화를 한다 ([#52](https://github.com/ohing504/claude-kit/issues/52)) ([893f7ed](https://github.com/ohing504/claude-kit/commit/893f7edd7eb93535bf316581fc3344954d1f15ef))

## [0.10.0](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.9.0...claude-kit--v0.10.0) (2026-09-23)


### Features

* **leave-a-will:** 세션 종료나 인계 전에 남은 작업을 모아 처분하는 스킬을 추가한다 ([#49](https://github.com/ohing504/claude-kit/issues/49)) ([038371a](https://github.com/ohing504/claude-kit/commit/038371a9c5a8b74e5b1c32a1b5160a3a405fc1d6))

## [0.9.0](https://github.com/ohing504/claude-kit/compare/claude-kit--v0.8.0...claude-kit--v0.9.0) (2026-09-22)


### Features

* **squash-merge:** 봇 의존성 PR의 squash body를 비우는 규칙을 추가한다 ([ffad74a](https://github.com/ohing504/claude-kit/commit/ffad74a5b197a01193dcabb0aedbf7041bbd0365))
