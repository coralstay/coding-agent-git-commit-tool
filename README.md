# coding-agent-git-commit-tool

- **소개**: 코딩 에이전트와 사람이 남기는 `git` 커밋의 제목·본문·태스크 브랜치 규칙을 `prepare-commit-msg` 단계에서 검증하고, 통과한 커밋에 `Task-Id`·`AI-Agent`·`Co-Authored-By`·`Hooks-Commit`·`Signed-off-by` 출처 트레일러를 자동 부착하는 `git` 훅 및 설치 도구입니다.
- **실측 · 특징**: Python 3 표준 라이브러리 전용 단일 훅([`hooks/prepare-commit-msg`](hooks/prepare-commit-msg))과 POSIX `sh` 설치 스크립트([`install.sh`](install.sh))로 외부 패키지 의존성이 없으며, `core.hooksPath=.githooks` 플러그인 디스패처 구조와 `git interpret-trailers` 내장 기능만 사용합니다. 토큰·툴콜 계량과 언어별 린트는 의도적으로 제외했습니다.
- **설치 · CLI**: `PATH`에 `git-commit-tool`로 링크 후 `git-commit-tool [install|status|migrate|hook]` 실행 · [상세 가이드 및 CLI 계약 (`docs/GUIDE.md`)](docs/GUIDE.md)
- **설계 · 운영 문서**: [시스템 구성 (`01-시스템-구성.md`)](design/3-아키텍처-설계서/01-시스템-구성.md) · [상세 가이드 · CLI 계약 (`GUIDE.md`)](docs/GUIDE.md) · [훅 정책 (`hooks/readme.md`)](hooks/readme.md) · [보안 · 신뢰 원칙 (`02-원칙.md`)](design/1-제안서/02-원칙.md) · [지속적 통합 (`test.yml`)](.github/workflows/test.yml) · [설계 목차 (`design/README.md`)](design/README.md)
- **실측 · 근거**: [검증 리포트 (`VERIFICATION.md`)](docs/docsync/VERIFICATION.md) · [참고 문헌 (`부록-참고-문헌.md`)](design/부록-참고-문헌.md) · [개념 지도 (`doc-21`)](<backlog/docs/doc-21 - 개념-지도-—-trail·provenance·attestation·audit이-어디에-구현돼-있나.md>)

---

## 1. 핵심 구조

```mermaid
flowchart LR
    Commit["git commit -m / -F"] --> Dispatch[".githooks/prepare-commit-msg<br/>공용 POSIX sh 디스패처"]
    Dispatch --> Plugin["prepare-commit-msg.d/10-commit-format<br/>git-commit-tool hook prepare-commit-msg"]
    Plugin --> Hook["hooks/prepare-commit-msg (Python 3 stdlib)<br/>재생·병합 면제 · 에디터 차단 · 형식·브랜치·모델 검증"]
    Hook -->|"통과"| Trailer["git interpret-trailers --in-place<br/>Task-Id · AI-Agent · Co-Authored-By · Hooks-Commit / Signed-off-by"]
    Hook -->|"위반"| Reject["커밋 즉시 거부 (Fail-Closed, --no-verify 우회 불가)"]
```

| 구성 요소 | 경로 | 역할 |
| :--- | :--- | :--- |
| **커밋 훅 엔진** | [`hooks/prepare-commit-msg`](hooks/prepare-commit-msg) | 커밋 객체 생성 전 메시지 형식(`[type][subsystem] 설명` 50자·본문 72자), `Fixes` 해시 실재, 브랜치 태스크 번호, 비-Claude-Code 모델 게이트를 검증하고 트레일러 삽입 |
| **내부 기본값 설정** | [`hooks/gitformat.conf`](hooks/gitformat.conf) | 허용 `type` 11종, 길이 제한, 등록 트레일러 키, 예외 브랜치(`main`·`master`·`develop`·`release/*`), 알려진 모델 화이트리스트 저장(`git config --file` 로드) |
| **설치 · CLI 진입점** | [`install.sh`](install.sh) | `git-commit-tool` 명령(`install`·`status`·`migrate`·`hook`, `--plugins`·`--dry-run`·`--json`)으로 `.githooks/` 배치 및 `core.hooksPath=.githooks` 설정 |
| **공용 훅 템플릿** | [`githooks/`](githooks/) | 대상 저장소에 복사되는 `pre-commit`·`prepare-commit-msg` 공용 디스패처와 플러그인(`10-commit-format`, `20-source-header`) |

### 커밋 결과 요약

```text
[docs][backlog] DRAFT-18을 GF-136으로 승격

왜 바꿨는지 설명하는 본문. 한 줄 72자 이내.

Task-Id: GF-136
AI-Agent: claude-code/2.1.267 (claude-opus-5)
Co-Authored-By: Claude <noreply@anthropic.com>
Hooks-Commit: c828491
```

사람 커밋(인공지능 도구 미감지)에는 `AI-Agent`·`Co-Authored-By` 대신 `Signed-off-by`가 부착됩니다. 각 필드 규칙, 트레일러 신뢰 수준, 폐지된 트레일러 및 훅 생애주기 전문은 [`docs/GUIDE.md`](docs/GUIDE.md)에 수록했습니다.

---

## 2. 저장소 구조

```text
coding-agent-git-commit-tool/
├── hooks/                     # Python 3 표준 라이브러리 훅(prepare-commit-msg)과 내부 기본값(gitformat.conf)
├── githooks/                  # 대상 저장소 배포용 .githooks 공용 디스패처 및 플러그인(10-commit-format, 20-source-header)
├── install.sh                 # POSIX sh 설치·상태 점검·마이그레이션·훅 진입점(PATH 등록명: git-commit-tool)
├── .gitmessage                # commit.template 연결용 표준 커밋 메시지 템플릿
├── template/                  # 구 init.templateDir 호환 디렉터리
├── tests/                     # Python unittest 표준 라이브러리 기반 격리 저장소 회귀 테스트 스위트
├── design/                    # 스펙 주도 설계 문서(제안서·요구사항·아키텍처·다이어그램·참고 문헌)
├── docs/                      # 상세 가이드(GUIDE.md) 및 docsync 결정론 검증 산출물(docs/docsync/)
├── .github/workflows/         # 개발용 지속적 통합 워크플로(test.yml: ShellCheck·ruff·unittest 이중 경로)
└── backlog/                   # 의사결정(decision), 참고 문서(doc), 태스크·초안 관리
```

---

## 3. 빠른 시작

필수 실행 환경은 `git`, `python3`(훅 실행 시점 `PATH` 노출 필요), `PATH`에 `git-commit-tool` 이름으로 연결한 `install.sh` 심볼릭 링크입니다.

```sh
git clone https://github.com/coralstay/coding-agent-git-commit-tool.git ~/coding-agent-git-commit-tool
ln -s ~/coding-agent-git-commit-tool/install.sh ~/bin/git-commit-tool
cd ~/my-project
git-commit-tool                                              # .githooks 설치 및 core.hooksPath=.githooks 설정
git-commit-tool status --json .                              # 설치 상태 읽기 전용 점검
git-commit-tool --plugins source-header                      # 필요한 플러그인만 선택 설치
git-commit-tool migrate ~/my-project                         # 구 core.hooksPath=hooks/ 설치 마이그레이션
python3 -m unittest discover -s ~/coding-agent-git-commit-tool/tests -v
```

---

## 4. 문서 지도

| 문서 | 경로 | 내용 |
| :--- | :--- | :--- |
| **상세 가이드 · CLI 계약** | [`docs/GUIDE.md`](docs/GUIDE.md) | 커밋 메시지 규칙, 트레일러 신뢰 수준, 훅 실행 순서, 3기둥 범위, 설치·플러그인·마이그레이션, CLI 옵션·종료 코드·설정 키 전문 |
| **시스템 아키텍처** | [`design/3-아키텍처-설계서/01-시스템-구성.md`](design/3-아키텍처-설계서/01-시스템-구성.md) | 구성 요소, 커밋 생애주기, 트레일러 요구사항 대응(`TRL-*`), 설정 레이어 |
| **훅 실행 정책** | [`hooks/readme.md`](hooks/readme.md) | `.githooks` 디스패처 호출 체인, `prepare-commit-msg` 4단계 동작, `gitformat.conf` 설계 |
| **보안 · 신뢰 원칙** | [`design/1-제안서/02-원칙.md`](design/1-제안서/02-원칙.md) | 단일 파일 감사 가능성, 검증 가능한 출처 원칙(`P4`·`P5`), 민감 정보 비기록 규칙(`P10`) |
| **지속적 통합 워크플로** | [`.github/workflows/test.yml`](.github/workflows/test.yml) | `ShellCheck`(`-s sh`), `ruff` 셔뱅 탐색 린트, 직접·`.githooks` 플러그인 이중 `unittest` 게이트 |
| **검증 리포트** | [`docs/docsync/VERIFICATION.md`](docs/docsync/VERIFICATION.md) | `docsync` 단일 사실 원장(`facts.v1.json`) 기반 기계 검증 리포트 |
| **참고 문헌 정본** | [`design/부록-참고-문헌.md`](design/부록-참고-문헌.md) | 이력 재작성 연구(`[C1]`), Linux 커널 메인테이너 규범(`[C2]`), Git 공식 매뉴얼(`[C3]`) |
| **설계 문서 목차** | [`design/README.md`](design/README.md) | 제안서·요구사항·아키텍처·구현 계획·결과 보고서 전체 색인 |
| **개념 지도** | [`backlog/docs/doc-21`](<backlog/docs/doc-21 - 개념-지도-—-trail·provenance·attestation·audit이-어디에-구현돼-있나.md>) | `trail`·`provenance`·`attestation`·`audit` 구현 위치 및 미구현 범위 |

---

## 5. 적용 경계 및 라이선스

- **의도적 제외 범위**: 토큰·툴콜 계량은 `git` 훅과 분리된 별도 컴포넌트 범위(`decision-31`)이며, 언어별 린트·빌드는 지속적 통합(CI)에 위임합니다(`decision-23`). 로컬 `rebase`·`amend` 차단이나 커밋 암호 서명(`attestation`)은 포함하지 않으며, 공개 이력 보호는 GitHub 원격 ruleset 설정(`doc-20`)과 병행합니다.
- **알려진 제약 및 검토 안내**: 빈 메시지 에디터 커밋은 차단하지만 `--amend`·`-e -m`처럼 내용이 채워진 뒤 에디터에서 수정한 결과는 재검증하지 않습니다. 그래픽 사용자 인터페이스(GUI) `git` 클라이언트는 최소 `PATH`만 상속해 `python3`를 못 찾을 수 있습니다(`decision-16`). 비-Claude-Code 도구의 모델명은 `gitformat.aiModel` 화이트리스트 검사만 수행합니다(`decision-15`). 이 저장소의 코드는 인공지능 코딩 에이전트(Claude Code)와 협업해 작성했으므로 적용 전 [`hooks/`](hooks/) 코드를 직접 검토하십시오.
- **라이선스**: 본 저장소는 GNU Affero General Public License v3.0 only (`AGPL-3.0-only`, [`LICENSE`](LICENSE))를 따르며 외부 문서를 원문 그대로 복제하지 않습니다(`decision-14`). 단독 저작권자의 상용 듀얼 라이선스 협의, 기여자 권리 허여 조건 및 `a7a57e1` 이전 MIT 스냅샷 안내는 [`docs/GUIDE.md`](docs/GUIDE.md)를 참고하십시오.
