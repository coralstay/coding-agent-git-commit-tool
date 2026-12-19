---
title: coding-agent-git-commit-tool-guide
description: coding-agent-git-commit-tool 커밋 메시지 규칙·트레일러 명세·훅 실행 순서·설치·마이그레이션·명령줄 인터페이스 계약 상세 가이드
authors: [coralstay, ai-antigravity]
license: AGPL-3.0-only
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# coding-agent-git-commit-tool 상세 가이드

<!-- [왜] 루트 README.md를 통일 5단 요약·5절 규격(220줄 이하)으로 간결하게 유지하면서, 기존 README에 담긴 커밋 메시지 규칙·트레일러 명세·훅 생애주기·설치·마이그레이션·명령줄 인터페이스 계약을 정보 손실 없이 단일 문서로 보존한다. -->
<!-- [동작] hooks/prepare-commit-msg, hooks/gitformat.conf, install.sh, githooks/가 수행하는 검증 규칙·트레일러 부착 조건·플러그인 설치·마이그레이션 절차·명령줄 옵션 및 종료 코드를 정리한다. -->
<!-- [확인] ~/githubs/bin/docsync check --strict . 및 ~/githubs/bin/source-header lint --strict docs/GUIDE.md, python3 -m unittest discover -s tests로 문서 정합성과 훅 동작을 검증한다. -->
<!-- [한계] 실제 실행 규범의 원본은 hooks/prepare-commit-msg, hooks/gitformat.conf, install.sh이며, GUI git 클라이언트의 좁은 PATH 제약 및 비-Claude-Code 도구의 모델 자가신고 한계는 알려진 제약으로 유지한다. -->

## 1. 개요 및 검토 안내

`coding-agent-git-commit-tool`은 코딩 에이전트의 `git` 커밋 포맷을 검사하고, 누가·어떤 모델로·무슨 태스크로 만들었는지 커밋에 자동으로 기록하는 `git` 훅입니다.

커밋할 때마다 두 가지를 수행합니다.

1. **메시지 규칙 검사**: 제목 형식·길이, 태스크 번호가 포함된 브랜치 규칙을 검사해 위반하면 커밋을 거부합니다.
2. **출처 트레일러 자동 부착**: 통과한 커밋 끝에 인공지능(AI) 도구와 모델·태스크·훅 버전(사람 커밋은 커미터 서명)을 트레일러로 자동 기록합니다.

토큰·툴콜 측정은 수행하지 않으며, `git` 훅과 계량을 묶지 않도록 별도 컴포넌트로 분리했습니다(`decision-31`). 한 번 남긴 이력은 다시 쓰지 않는다는 원칙도 지향하지만, 현재는 GitHub 원격 설정으로만 강제하고 있습니다. `core.hooksPath`·`git interpret-trailers`·`git config --file` 등 `git` 내장 기능으로 동작하며, 훅은 Python 3 표준 라이브러리만 쓰므로 별도 패키지 설치는 없지만 `python3` 실행 환경 자체는 필요합니다.

> **검토 안내**: 이 저장소의 코드는 인공지능 코딩 에이전트(Claude Code)와 함께 작성했습니다. 훅이 커밋을 거부하거나 커밋 메시지에 트레일러를 써 넣는 등 실제 동작을 수행하므로, 적용 전에 [`hooks/`](../hooks/) 코드를 직접 읽고 검토하시기 바랍니다.

---

## 2. 완성되는 커밋 형태

```text
[docs][backlog] DRAFT-18을 GF-136으로 승격          ← 사람(또는 에이전트)이 씀
                                                    ← 빈 줄 (규칙)
왜 바꿨는지 설명하는 본문. 한 줄 72자 이내.            ← 선택, 사람이 씀
                                                    ← 빈 줄
Task-Id: GF-136                                     ↓ 아래는 전부 훅이 자동으로 붙임
AI-Agent: claude-code/2.1.267 (claude-opus-5)
Co-Authored-By: Claude <noreply@anthropic.com>
Hooks-Commit: c828491
```

위는 Claude Code가 만든 커밋 예시입니다. 사람이 만든 커밋(인공지능 도구 미감지)에는 `AI-Agent`와 `Co-Authored-By` 대신 `Signed-off-by: <커미터>`가 붙습니다(`decision-30`).

`git log` 한 번으로 "무엇을, 왜, 누가(사람인지 어떤 모델인지) 바꿨는지"가 읽히게 하는 것이 목표입니다. 인공지능 에이전트가 커밋을 대량으로 남길 때 그 이력을 나중에 기계적으로 분석할 수 있어야 하고, 동시에 사람이 읽어도 맥락이 바로 이해되어야 합니다.

---

## 3. 커밋 메시지 필드 및 트레일러 명세

### 3.1 제목과 본문 규칙

제목과 본문은 사람(또는 에이전트)이 직접 작성하고, [`hooks/prepare-commit-msg`](../hooks/prepare-commit-msg)가 검증합니다.

| 필드 | 무엇인가 · 왜 필요한가 | 규칙 |
| :--- | :--- | :--- |
| `type` | 변경의 종류. `git log`를 종류별로 걸러 읽을 수 있게 함 | `feat fix docs style refactor perf test build ci chore revert` 중 하나 |
| `subsystem` | 영향 범위. 어느 부분이 바뀌었는지 제목만 보고 파악 가능 | 선택. `[a-zA-Z0-9_.-]` |
| 설명 | 무엇을 했는지 요약 | 50자 이내(유니코드 코드포인트 기준), 명령형 현재형 |
| 본문 | 왜 바꿨는지 설명(어떻게는 diff가 표시) | 선택. 한 줄 72자 이내, 제목과 빈 줄로 분리 |

- 본문 72자 제한은 [`hooks/gitformat.conf`](../hooks/gitformat.conf)에 등록된 트레일러 키(`Task-Id`, `Fixes`, `BREAKING CHANGE` 등)로 시작하는 줄에는 적용하지 않습니다.
- `git`이 자동으로 생성하는 revert·reapply 제목(`Revert "..."` / `Reapply "..."`)은 형식과 50자 제한의 예외입니다.

### 3.2 자동 부착 트레일러 및 신뢰 수준

트레일러는 훅(`prepare-commit-msg`)이 커밋 객체가 만들어지기 전에 메시지 파일에 `git interpret-trailers --in-place`로 직접 삽입합니다. 메시지에 같은 키의 줄이 이미 있으면(대소문자 무시) 그 키는 추가로 붙이지 않고 사람이 쓴 값을 그대로 둡니다(`decision-19`).

| 트레일러 | 무엇인가 · 왜 필요한가 | 붙는 조건 · 값의 출처 | 신뢰 수준 |
| :--- | :--- | :--- | :--- |
| `Task-Id` | 이 커밋이 어느 작업의 일부인지 커밋과 태스크를 연결 | 브랜치명에 `<prefix>-<번호>`가 있을 때 · 그 값(`decision-4`) | 자동 |
| `AI-Agent` | 어떤 도구·버전·모델이 커밋을 만들었는지 `<도구>/<버전> (<모델>)` 한 줄 기록 | 인공지능 도구가 감지되면(`AI_AGENT` 환경변수) 항상 · 모델은 Claude Code면 세션 트랜스크립트의 `message.model`, 그 외는 `gitformat.aiModel` 설정값 | 도구·버전은 프로세스 주입 / 모델은 아래 참고 |
| `Co-Authored-By` | 공동저자 귀속 | 도구가 `claude-code`일 때 · `Claude <noreply@anthropic.com>` | 자동 |
| `Hooks-Commit` | 이 커밋을 검사한 `coding-agent-git-commit-tool` 자체의 버전 역추적 | 항상 · 훅 클론의 `rev-parse --short HEAD`(못 읽으면 생략) | 완전 자동 |
| `Signed-off-by` | 커미터 정보(Developer Certificate of Origin 관례). 사람 인증이므로 에이전트 커밋에는 미부착(`decision-30`) | 인공지능 도구가 감지되지 않았을 때만 · `git var GIT_COMMITTER_IDENT` | 자동 |
| `Fixes` | 이 버그를 만든 원인 커밋 참조 | 사람이 직접 작성(원인 커밋을 아는 경우만) · 훅이 해시 실재를 검증 | 검증됨 |

- `AI-Agent`의 모델은 Claude Code의 경우 응용 프로그램 인터페이스(API) 응답을 애플리케이션이 그대로 기록한 값이라 자가신고가 아닙니다. 그 외 도구는 `gitformat.aiModel`이 비어 있거나 알려진 모델 목록(`gitformat.knownModel`)에 없으면 커밋을 거부하지만, 값의 진실성 자체는 검증할 수 없습니다(`decision-5`, `decision-15`).
- 버전이나 모델을 구하지 못하면 줄을 생략하지 않고 `version-unavailable` 또는 `model-unavailable`로 남깁니다.
- **폐지된 트레일러**:
  - 토큰·툴콜은 측정하지 않습니다(`decision-31`). 이전 버전이 붙이던 `Tokens-Used`/`Tool-Calls`는 더 이상 붙지 않으며, 메시지에 직접 쓴 해당 줄은 지우거나 값을 검증하지 않고 평범한 본문 줄로 다룹니다(등록 트레일러가 아니므로 72자 제한 적용).
  - 이전의 `AI-Tool`/`AI-Tool-Version`/`AI-Model`은 `AI-Agent` 한 줄로 통합했습니다.
  - `Verify-Bypassed`는 제거했습니다. 검증하는 훅(`prepare-commit-msg`)을 `--no-verify`로 건너뛸 수 없어 기록할 우회가 없습니다(`decision-18`).

---

## 4. 훅 실행 순서와 생애주기

```mermaid
flowchart LR
    Commit["git commit -m"] --> Hook["prepare-commit-msg 훅 (10-commit-format)<br/>재생·병합 면제 · 에디터 차단 · 메시지 검증"]
    Hook -->|"통과"| Trailer["git interpret-trailers<br/>AI-Agent · Task-Id · Hooks-Commit 자동 부착"]
    Hook -->|"위반"| Reject["커밋 즉시 거부 (Fail-Closed)"]
```

공식 문서 [githooks(5)](https://git-scm.com/docs/githooks) 기준 `git`이 제공하는 훅은 28개이며, `coding-agent-git-commit-tool`은 그중 `prepare-commit-msg` 하나만 사용합니다. 원격으로 push된 이력의 보호는 원격 저장소 설정이 맡습니다. 이 훅은 대상 저장소 `.githooks/prepare-commit-msg` 디스패처의 플러그인(`10-commit-format`)으로 실행됩니다(`decision-32`).

| 순서 | 단계 | 커밋 객체 유무 | `--no-verify` 우회 여부 | `coding-agent-git-commit-tool` 동작 |
| :---: | :--- | :--- | :--- | :--- |
| 1 | [`hooks/prepare-commit-msg`](../hooks/prepare-commit-msg) | 아직 없음 | 건너뛸 수 없음 | 재생·병합 커밋 면제 → 에디터 경로 거부 → 메시지 검증(형식·길이·`Fixes`·브랜치 `Task-Id`·모델 게이트) → 트레일러 삽입 |
| 2 | 에디터 | 아직 없음 | 해당 없음 | 메시지 없이 에디터로 쓰는 커밋은 1단계에서 거부. `--amend`·`-e -m`처럼 내용이 있는 채로 열리면 그 뒤 수정은 검증되지 않음(알려진 한계) |
| 3 | 커밋 생성 | 생성됨 | 해당 없음 | `git`이 1단계가 완성한 메시지로 커밋 객체를 생성 |

이 실행 순서에서 두 가지 성질이 결정됩니다.

1. **에디터 경로 거부**: 에디터가 `prepare-commit-msg`보다 뒤에 열리므로 사람이 에디터에서 쓴 최종 메시지를 훅이 볼 수 없습니다. 따라서 `git commit -m`(또는 `-F`)만 허용하고 빈 메시지 에디터 경로는 거부합니다.
2. **커밋 재작성 없음 및 재생 커밋 면제**: 트레일러를 커밋 객체가 생성되기 전에 메시지 파일에 직접 삽입하므로 훅이 커밋을 `--amend`로 다시 쓰는 일이 없습니다. 재생·병합 커밋(`cherry-pick`, `rebase`, `merge`, `revert` 재개)은 검증도 삽입도 수행하지 않고 원래 메시지를 그대로 유지합니다(`decision-18`).

---

## 5. 다루는 범위와 3기둥

`git` 이력을 작업 로그로 만들기 위한 세 기둥입니다(`decision-25`).

| 기둥 | 하는 일 | 현재 구현 | 계획 |
| :--- | :--- | :--- | :--- |
| 형식 | 사람이 쓰는 제목·본문을 정해진 양식으로 유지 | 제목·본문 검증(`prepare-commit-msg`), 에디터 경로 거부, 커밋 단위 규칙(`decision-22`, 강제 없음) | 없음 |
| 출처 기록 | 누가·어떤 도구와 모델로·무슨 태스크로 만들었는지 자동 기록 | 트레일러 전체, `Task-Id` 브랜치 강제, 모델 게이트. 토큰·툴콜 측정은 범위 밖(`decision-31`) | 에이전트 신호 검증(`GF-130`) |
| 이력 보존 | 한 번 남긴 기록은 다시 쓰지 않음(append-only, `decision-24`) | 이 저장소의 GitHub 설정: 머지 커밋만 허용, `main` force push·삭제 금지(`doc-20`). 컨슈머는 `doc-20` 참고해 직접 설정 | 로컬 훅 강제(`DRAFT-18`), 지속적 통합(CI) 트레일러 검사(`DRAFT-19`) |

- **개념 대응**: 용어로 말하면 `trail`(감사 추적)이 세 기둥 전체이고, `provenance`(출처 기록)가 두 번째 기둥입니다. `attestation`(서명된 증명)은 아직 구현하지 않았고, `audit`(사후 검사)은 커밋 시점 검사까지만 구현했습니다. 상세 구현 위치는 [개념 지도(`doc-21`)](<../backlog/docs/doc-21 - 개념-지도-—-trail·provenance·attestation·audit이-어디에-구현돼-있나.md>)를 참고하십시오.
- **기둥 간 의존성**: 이력이 다시 쓰이면 트레일러가 자기 커밋에 대해 거짓이 되고, 기록할 내용이 정형화돼 있지 않으면 지킬 가치가 줄어듭니다. 로컬 훅은 `rebase`·`amend` 같은 로컬 재작성을 막지 못하며, 다시 쓴 이력이 `main`에 force push되는 것은 원격 설정이 거부합니다. 웹 사용자 인터페이스(UI) 커밋과 트레일러 사후 검사는 지속적 통합(CI)으로 확장할 계획입니다(`DRAFT-19`).
- **언어별 린트 제외**: 언어별 린트는 다루지 않습니다(`decision-23`). 세 기둥 어디에도 속하지 않고 컨슈머에게 `npm`/`ruff`/`clang-format` 같은 언어 도구를 전제하게 만들기 때문입니다. 언어 검사는 지속적 통합(CI)에서 실행하며, 다른 도구의 훅과는 대상 저장소의 `.githooks/`에서 플러그인으로 공존합니다(`decision-32`).
- **이름 변천 및 하위 호환 키**: 저장소 이름은 `git-format` → `git-logbook` → `git-trail` → `coding-agent-git-commit-tool` 순으로 변경되었습니다(`decision-25`, `decision-26`, `decision-29`). 설정 키와 파일명(`gitformat.*`, `gitformat.conf`, `.gitformat-*`)은 기존 설치 호환성을 위해 이전 이름을 유지합니다(`GF-133`).
- **구성 요소**: Python 3 표준 라이브러리 훅([`hooks/prepare-commit-msg`](../hooks/prepare-commit-msg)) + 설정 파일([`hooks/gitformat.conf`](../hooks/gitformat.conf)) + POSIX `sh` 설치 스크립트([`install.sh`](../install.sh)) + 대상 저장소에 복사하는 `.githooks` 템플릿([`githooks/`](../githooks/))으로 구성됩니다(`decision-16`).

---

## 6. 필요조건과 실행 환경 제약

- `git`
- `PATH`의 `git-commit-tool`(이 클론의 `install.sh`를 가리키는 심볼릭 링크) — `.githooks` 플러그인이 이 이름으로 훅을 호출합니다. 없으면 경고 출력 후 검사를 건너뜁니다(`decision-32`).
- `python3` — 훅이 Python 3 표준 라이브러리로 작성되어 설치할 외부 패키지는 없으나, 훅이 실행되는 시점의 `PATH`에서 `python3`를 찾을 수 있어야 합니다(`decision-16`).

| 훅 | `python3`가 `PATH`에 없을 때 동작 |
| :--- | :--- |
| `prepare-commit-msg` | 훅이 실패(종료 코드 1)하고 `git`이 커밋을 즉시 차단하는 안전한 실패(Fail-Closed) |

그래픽 사용자 인터페이스(GUI) `git` 클라이언트(SourceTree, GitHub Desktop, 통합 개발 환경 내장 `git` 패널)는 셸 프로파일(`.zshrc` 등)을 거치지 않고 운영체제 최소 `PATH`만 물려받는 경우가 흔합니다. 최신 macOS는 `/usr/bin/python3`를 기본 내장하지 않으므로 Homebrew나 `pyenv`로 설치한 `python3`가 이런 환경에서 보이지 않을 수 있습니다.

`install.sh`는 설치 시점에 `python3` 존재를 확인하지만, 이는 보통 `PATH`가 풍부한 터미널 시점만 보장하며 그래픽 클라이언트 실행 시점의 좁은 `PATH`까지 보장하지는 못합니다. 이 한계는 코드로 우회하지 않고 알려진 제약으로 둡니다(`decision-16`).

---

## 7. 설치 및 마이그레이션

### 7.1 대상 저장소에 설치하기

훅은 대상 저장소에 커밋되는 `.githooks/`에 배치합니다(`core.hooksPath=.githooks`, `decision-32`). `core.hooksPath`는 디렉터리 하나만 가리키므로, 훅마다 공용 디스패처를 두고 각 도구가 `<훅>.d/`에 한 줄짜리 플러그인으로 들어갑니다.

```text
<프로젝트>/.githooks/
  pre-commit                               공용 디스패처(POSIX sh)
  pre-commit.d/20-source-header            exec source-header hook pre-commit
  prepare-commit-msg                       공용 디스패처(pre-commit과 같은 파일)
  prepare-commit-msg.d/10-commit-format    exec git-commit-tool hook prepare-commit-msg "$@"
```

```sh
git clone https://github.com/coralstay/coding-agent-git-commit-tool.git ~/coding-agent-git-commit-tool
ln -s ~/coding-agent-git-commit-tool/install.sh ~/bin/git-commit-tool
cd ~/my-project
git-commit-tool
git add .githooks && git commit -m "[chore][hooks] .githooks 추가"
```

- **선택적 플러그인 설치**: 기존 저장소에는 플러그인을 골라 설치할 수 있습니다. 지원 이름은 `commit-format`, `source-header`이며 쉼표로 이어 여러 개를 지정할 수 있습니다. 옵션을 생략하면 둘 다 설치하고, 알 수 없는 이름이면 아무것도 쓰지 않고 실패합니다. `migrate`도 동일한 `--plugins` 옵션을 받습니다(`git-commit-tool migrate --plugins source-header ~/my-project`). 이미 존재하는 플러그인 파일은 선택하지 않아도 삭제하지 않습니다.

  ```sh
  cd ~/existing-project
  git-commit-tool --plugins source-header
  ```

- **필수 링크 이름**: 플러그인은 `PATH`의 `git-commit-tool`을 호출하고, `git-commit-tool`(= `install.sh`)이 자기 클론의 `hooks/prepare-commit-msg`를 실행합니다. 따라서 반드시 `install.sh`를 **`git-commit-tool`** 이름으로 `PATH`에 두어야 합니다.
- **디스패처 실행 규칙**: 디스패처는 `<훅>.d/*`를 이름순으로 실행하며 하나라도 실패하면 해당 종료 코드로 즉시 중단합니다. 플러그인이 호출하는 명령이 `PATH`에 없으면(다른 머신 등) 경고만 출력하고 건너뛰며, 이 경우 강제는 지속적 통합(CI)이 담당합니다. 단, `git-commit-tool`이 있는데 `python3`가 없으면 커밋이 차단됩니다.
- **충돌 방지 및 멱등성**: 이미 다른 `core.hooksPath`가 설정되어 있거나 `.git/hooks/`에 심볼릭 링크가 아닌 일반 훅 파일이 있으면 설치가 아무것도 쓰지 않고 중단합니다. 기존 훅을 `.githooks/<훅>.d/` 플러그인으로 옮긴 뒤 다시 실행하십시오. 여러 번 실행해도 결과가 같으며, 사용자가 직접 수정한 `.githooks/` 파일은 덮어쓰지 않습니다.

### 7.2 예전 방식으로 설치한 저장소 마이그레이션

이전 `install.sh`는 `core.hooksPath`를 클론의 `hooks/`로 직접 지정했습니다(`decision-2`). 해당 방식으로 설치된 저장소는 아래 명령으로 `.githooks/` 구조로 옮깁니다.

```sh
git-commit-tool migrate ~/my-project
git -C ~/my-project add .githooks
```

이전 `install.sh --global`(전역 `init.templateDir`) 방식은 폐지했습니다(`decision-32`). 새 저장소마다 `git-commit-tool`을 한 번 실행하고, 이전에 설정한 전역 값은 아래 명령으로 해제합니다.

```sh
git config --global --unset init.templateDir
```

---

## 8. 명령줄 인터페이스(CLI) 계약 및 설정 키

[`install.sh`](../install.sh)(`PATH` 등록명 `git-commit-tool`, 버전 `1.0.0`)의 하위 명령·옵션·종료 코드·환경변수 계약입니다.

### 8.1 하위 명령

| 명령 | 형식 | 역할 |
| :--- | :--- | :--- |
| `install` (기본값) | `git-commit-tool [install] [--plugins 이름,...] [--dry-run] [--format text\|json] [--json] [repo-dir]` | 대상 `git` 저장소에 `.githooks/` 디스패처·플러그인 배치 및 `core.hooksPath=.githooks`, `commit.template` 설정 |
| `status` | `git-commit-tool status [--format text\|json] [--json] [repo-dir]` | 대상 저장소의 `.githooks` 및 `core.hooksPath` 설치 상태를 읽기 전용으로 점검 |
| `migrate` | `git-commit-tool migrate [--plugins 이름,...] [repo-dir]` | 이전 `core.hooksPath=<클론>/hooks` 설치를 `.githooks/` 구조로 이전 |
| `hook` | `git-commit-tool hook prepare-commit-msg <훅 인자...>` | `.githooks/prepare-commit-msg.d/10-commit-format` 플러그인이 호출하는 내부 진입점 |

### 8.2 옵션 · 종료 코드 · 환경변수

| 구분 | 이름 | 의미 |
| :--- | :--- | :--- |
| 옵션 | `-h`, `--help` | 도움말 출력 후 종료 |
| 옵션 | `-V`, `--version` | 도구 이름과 SemVer 버전(`1.0.0`) 한 줄 출력 |
| 옵션 | `--plugins 이름,...` | 설치할 플러그인 선택(`commit-format`, `source-header`, 생략 시 전체) |
| 옵션 | `--dry-run` | 파일·설정을 변경하지 않고 점검 결과만 출력 |
| 옵션 | `--format text\|json`, `--json` | 텍스트 또는 `RFC 8259` JSON 파이프 봉투 출력 |
| 종료 코드 | `0` | 정상 완료 또는 점검 통과 |
| 종료 코드 | `1` | 대상 저장소 오류 또는 설치·점검 실패 |
| 종료 코드 | `2` | 알 수 없는 옵션 또는 인자 오류 |
| 환경변수 | `NO_COLOR` | 비어 있지 않은 값 설정 시 ANSI 제어문자 출력 금지 |
| 환경변수 | `AI_AGENT`, `CLAUDE_CODE_SESSION_ID` | `prepare-commit-msg`가 인공지능 도구·버전 및 Claude Code 세션 트랜스크립트(`message.model`) 판별에 참조 |

### 8.3 설정 레이어 (`hooks/gitformat.conf` 및 `git config`)

| 계층 | 위치 | 주요 키 |
| :--- | :--- | :--- |
| 내부 기본값 | [`hooks/gitformat.conf`](../hooks/gitformat.conf) | `gitformat.taskPrefixDefault`(`GF`), `gitformat.branchExempt`(`main`, `master`, `develop`, `release/*`), `gitformat.aiToolClaudeCode`, `gitformat.coAuthoredBy`, `gitformat.knownModel`, `gitformat.type`, `gitformat.subjectMaxLength`(`50`), `gitformat.bodyLineMaxLength`(`72`), `[gitformat "trailer"]` 키 이름 |
| 저장소 오버라이드 | 대상 저장소 로컬·전역 `git config` | `gitformat.taskPrefix`, `gitformat.branchExempt`(기본값에 추가), `gitformat.aiModel` |

---

## 9. 관련 문서 및 라이선스 상세

- **개념 지도**: `trail`·`provenance`·`attestation`·`audit` 구현 위치와 빈 곳은 [개념 지도(`doc-21`)](<../backlog/docs/doc-21 - 개념-지도-—-trail·provenance·attestation·audit이-어디에-구현돼-있나.md>)에 정리되어 있습니다.
- **설계 문서**: 시스템 구성([`design/3-아키텍처-설계서/01-시스템-구성.md`](../design/3-아키텍처-설계서/01-시스템-구성.md)), 불변 원칙([`design/1-제안서/02-원칙.md`](../design/1-제안서/02-원칙.md)), 참고 문헌([`design/부록-참고-문헌.md`](../design/부록-참고-문헌.md)), 전체 설계 목차([`design/README.md`](../design/README.md)).
- **백로그 조회**: 설치 상세·커밋 메시지 규칙 전문·인공지능 귀속 트레일러 표·커스터마이즈·주의점은 `backlog doc list`, 설계 배경과 결정 이유는 `backlog decision list`, 작업 진행 상황은 `backlog board`에서 확인할 수 있습니다.
- **라이선스**: GNU Affero General Public License v3.0 only (`AGPL-3.0-only`, 전문: [`LICENSE`](../LICENSE), [GNU AGPL-3.0 원문](https://www.gnu.org/licenses/agpl-3.0.html)). 외부 문서를 원문 그대로 저장소에 복제(vendoring)하지 않습니다(`decision-14`).
  - **상용 라이선스**: 저작권자가 단독이므로 듀얼 라이선스가 가능합니다. AGPL 조건(네트워크 서비스 제공 시 수정 소스 공개)이 맞지 않는 상용 사용은 이 저장소의 GitHub Issue로 별도 협의합니다.
  - **기여 조건**: 듀얼 라이선스 유지를 위해, 기여자는 자신의 기여를 `AGPL-3.0-only`와 상용 라이선스 양쪽으로 배포할 권리를 저작권자에게 허여하는 데 동의한 것으로 봅니다.
  - **이전 배포 스냅샷**: 커밋 `a7a57e1` 시점까지는 MIT 라이선스로 배포되었으며 해당 스냅샷은 계속 MIT로 유지됩니다.
