---
id: DRAFT-24
title: >-
  Phase 1A 후속 — CRLF·트레일러 인젝션·Fail-Open 디스패처 수정, 내부 Split Phase 구조화 및 고급 테스트 7종
  구축
status: Draft
assignee: []
created_date: '2026-12-11T15:50:00Z'
updated_date: '2026-12-11T15:51:00Z'
labels:
  - phase1a
  - security
  - oop
  - refactoring
  - advanced-testing
dependencies: []
priority: high
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
## 왜 필요한가 (Why — 기존 DRAFT-23과 비중복 신규 감사 결과)
2026-12-12 Phase 1A 읽기 전용 감사(`freeride/references/quality-audits/2026-12-12-workspace-maturity/phase1a/audit-claude-factory-repos.md`, `freeride/references/quality-audits/2026-12-12-workspace-maturity/phase1a/audit-bin-and-cross-repo-cli.md`)에서 기존 `DRAFT-23`(테스트 하네스 `GIT_CONFIG_*` 누수·`install.sh` 롤백·기본 PBT)에 포함되지 않은 **신규 P1 5건·P2 2건·횡단 CLI 3건, `decision-16`/`decision-32` 계약을 보존하는 내부 OOP 구조화 및 고급 테스트 7종** 과제가 실측 확인되었다. (`dev-toolchain decision-25`에 따라 `claude` 담당 저장소의 코드·설정은 직접 수정하지 않고 후속 draft 1장으로 위임한다.)

### 신규 적대적 엣지케이스 (7건 + 횡단 CLI)
1. **[P1 / EC-CT1] CRLF(`\r\n`) 멀티라인 커밋 메시지 오탐 거부**: Windows/일부 에디터의 `\r\n` 빈 줄 구분자가 파싱에서 오인되어 유효한 멀티라인 커밋이 거부됨.
2. **[P1 / EC-CT2] 100MB+ 트랜스크립트 전량 RAM 로드 · `CLAUDE_CODE_SESSION_ID` 경로 순회 · `model`/`AI_AGENT` 개행 트레일러 인젝션**: 대용량 세션 JSONL 스트리밍 미적용, 세션 ID `../` 검증 부재, 개행(`\n`/`\r`) 포함 메타데이터로 임의 git trailer 위조 가능.
3. **[P1 / EC-CT3] 누락·비정수 `gitformat.conf` 설정 시 생 `ValueError` 크래시**: 사용자 친화적 진단 없이 raw traceback 노출.
4. **[P1 / EC-CT4] `.githooks/` 디스패처 `exit 127` Fail-Open 우회 및 `LC_COLLATE` 비결정적 glob 순서**: 훅 실행 파일 누락/권한 오류 시 `127` 처리 미흡 및 로케일 의존 실행 순서.
5. **[P1 / EC-CT5] `install.sh` `set -f` 미적용(`--plugins '*'` 글롭 확장)·무한 심볼릭 링크 루프·`template/hooks/*` 절대경로(`/Users/flynn_macpro/...`) 심링크**: 타 머신·특수 인자 환경에서 깨짐.
6. **[P2 / EC-CT6] `rebase-merge`/`rebase-apply` 중 오판 · `Fixes: HEAD`/`main` 허용 · git 하위명령 `--` 종료 마커 누락**.
7. **[P2 / EC-CT7] `[feat]   ` 공백 전용 제목 통과 · 하드코딩된 커밋 타입 목록 · top-level `subprocess.run`으로 인한 단위 테스트 import 차단**.
8. **[횡단 CLI / `audit-bin-and-cross-repo-cli.md` EC-13, EC-14, EC-15]**: 미지원 플래그 `exit 2` 규약, `--version` 지원, `--` 옵션 종료 마커 통일.

## 어떻게 동작하는가 (How — `decision-16`/`decision-32` 보존 OOP 구조화 · 개명 · 고급 테스트 7종)
- **OOP 모듈화 (3개 대상, `decision-16` 단일 파일 standalone 훅 & `decision-32` `.githooks/` 디스패처 계약 100% 보존)**:
  1. 내부 `GitFormatConfig` 1회 스냅샷 로더: `git config --list --null` 1회 호출로 기존 18회 `git` 서브프로세스 포크를 **1회**로 축소하고, 비정수/누락 설정을 명시적 도메인 오류로 검증.
  2. 내부 `CommitPolicyPipeline` + `TrailerComposer` (파울러 `Split Phase`, 순수 함수 중심): CRLF 정규화, 공백 제목 차단, `model`/`AI_AGENT` 개행 인젝션 차단, 트랜스크립트 tail 스트리밍, `if __name__ == "__main__":` 가드로 테스트 import 가능하게 분리.
  3. `install.sh` 얇은 POSIX 래퍼 + `scripts/install_githooks.py` (`dev-toolchain decision-26`, stdlib 전용): 상대 심링크 생성, 심링크 루프 상한, `set -f` 및 `LC_ALL=C` 결정론 디스패처.
- **가독성 식별자 개명 (8건, `읽기 쉬운 코드` · `Code Complete 2`)**: 훅·인스톨러 축약 변수/함수 8건(`audit-claude-factory-repos.md` §3.4 명세) 개명.
- **고급 테스트 7종 (시나리오 M-4, S-4, MR-4, D-4, P-4, F-4, C-4)**:
  1. **Mutation (`mutmut`)**: `CommitPolicyPipeline`/`TrailerComposer` 순수 모듈 변이 점수 **≥ 90%**.
  2. **Stateful / Model-Based (Hypothesis `RuleBasedStateMachine`)**: `Install`→`Migrate`→`CheckoutBranch`→`Commit(valid/invalid)`→`Amend`→`Rebase` 시퀀스 및 `decision-30` 상호 배제 불변식 검증.
  3. **Metamorphic (Chen et al. 2018)**: LF↔CRLF, 주석(`#`) 삽입, 대소문자 변성 관계 불변식 검증.
  4. **Differential (McKeeman 1998)**: `TrailerComposer` vs `git interpret-trailers` 공식 오라클 및 `GITFORMAT_TEST_VIA_GITHOOKS=0` vs `1` 실행 차분 100% 일치.
  5. **Combinatorial Pairwise (t=2, `allpairspy`/stdlib)**: 7인자 `[커밋경로(-m/-F/에디터/amend/merge/revert), 개행(LF/CRLF), AI_AGENT, 브랜치(main/task), 트레일러, 설정유효성, 디스패처경유]` 2-way 커버링 어레이.
  6. **Fault-Injection / Signal Chaos**: 100MB 더미 트랜스크립트(메모리 상한 확인), `../` 세션 ID, 개행 인젝션, 깨진 `gitformat.conf`, 실행권한 제거된 훅(`exit 127` fail-closed 확인).
  7. **Concurrency / TOCTOU**: 병렬 git worktree 4개에서 동시 커밋·트레일러 생성 시 교차 오염·잠금 실패 0건.

## 무엇으로 확인하는가 (Verify)
- 기존 152개 테스트 + 신규 회귀·고급 테스트 7종 `pytest -p no:cacheprovider` 100% 통과 (Python 3.9 & 3.14).
- `mutmut` Mutation Score ≥ 90%, `ruff check` 0건, `shellcheck` 0건, `source-header lint --strict` 0건, `cli-audit --strict` 통과.
- `git config` 포크 횟수 18회 → 1회 실측 감소 확인.

## 어디까지이고 한계는 무엇인가 (Limit & Trade-off)
- 기존 `DRAFT-23`(테스트 격리 `GIT_CONFIG_*` 누수 수정·기본 PBT)의 작업과 중복하지 않고, 프로덕션 훅/디스패처/인스톨러의 7개 엣지케이스·내부 Split Phase·고급 테스트 7종을 다룬다.
- `decision-16`(단일 파일 standalone 훅) 제약을 존중해 런타임에 외부 패키지 import 의존성을 만들지 않는다.
- 참고 근거: `freeride/references/quality-audits/2026-12-12-workspace-maturity/phase1a/audit-claude-factory-repos.md`, `freeride/references/quality-audits/2026-12-12-workspace-maturity/phase1a/audit-bin-and-cross-repo-cli.md`.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 EC-CT1~CT5 수정: CRLF 멀티라인 커밋 허용, 대용량 트랜스크립트 스트리밍 및 세션 ID 경로순회·트레일러 개행 인젝션 차단, 비정수 gitformat.conf 친절 오류, .githooks exit 127 fail-closed 및 LC_ALL=C 정렬, install.sh 상대 심링크/루프 방어/set -f 적용
- [ ] #2 EC-CT6~CT7 및 횡단 CLI 수정: rebase 상태·Fixes: HEAD/main·-- 마커·공백 제목 방어, top-level subprocess 제거, --version/--/exit 2 정렬
- [ ] #3 decision-16/32 보존 내부 OOP 구조화(GitFormatConfig 1회 스냅샷, CommitPolicyPipeline+TrailerComposer, scripts/install_githooks.py) 및 식별자 8건 개명 완료
- [ ] #4 고급 테스트 7종(mutmut >= 90%, Hypothesis Stateful decision-30, Metamorphic, Differential git interpret-trailers & VIA_GITHOOKS 0/1, Pairwise 7인자, Fault Injection, 병렬 worktree Concurrency) 구축 및 통과
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 전체 테스트 스위트(기존 + 신규 7종) Python 3.9/3.14 양쪽 100% 통과 및 임시 캐시 오염 0건
- [ ] #2 ruff check 0건, shellcheck 0건, source-header lint --strict 0건, 함수 <= 65줄 / 파라미터 <= 7개 / 중첩 <= 3단 피트니스 충족
- [ ] #3 기존 DRAFT-23과 중복 없이 1커밋 단위로 정리
<!-- DOD:END -->
