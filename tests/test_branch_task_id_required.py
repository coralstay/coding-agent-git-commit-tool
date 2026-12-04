# ---
# title: test_branch_task_id_required
# description: prepare-commit-msg가 브랜치명의 Task-Id 패턴이 없는 커밋을 거부하는지 검증하는 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
# [왜] 지키는 동작: prepare-commit-msg가 브랜치명의 Task-Id 패턴이 없는 커밋을 거부하는지 검증하는 테스트. 이 동작이 깨지면 에이전트 커밋의 형식 · 트레일러가 조용히
#   망가지므로, 훅 · 설치를 바꿀 때 기계로 지키려고 만들었다.
# [동작] 준비: tests/isolated_repo.py 로 훅이 연결된 임시 git 저장소 → 실행: 실제 git commit(또는 install · migrate)을 subprocess 로 →
#   단언: 종료 코드 · 커밋 메시지 · 트레일러 · 설정 값
# [확인] 이 파일 자체 — 테스트 7개. 2026-12-04 pytest 통과(152 passed, GF-152 Notes).
# [한계] 임시 저장소에서 실제 git 으로 블랙박스 검사한다 — Claude Code 세션 안에서의 실제 커밋 흐름은 덮지 않는다.
"""prepare-commit-msg가 브랜치명의 Task-Id 패턴을 강제하는지 본다(decision-4).

구 robustness-commit-msg.bats(GF-23)의 브랜치 관련 케이스. <prefix>-<번호> 패턴이
없으면 예외 브랜치가 아닌 한 커밋을 거부한다. 예외 목록은 로컬 오버라이드와 내장
기본값의 합집합이어야 한다(GF-78).
"""

import unittest

from isolated_repo import IsolatedRepoTestCase


class BranchTaskIdTest(IsolatedRepoTestCase):
    def setUp(self):
        super().setUp()
        self.write("a.txt", "hi\n")
        self.git_ok("add", "a.txt")

    # ── 경계값분석: task 번호 0·거대값, 매우 긴 브랜치명 ────────────

    def test_번호가_0이어도_통과한다(self):
        """[경계값] Task-Id 번호가 0이어도 브랜치 패턴은 통과한다"""
        self.git_ok("checkout", "-q", "-b", "GF-0-zero")
        self.assertAccepted(self.commit("[feat] zero task id"))

    def test_번호가_매우_커도_통과한다(self):
        """[경계값] Task-Id 번호가 매우 커도 브랜치 패턴은 통과한다"""
        self.git_ok("checkout", "-q", "-b", "GF-99999999999999999999-huge")
        self.assertAccepted(self.commit("[feat] huge task id"))

    def test_매우_긴_브랜치명도_패턴만_있으면_통과한다(self):
        """[경계값] 매우 긴 브랜치명도 Task-Id 패턴만 있으면 통과한다"""
        self.git_ok("checkout", "-q", "-b", "GF-1-" + "x" * 200)
        self.assertAccepted(self.commit("[feat] long branch"))

    def test_Task_Id_없는_non_exempt_브랜치는_거부된다(self):
        """[경계값] Task-Id 없는 non-exempt 브랜치는 거부된다"""
        self.git_ok("checkout", "-q", "-b", "no-task-id-here")
        self.assertRejected(self.commit("[feat] missing task id"))  # ---- 1

    # ── branchExempt --add 시 기본 예외 유실 회귀 방지 (GF-78) ──────

    def test_add해도_기본_예외_브랜치는_유지된다(self):
        """[GF-78] branchExempt를 --add해도 기본 예외 브랜치(main)는 유지된다"""
        self.git_ok("config", "--add", "gitformat.branchExempt", "hotfix/*")
        self.git_ok("checkout", "-q", "-B", "main")  # ---- 2
        self.assertAccepted(self.commit("[feat] main after add"))  # ---- 3

    def test_add한_패턴도_예외로_동작한다(self):
        """[GF-78] branchExempt로 --add한 패턴도 예외로 동작한다"""
        self.git_ok("config", "--add", "gitformat.branchExempt", "hotfix/*")
        self.git_ok("checkout", "-q", "-b", "hotfix/urgent")
        self.assertAccepted(self.commit("[feat] added exempt pattern"))

    def test_add해도_Task_Id_없는_다른_브랜치는_거부된다(self):
        """[GF-78] branchExempt를 --add해도 Task-Id 없는 다른 브랜치는 여전히 거부된다"""
        self.git_ok("config", "--add", "gitformat.branchExempt", "hotfix/*")
        self.git_ok("checkout", "-q", "-b", "unrelated-branch")
        self.assertRejected(self.commit("[feat] still rejected"))  # ---- 4


if __name__ == "__main__":
    unittest.main()


# ======== 노트 ========
# 1 Task-Id 없는 브랜치는 거부(fail-closed)
#   설명: 예외 브랜치가 아닌데 <prefix>-<번호> 패턴이 없으면 커밋을 거부한다. 패턴을 못 읽으면 통과시키는 쪽이 아니라 막는 쪽이 기본이다.
#   관련: decision-4, hooks/prepare-commit-msg
#   개념: fail-closed
# 2 이미 main일 수도 있어 -B로 강제 전환
#   설명: git init 기본 브랜치 이름이 환경에 따라 달라 이미 main일 수 있다. -b 대신 -B(강제 생성/전환)를 써서 환경에 상관없이 동작하게 한다.
# 3 --add해도 기본 예외 브랜치(main)가 유지됨
#   설명: 로컬 오버라이드를 --add로 얹을 때 내장 기본 예외가 유실되던 회귀를 막는다. 예외 목록은 로컬 오버라이드와 내장 기본값의 합집합이어야 한다.
#   관련: GF-78
#   개념: 합집합 의미론(회귀 방지)
# 4 --add 뒤에도 다른 브랜치는 여전히 거부
#   설명: 예외를 하나 추가했다고 검사가 느슨해지면 안 된다. 추가한 패턴과 무관한 브랜치는 계속 거부돼야 한다.
#   관련: GF-78
