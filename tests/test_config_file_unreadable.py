# ---
# title: test_config_file_unreadable
# description: gitformat.conf를 읽을 수 없을 때 훅과 install.sh가 즉시 멈추는지 검증하는 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
# [왜] 지키는 동작: gitformat.conf를 읽을 수 없을 때 훅과 install.sh가 즉시 멈추는지 검증하는 테스트. 이 동작이 깨지면 에이전트 커밋의 형식 · 트레일러가 조용히
#   망가지므로, 훅 · 설치를 바꿀 때 기계로 지키려고 만들었다.
# [동작] 준비: tests/isolated_repo.py 로 훅이 연결된 임시 git 저장소 → 실행: 실제 git commit(또는 install · migrate)을 subprocess 로 →
#   단언: 종료 코드 · 커밋 메시지 · 트레일러 · 설정 값
# [확인] 이 파일 자체 — 테스트 2개. 2026-12-04 pytest 통과(152 passed, GF-152 Notes).
# [한계] 임시 저장소에서 실제 git 으로 블랙박스 검사한다 — Claude Code 세션 안에서의 실제 커밋 흐름은 덮지 않는다.
"""gitformat.conf를 읽을 수 없을 때 각 파일이 즉시 멈추는지 본다(구 conf-guard.bats).

GF-76에서 CONF를 읽는 파일들에 "읽기 검증 가드"를 넣었고, GF-77에서 그 가드가 텍스트로
동일한지만 검증되던 것을 런타임 검증으로 바꿨다. conf가 깨진 상태에서 각 파일을 직접
실행해 exit 0이 아니고 명확한 에러 메시지가 나오는지 본다 — 빈 값으로 진행하면 원인을
알 수 없는 거부가 된다.

대상은 훅 prepare-commit-msg와 install.sh다. GF-135에서 checks/가 삭제되며 그 3개 파일의
가드 검증 케이스도 함께 사라졌고, GF-127에서 commit-msg가, GF-128에서 post-commit이
삭제되며 그 케이스도 사라졌다 — 검증할 파일 자체가 없어졌기 때문이지, 가드 정책이 바뀐
게 아니다.

진짜 저장소의 hooks/gitformat.conf는 절대 건드리지 않고, 매 테스트마다 hooks/를 임시
디렉터리에 복사해 그 사본의 conf만 깨뜨린다.
"""

import shutil
import unittest

from isolated_repo import (
    CONF_GUARD_MESSAGE,
    HOOKS_DIR,
    INSTALL_SH,
    IsolatedRepoTestCase,
)


class ConfigFileUnreadableTest(IsolatedRepoTestCase):
    def setUp(self):
        self.hooks_copy = self.copy_hooks()
        self.break_conf(self.hooks_copy)
        self.repo = self.make_repo(hooks_path=None)  # ---- 1

    def assertConfGuardFires(self, result):
        self.assertNotEqual(0, result.returncode, str(result))
        self.assertIn(CONF_GUARD_MESSAGE, result.output)  # ---- 2

    def test_prepare_commit_msg가_멈춘다(self):
        """prepare-commit-msg(python): conf가 깨지면 명확한 에러로 즉시 멈춘다"""
        msg_file = self.write("msgfile", "[feat] test\n")  # ---- 3
        self.assertConfGuardFires(
            self.python(self.hooks_copy / "prepare-commit-msg", msg_file)
        )

    def test_install_sh가_멈춘다(self):
        """install.sh: conf가 깨지면 명확한 에러로 즉시 멈춘다"""
        clone_copy = self.temp_dir(prefix="gitformat-clone-")
        shutil.copytree(HOOKS_DIR, clone_copy / "hooks")  # ---- 4
        (clone_copy / "install.sh").write_bytes(INSTALL_SH.read_bytes())
        self.break_conf(clone_copy / "hooks")
        self.assertConfGuardFires(
            self.run_cmd(["sh", clone_copy / "install.sh", self.repo])
        )


if __name__ == "__main__":
    unittest.main()


# ======== 노트 ========
# 1 hooksPath 없이 각 파일을 직접 실행
#   설명: 가드가 conf를 읽는 시점에 걸리는지만 보므로 core.hooksPath는 연결하지 않고 각 파일을 직접 실행한다.
# 2 conf가 깨지면 명확한 메시지로 즉시 멈춤
#   설명: 빈 값으로 진행하면 원인을 알 수 없는 거부가 되므로 종료 코드가 0이 아니고 가드 메시지가 출력에 있어야 한다.
#   관련: GF-76, GF-77, tests/isolated_repo.py(CONF_GUARD_MESSAGE)
#   개념: 읽기 검증 가드(fail-closed)
# 3 가드 검증 대상은 prepare-commit-msg 훅
#   설명: GF-126에서 pre-commit이 삭제되며 가드 검증 대상이 이 훅으로 옮겨왔다. 이 훅은 커밋 type 목록·길이 제한·트레일러 키를 conf에서
#   읽으므로 가드가 여전히 필요하다.
#   관련: GF-126
# 4 install.sh는 자기 옆의 hooks/를 읽는다
#   설명: 그래서 클론 구조(hooks/ + install.sh)를 임시 디렉터리에 그대로 흉내낸 뒤 그 사본의 conf만 깨뜨린다. 진짜
#   hooks/gitformat.conf는 건드리지 않는다.
#   관련: install.sh
