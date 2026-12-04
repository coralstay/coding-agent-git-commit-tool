# ---
# title: test_python3_missing
# description: PATH에 python3이 없을 때 훅이 커밋을 막고 원인을 드러내는지 검증하는 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
# [왜] 지키는 동작: PATH에 python3이 없을 때 훅이 커밋을 막고 원인을 드러내는지 검증하는 테스트. 이 동작이 깨지면 에이전트 커밋의 형식 · 트레일러가 조용히 망가지므로, 훅 · 설치를
#   바꿀 때 기계로 지키려고 만들었다.
# [동작] 준비: tests/isolated_repo.py 로 훅이 연결된 임시 git 저장소 → 실행: 실제 git commit(또는 install · migrate)을 subprocess 로 →
#   단언: 종료 코드 · 커밋 메시지 · 트레일러 · 설정 값
# [확인] 이 파일 자체 — 테스트 1개. 2026-12-04 pytest 통과(152 passed, GF-152 Notes).
# [한계] 임시 저장소에서 실제 git 으로 블랙박스 검사한다 — Claude Code 세션 안에서의 실제 커밋 흐름은 덮지 않는다.
"""훅이 실행되는 시점의 PATH에 python3이 없을 때의 동작을 본다(구 robustness-python-path.bats).

GF-113, decision-16: sh 시절에는 없던 실패 모드라 "sh/Python 동일성 재검증"이 아니라
신규 동작 검증이다. 커밋 객체를 만들기 전에 도는 훅은 python3이 없으면 커밋을 막는다는
것을 확인한다. GF-128 전에는 post-commit이 실패해 커밋은 남고 트레일러만 조용히 빠지는
비대칭 경로도 여기서 고정했지만, post-commit이 삭제되고 트레일러 삽입이
prepare-commit-msg로 옮겨와 그 경로가 없어졌다 — 이제 python3 부재는 언제나 드러나는
실패다(decision-18 "대가와 한계").

python3은 **자식 프로세스의 환경변수에서만** 지운다 — 러너 자신은 계속 자기 python3로
돌아간다(GF-124 AC #7). bats 판은 PATH를 셸 변수로 다뤄 같은 효과를 냈지만, 러너와
피험체가 같은 셸 상태를 공유해 실수로 새어나갈 여지가 있었다.
"""

import unittest

from isolated_repo import IsolatedRepoTestCase


class Python3MissingTest(IsolatedRepoTestCase):
    def setUp(self):
        super().setUp()
        self.shadow_path = self.path_without("python3")  # ---- 1
        self.no_python = {"PATH": str(self.shadow_path)}

    def baseline_commit(self):
        self.write("base.txt", "base\n")
        self.git_ok("add", "base.txt")
        self.commit_ok("[feat] baseline commit")
        return self.head_hash()

    # ── prepare-commit-msg: 커밋이 실제로 막힌다 ──────────────────────

    def test_prepare_commit_msg가_실패해_커밋_객체가_안_만들어진다(self):
        """[GF-113] python3이 없으면 prepare-commit-msg가 실패해 커밋 객체가 만들어지지 않는다

        GF-126까지는 이 자리에서 pre-commit이 먼저 실패했다. pre-commit이 삭제돼
        맨 앞 훅이 prepare-commit-msg로 바뀌었을 뿐, "커밋 객체가 만들어지지 않는다"는
        단언은 그대로다.
        """
        before = self.baseline_commit()

        self.write("a.txt", "hi\n")
        self.git_ok("add", "a.txt")
        result = self.commit("[feat] blocked by missing python3", env=self.no_python)
        self.assertRejected(result)
        self.assertIn("python3", result.output)  # ---- 2

        self.assertEqual(before, self.head_hash())  # ---- 3
        self.assertEqual(1, self.commit_count())


if __name__ == "__main__":
    unittest.main()


# ======== 노트 ========
# 1 섀도 PATH 자체가 검증됨
#   설명: path_without()이 python3만 정확히 가려졌고 git은 살아 있다는 것을 이미 단언한다. 그래서 여기서는 환경 가정을 다시 검사하지 않는다.
#   관련: tests/isolated_repo.py(path_without)
#   개념: 섀도 PATH
# 2 python3 부재가 원인으로 드러남
#   설명: python3이 없을 때 커밋이 막히되 출력에 python3이 언급돼야 원인을 알 수 있다. 조용한 실패가 아니라 언제나 드러나는 실패다.
#   관련: GF-113, decision-16, decision-18
#   개념: fail-closed
# 3 커밋 객체가 정말 안 생겼는지 확인
#   설명: 종료 코드만 보면 안 된다. HEAD가 기준 커밋 그대로이고 커밋 수가 1인지 확인한다.
