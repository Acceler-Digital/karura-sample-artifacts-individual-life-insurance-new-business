"""docs/配下に、ファイル名かフォルダ名にASCIIの丸括弧`(` `)`を含むファイルを作らせない。

karura-sampleがDocusaurusでサイトを作っているために要るフックで、karura本体には要らない。
Docusaurusのルーティングは、URLに含まれるASCIIの丸括弧をパターン記法と解釈するため、パスに含む文書のページは404になる。
この決まりはCLAUDE.mdとスキルに書かず、このフックだけで扱う。標準ライブラリだけで動く。

使い方:
  python3 .claude/hooks/reject-ascii-parentheses-in-doc-paths.py          PreToolUseフック(Write)として動く
  python3 .claude/hooks/reject-ascii-parentheses-in-doc-paths.py --check  docs/配下の、名前にASCIIの丸括弧を含むファイルとフォルダの一覧を出す

PreToolUseフックとしては:
- docs/配下に、パスにASCIIの丸括弧を含むファイルを作ろうとしたら、終了コード2で止め、全角の`（` `）`に置き換えたパスで作り直させる
- それ以外は何もしない

--checkの終了コード: 0 無い / 1 ある(一覧を出す)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"

TO_FULL_WIDTH = str.maketrans({"(": "（", ")": "）"})
BLOCK = 2  # PreToolUseフックで、ツールの実行を止める終了コード


def has_ascii_parentheses(name: str) -> bool:
    return "(" in name or ")" in name


# ---- --checkで単体で走らせる ----

def run_check() -> int:
    found = sorted(path.relative_to(REPO_ROOT).as_posix()
                   for path in DOCS_DIR.rglob("*") if has_ascii_parentheses(path.name))
    if not found:
        return 0
    print("\n".join([f"docs/配下に、名前にASCIIの丸括弧を含むファイルとフォルダがあります({len(found)}件)。"]
                    + [f"- {path}" for path in found]))
    return 1


# ---- PreToolUseフックとして動く ----

def read_hook_input() -> dict:
    try:
        hook_input = json.load(sys.stdin)
    except json.JSONDecodeError:
        return {}
    return hook_input if isinstance(hook_input, dict) else {}


def run_pre_tool_use_hook() -> int:
    file_path = (read_hook_input().get("tool_input") or {}).get("file_path")
    if not file_path:
        return 0
    try:
        relative = Path(file_path).resolve().relative_to(DOCS_DIR).as_posix()
    except ValueError:
        return 0
    if not has_ascii_parentheses(relative):
        return 0

    renamed = f"docs/{relative.translate(TO_FULL_WIDTH)}"
    print("docs/配下のファイル名とフォルダ名に、ASCIIの丸括弧`(` `)`は使えません。"
          f"全角の`（` `）`に置き換えた次のパスで作り直してください。\n{renamed}\n"
          "このファイルへのリンクも、置き換えたパスで書いてください。", file=sys.stderr)
    return BLOCK


def main(args: list[str]) -> int:
    if not args:
        return run_pre_tool_use_hook()
    if args == ["--check"]:
        return run_check()
    print("使い方: python3 .claude/hooks/reject-ascii-parentheses-in-doc-paths.py [--check]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
