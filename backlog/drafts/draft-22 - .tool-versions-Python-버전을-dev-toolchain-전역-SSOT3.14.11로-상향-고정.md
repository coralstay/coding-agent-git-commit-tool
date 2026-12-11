---
id: DRAFT-22
title: .tool-versions Python 버전을 dev-toolchain 전역 SSOT(3.14.11)로 상향 고정
status: Draft
assignee: []
created_date: '2026-12-11T06:29:00Z'
labels:
  - runtime
  - python
  - dev-toolchain
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
## 배경 (Why)
2026-12-11 유저 확정으로 `dev-toolchain/.tool-versions`(전역 SSOT) 및 `antigravity` 담당 Python 저장소 13곳을 `python 3.14.11`로 일괄 상향 고정했다. 현재 이 저장소의 `.tool-versions`에만 구버전 `python 3.12.13` 핀이 남아 있어 `dev-toolchain status`에서 버전 불일치가 발생한다.

## 제안 동작 (How)
- `asdf set python 3.14.11`로 이 저장소 `.tool-versions`의 `python 3.12.13`을 `python 3.14.11`로 갱신한다(단, `decision-26`의 시스템 Python 3.9 표준 라이브러리 호환 하한은 그대로 유지).

## 완료 판정 기준 (Verify · Acceptance Criteria)
- [ ] #1 `.tool-versions`에 `python 3.14.11`이 기록되고 `dev-toolchain status`에서 불일치 0건이 확인된다
- [ ] #2 `python 3.14.11` 환경에서 저장소 기존 단위 테스트·린트가 모두 통과한다

*(타 에이전트 담당 저장소 규약 `decision-25`에 따라 `antigravity`가 초안 1장만 작성하고 코드·설정은 손대지 않음 — 담당 `claude` 에이전트가 검토·승격 후 반영)*
<!-- SECTION:DESCRIPTION:END -->
