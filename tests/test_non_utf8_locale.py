# ---
# title: test_non_utf8_locale
# description: UTF-8 로케일이 없는 환경에서도 훅의 한국어 출력이 깨지지 않는지 검증하는 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
# [왜] 지키는 동작: UTF-8 로케일이 없는 환경에서도 훅의 한국어 출력이 깨지지 않는지 검증하는 테스트. 이 동작이 깨지면 에이전트 커밋의 형식 · 트레일러가 조용히 망가지므로, 훅 · 설치를
#   바꿀 때 기계로 지키려고 만들었다.
# [동작] 준비: tests/isolated_repo.py 로 훅이 연결된 임시 git 저장소 → 실행: 실제 git commit(또는 install · migrate)을 subprocess 로 →
#   단언: 종료 코드 · 커밋 메시지 · 트레일러 · 설정 값
# [확인] 이 파일 자체 — 테스트 4개. 2026-12-04 pytest 통과(152 passed, GF-152 Notes).
# [한계] 임시 저장소에서 실제 git 으로 블랙박스 검사한다 — Claude Code 세션 안에서의 실제 커밋 흐름은 덮지 않는다.
"""로케일이 UTF-8을 제공하지 않는 환경에서 훅이 한국어를 출력할 때의 동작을 본다.

구 robustness-locale.bats(GF-116, decision-16). sh 시절의 LC_ALL=C.UTF-8
하드코딩(GF-83)은 Python 전환으로 사라졌지만, 같은 위험이 "Python의 출력 인코딩"으로
옮겨왔다.

재현 조건: LC_ALL=C에 PYTHONCOERCECLOCALE=0(PEP 538 로케일 강제 변환 끄기) +
PYTHONUTF8=0(PEP 540 UTF-8 모드 끄기). musl/Alpine처럼 C.UTF-8이 없는 환경에서 Python이
ascii stdout으로 떨어지는 상태를 로컬에서 만들어내기 위한 것이다 — 실제 그런 컨테이너를
CI에 두지 않고도 같은 실패 모드를 고정할 수 있다.

폴백 전에는 checks/python.py의 "ruff/flake8을 찾을 수 없어 건너뜀"(무해해야 하는
경로!)에서 UnicodeEncodeError가 나 커밋이 트레이스백과 함께 막혔다. stdout은 기본
errors="strict"라 죽고, stderr은 기본 errors="backslashreplace"라 죽지는 않지만 한국어가
\\uXXXX 이스케이프로 깨져 읽을 수 없었다.

GF-135에서 언어별 검사가 제거되며 **stdout 경로를 재현할 수단이 없어졌다** — 남은 훅은
한국어를 stderr로만 출력한다(거부 메시지). 그래서 stdout 케이스는 지웠고, 아래
stderr 케이스들이 폴백을 고정한다. 훅의 UTF-8 preamble은 stdout도 함께 재설정한 채로
두는데, 이 저장소의 다른 공유 블록과 같이 훅 3개에 byte-identical하게 있어야 하는
블록이기 때문이다(decision-16).
"""

import unittest

from isolated_repo import IsolatedRepoTestCase

BROKEN_LOCALE = {"LC_ALL": "C", "PYTHONCOERCECLOCALE": "0", "PYTHONUTF8": "0"}  # ---- 1


class NonUtf8LocaleTest(IsolatedRepoTestCase):
    def commit_with_broken_locale(self, message, **overrides):
        return self.commit(message, env={**BROKEN_LOCALE, **overrides})

    # ── 통과 경로: 죽지 않고 커밋이 통과한다 ────────────────────────

    def test_정상_커밋이_로케일_때문에_막히지_않는다(self):
        """[GF-116] 로케일이 UTF-8이 아니어도 정상 커밋이 트레이스백 없이 통과한다

        GF-135 전에는 이 자리에서 언어별 검사의 한국어 '건너뜀' 메시지(stdout)로
        인코딩 폴백을 확인했다. 검사가 사라져 그 메시지가 없어졌으므로, 이제는 훅
        전체를 태워도 인코딩 때문에 죽지 않는다는 사실만 본다.
        """
        self.write("a.txt", "hi\n")
        self.git_ok("add", "a.txt")

        result = self.commit_with_broken_locale("[feat] non-utf8 locale must not block")

        self.assertAccepted(result)
        self.assertEqual(1, self.commit_count())
        self.assertNotIn("UnicodeEncodeError", result.output)
        self.assertNotIn("Traceback", result.output)  # ---- 2

    # ── stderr 경로: 거부 메시지가 읽을 수 있는 한국어여야 한다 ─────

    def test_거부_메시지가_깨지지_않는다(self):
        """[GF-116] 로케일이 UTF-8이 아니어도 prepare-commit-msg 거부 메시지가 깨지지 않는다"""
        self.write("a.txt", "hi\n")
        self.git_ok("add", "a.txt")

        result = self.commit_with_broken_locale("bad message format")

        self.assertRejected(result)
        self.assertIn("커밋 메시지가 [type][subsystem] 형식이 아닙니다", result.output)  # ---- 3

    # ── 유니코드 길이 계산이 로케일과 무관해야 한다 ─────────────────

    def test_제목_길이를_코드포인트_단위로_센다(self):
        """[GF-116] 로케일이 UTF-8이 아니어도 제목 길이를 코드포인트 단위로 센다"""
        self.write("a.txt", "hi\n")
        self.git_ok("add", "a.txt")

        result = self.commit_with_broken_locale(  # ---- 4
            "[feat] 한글제목길이계산이로케일에영향받지않는다"
        )
        self.assertAccepted(result)
        self.assertEqual(1, self.commit_count())

    def test_50자를_넘는_한글_제목은_거부된다(self):
        """[GF-116] 로케일이 UTF-8이 아니어도 50자를 넘는 한글 제목은 거부된다"""
        self.write("a.txt", "hi\n")
        self.git_ok("add", "a.txt")

        result = self.commit_with_broken_locale(  # ---- 5
            "[feat] " + "가나다라마바사아자차카타파하" * 4
        )
        self.assertRejected(result)
        self.assertIn("제목이", result.output)
        self.assertRejected(self.git("rev-parse", "--verify", "-q", "HEAD"))  # ---- 6


if __name__ == "__main__":
    unittest.main()


# ======== 노트 ========
# 1 UTF-8을 제공하지 않는 환경을 로컬에서 재현
#   설명: LC_ALL=C에 PYTHONCOERCECLOCALE=0(PEP 538 로케일 강제 변환 끄기)과 PYTHONUTF8=0(PEP 540 UTF-8 모드
#   끄기)을 더하면 musl/Alpine처럼 C.UTF-8이 없는 환경에서 Python이 ascii stdout으로 떨어지는 상태가 된다. 실제 그런 컨테이너를 CI에
#   두지 않고도 같은 실패 모드를 고정한다.
#   관련: GF-116, decision-16
#   개념: PEP 538 / PEP 540
# 2 트레이스백 없이 통과
#   설명: 폴백 전에는 한국어 '건너뜀' 메시지 출력에서 UnicodeEncodeError가 나 커밋이 트레이스백과 함께 막혔다. stdout은 기본
#   errors=strict라 죽고 stderr은 backslashreplace라 죽지는 않지만 한국어가 \uXXXX로 깨졌다. 훅 전체를 태워도 인코딩 때문에 죽지
#   않는다는 사실을 본다.
#   관련: GF-116, GF-135
#   개념: errors=strict / backslashreplace
# 3 읽을 수 있는 한국어와 일치 = 이스케이프되지 않았다
#   설명: 폴백 전에는 이 메시지가 \uXXXX 이스케이프로 떨어져 이 단언이 실패했다. 사람이 읽을 수 있는 한국어와 일치한다는 것 자체가 이스케이프되지 않았다는
#   증명이다.
#   관련: hooks/prepare-commit-msg(UTF-8 preamble)
# 4 바이트가 아니라 코드포인트로 센다
#   설명: 한글 27자(67바이트)는 바이트로 셌다면 50자 제한에 걸려 거부된다(GF-83). 로케일이 깨져도 코드포인트 단위로 세므로 통과해야 한다.
#   관련: GF-83, GF-116
#   개념: 코드포인트 vs 바이트
# 5 63자 제목은 거부(2회 반복은 통과 경계)
#   설명: 14자x4 + '[feat] ' = 63자. 3회 반복은 49자로 제한에 걸리지 않는다(실측). 그래서 4회 반복이 거부되는 최소 사례다.
#   관련: GF-83
#   개념: 경계값
# 6 첫 커밋이라 HEAD가 없음을 직접 본다
#   설명: HEAD가 아직 없으므로 before 해시 비교 대신 rev-parse --verify의 실패로 커밋 객체의 부재를 확인한다.
