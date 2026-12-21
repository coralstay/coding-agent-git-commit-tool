---
id: DRAFT-23
title: hooks·install·테스트 격리 회귀 결함 수정 및 프로퍼티 기반 테스트 도입
status: Draft
assignee: []
created_date: '2026-12-11T13:38:00Z'
updated_date: '2026-12-11T13:38:00Z'
labels:
  - testing
  - idempotency
  - pbt
  - regression
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
## 배경 (Why)
2026-12-11 읽기 전용 감사 및 전체 테스트 스위트 실행(`pytest -p no:cacheprovider`, 152개 중 149 passed / **3 failed**) 결과 아래 회귀·격리·멱등성 결함과 프로퍼티 기반 테스트 부재가 실측 확인되었다.

1. **테스트 하네스 `GIT_CONFIG_*` 환경변수 누수 (`tests/isolated_repo.py:62-73,273-286`)**: `_STRIPPED_ENV`가 `GIT_CONFIG_COUNT`·`GIT_CONFIG_KEY_*`·`GIT_CONFIG_VALUE_*`·`GIT_CONFIG_PARAMETERS`를 제거하지 않아, 외부 세션의 `GIT_CONFIG_*`(예: `gitformat.aiModel`)가 격리 저장소의 로컬 설정을 덮어쓰며 기존 테스트 3건(`test_GF_146_1_B1_claude_code_외_도구에도_측정_트레일러가_붙지_않는다`, `test_화이트리스트에_있는_aiModel은_통과한다`, `test_claude_code_외_도구는_gitformat_aiModel을_모델로_쓴다`)이 실패한다.
2. **`validate_fixes_trailer` 다중·대소문자 우회 (`hooks/prepare-commit-msg:347-364`)**: `next(...)`로 첫 번째 `Fixes:` 줄만 대소문자 구분 검사하므로, 실측 결과 **두 번째 줄의 존재하지 않는 해시**(`Fixes: <valid>
Fixes: 0000...dead`)와 **소문자 `fixes: 0000...dead`**가 모두 커밋 통과(`rc=0`)된다.
3. **`validate_length` 트레일러 예외 대소문자 불일치 (`hooks/prepare-commit-msg:329`)**: `message_has_key()`는 대소문자를 무시하지만 `validate_length`의 `trailer_re`는 대소문자를 구분해 `breaking change:`·`Co-authored-by:`(72자 초과)가 거부(`rc=1`)된다.
4. **`install.sh` 중복 `--plugins`·복수 위치 인자 침묵 덮어쓰기 (`install.sh:119-126,154`)**: `--plugins commit-format --plugins source-header` 실행 시 앞 인자가 조용히 덮어써지고, 대상 경로를 2개 넘기면(`install.sh repo1 repo2`) 첫 번째 경로를 무시하고 두 번째에만 설치(`rc=0`)한다.
5. **`design/build-diagrams.py` 테스트 0건·비멱등 (`design/build-diagrams.py:94-117,148`)**: `finish(finish(svg))`가 `<style>`과 `<svg>` 속성을 중복 삽입함을 실측 확인했고 `--help` 가드도 없다.
6. **프로퍼티 기반 테스트(PBT) 부재**: 22개 테스트 파일 전부가 예제 기반이며, 커밋 메시지 파싱·길이(유니코드 코드포인트)·`find_task_id`·`message_has_key`·`prepare-commit-msg` 재실행 멱등성·`githooks` 디스패처에 대한 PBT가 없다.

## 제안 동작 (How)
- `tests/isolated_repo.py`의 `child_env()`에서 `GIT_CONFIG_COUNT`·`GIT_CONFIG_PARAMETERS` 및 `GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*` 접두어 환경변수를 일괄 제거하고 누수 방지 회귀 테스트를 추가한다.
- `hooks/prepare-commit-msg`의 `validate_fixes_trailer()`가 모든 `Fixes:` 줄을 대소문자 무시로 검증하도록, `validate_length()`의 `trailer_re`가 `re.IGNORECASE`로 동작하도록 수정한다(필요 시 `template/hooks/`와 동기화 유지).
- `install.sh`가 중복 `--plugins`(누적 또는 오류) 및 다중 위치 인자(exit 1 거부)를 명시적으로 처리하고, `design/build-diagrams.py`의 `finish()` 멱등성 및 `--help`/`--check`를 보강한다.
- `tests/test_properties.py`를 추가해 `find_task_id` 경계 앵커링·유니코드 코드포인트 길이 계산·`message_has_key` 대소문자 불변·`prepare-commit-msg` 다회 실행 멱등성·`install`/`migrate` 반복 멱등성을 결정적 시드 PBT(또는 Hypothesis)로 검증한다.

## 적용 경계 및 한계 (Limit)
- 타 에이전트 담당 저장소 규약(`decision-25`)에 따라 `antigravity`가 초안 1장만 작성하고 코드·설정은 수정하지 않음 — 담당 `claude` 에이전트가 검토·승격 후 반영한다.
- 기존 `decision-16`(훅 파일 자립성, 공유 모듈 금지)과 `decision-32`(`.githooks/` 디스패처 계약)는 그대로 유지한다.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 tests/isolated_repo.py가 GIT_CONFIG_COUNT·GIT_CONFIG_KEY_*·GIT_CONFIG_VALUE_*·GIT_CONFIG_PARAMETERS를 격리하여 외부 GIT_CONFIG_*가 설정된 환경에서도 전체 기존 테스트 152건이 100% 통과한다
- [ ] #2 hooks/prepare-commit-msg의 validate_fixes_trailer가 모든 Fixes: 줄(복수·대소문자 무관)을 검증하고, validate_length가 등록 트레일러 토큰을 대소문자 무시로 예외 처리하는 회귀 테스트가 통과한다
- [ ] #3 install.sh가 복수 대상 경로 인자를 거부(exit 1)하고 중복 --plugins 옵션을 명시적으로 처리하는 테스트가 추가되어 통과한다
- [ ] #4 design/build-diagrams.py의 finish() 멱등성·--help/--check 테스트가 통과한다
- [ ] #5 find_task_id · message_has_key · 유니코드 길이 판정 · prepare-commit-msg 직접 2회 호출 멱등성에 대한 프로퍼티 기반 테스트(결정적 시드 PBT 또는 Hypothesis)가 통과한다
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 외부 GIT_CONFIG_COUNT/KEY/VALUE가 주입된 상태에서도 PYTHONDONTWRITEBYTECODE=1 pytest -p no:cacheprovider 전체 스위트가 0 failed로 통과한다
- [ ] #2 hooks/와 template/hooks/의 동일성 검증(diff 0)을 확인한다
<!-- DOD:END -->
