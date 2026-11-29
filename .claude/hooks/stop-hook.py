"""Stopフック: Claudeが応答を終えるとき、リポジトリ全体に効く確かめを行う入口。

.claude/settings.jsonから呼ぶため、どのセッションでも動く。

- sidebars.tsを、docs/配下の文書に合わせる(sync-sidebar-with-docs.py)
  - 書き換えたなら、足した登録と消した登録を利用者に見せる
  - Claudeが登録すべき文書が残っていれば、終了コード2で止め、一覧をClaudeに渡して登録させる
  - 止めたあとも残っていれば(stop_hook_active)、もう止めずに、利用者に警告を見せて終える
  - sidebars.tsを読めなければ、止めずに、利用者に警告を見せて終える
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent
SIDEBAR_SYNCER = HOOKS_DIR / "sync-sidebar-with-docs.py"

NEEDS_CLAUDE = 1  # sync-sidebar-with-docs.pyの終了コード: Claudeが登録すべき文書がある
BLOCK = 2  # Stopフックで、Claudeを止めずに作業を続けさせる終了コード


def read_hook_input() -> dict:
    try:
        return json.load(sys.stdin)
    except json.JSONDecodeError:
        return {}


def show_user(message: str) -> int:
    print(json.dumps({"systemMessage": message}, ensure_ascii=False))
    return 0


def main() -> int:
    hook_input = read_hook_input()
    result = subprocess.run([sys.executable, str(SIDEBAR_SYNCER)], capture_output=True, text=True)
    message = (result.stdout + result.stderr).strip()

    if result.returncode == 0:
        return show_user(message) if message else 0
    if result.returncode != NEEDS_CLAUDE:
        return show_user(f"sidebars.tsを文書に合わせられませんでした。\n{message}")
    if hook_input.get("stop_hook_active"):
        return show_user(f"sidebars.tsに、登録しきれていない文書が残っています。\n{message}")
    print(message, file=sys.stderr)
    return BLOCK


if __name__ == "__main__":
    sys.exit(main())
