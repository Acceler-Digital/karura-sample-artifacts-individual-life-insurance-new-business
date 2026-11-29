"""Stopフック: Claudeが応答を終えるとき、C4モデル レベル2の図につながっていない線と箱が無いかを確かめる。

SKILL.mdのfrontmatterから呼ぶため、スキルを呼んだあとのセッションでだけ動く。

- 図がまだ無ければ、何もしない
- 問題があれば、終了コード2で止め、問題の一覧をClaudeに渡して直させる
- 止めたあとも問題が残っていれば(stop_hook_active)、もう止めずに、利用者に警告を見せて終える
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
REPO_ROOT = SKILL_DIR.parents[2]
DIAGRAM = REPO_ROOT / "docs" / "D3.system-design" / "c4-level2-container.drawio.svg"
FINDER = SKILL_DIR / "find-unconnected-lines-and-boxes.py"

BLOCK = 2  # Stopフックで、Claudeを止めずに作業を続けさせる終了コード


def find_problems() -> str | None:
    """問題があれば、その一覧の文を返す。問題が無ければNoneを返す"""
    result = subprocess.run([sys.executable, str(FINDER), str(DIAGRAM)],
                            capture_output=True, text=True)
    if result.returncode == 0:
        return None
    return (result.stdout + result.stderr).strip()


def main() -> int:
    hook_input = json.load(sys.stdin)
    if not DIAGRAM.exists():
        return 0
    problems = find_problems()
    if problems is None:
        return 0

    if hook_input.get("stop_hook_active"):
        warning = f"C4モデル レベル2の図に、直しきれていない問題が残っています。\n{problems}"
        print(json.dumps({"systemMessage": warning}, ensure_ascii=False))
        return 0
    print(f"C4モデル レベル2の図に問題があります。直してから終えてください。\n{problems}",
          file=sys.stderr)
    return BLOCK


if __name__ == "__main__":
    sys.exit(main())
