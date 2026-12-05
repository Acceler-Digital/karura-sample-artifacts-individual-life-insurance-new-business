"""docs/配下の文書と、sidebars.tsの登録を突き合わせて揃える。

karura-sampleがDocusaurusでサイトを作っているために要るフックで、karura本体には要らない。
サイドバーの決まりはCLAUDE.mdとスキルに書かず、このフックだけで扱う。

揃えること:
- 登録の無い文書は、同じフォルダの文書がすでに登録されていれば、そのそばに足す。ラベルは文書の最初の見出しにする
  - 同じフォルダの登録がすべて`UC-1_`のように大文字の略号と番号で始まり、番号順に並んでいるなら、番号順の位置に足す
  - そうでなければ、同じフォルダの最後の登録の後ろに足す
- 文書の無い登録は消す。消して空になったカテゴリも消す
- 同じフォルダの文書が1つも登録されていない文書は、足さずに、カテゴリの足し方(ADDING_CATEGORY_RULES)を添えて一覧を出す。
  カテゴリの名前と置く位置は機械的に決まらないため

文書のidは、Docusaurusと同じく、docs/からの相対パスから拡張子を除いたものとする。
docusaurus.config.tsでnumberPrefixParser: falseにしているため、各階層の先頭の番号(`01-`等)は除かない。
frontmatterにidがあれば、それを最後の階層に使う。Docusaurusの設定のexcludeに当たるファイルと、`_`で始まるファイル・フォルダは文書として扱わない。

sidebars.tsは、prettierで整えた`{ type, id, label }`と`{ type, label, items }`の入れ子だけを読む。
それ以外の書き方(`link`・文字列だけの登録 等)があれば、壊さないよう何も書き換えずに終える。標準ライブラリだけで動く。

使い方:
  python3 .claude/hooks/sync-sidebar-with-docs.py          Stopフックとして動く。.claude/settings.jsonから呼ぶため、どのセッションでも動く
  python3 .claude/hooks/sync-sidebar-with-docs.py --fix    sidebars.tsを書き換えて、文書に合わせる
  python3 .claude/hooks/sync-sidebar-with-docs.py --check  sidebars.tsを書き換えずに、揃っていない箇所の一覧だけを出す

Stopフックとしては:
- sidebars.tsを文書に合わせ、書き換えたなら、足した登録と消した登録を利用者に見せる
- Claudeが登録すべき文書が残っていれば、終了コード2で止め、一覧をClaudeに渡して登録させる
- 止めたあとも残っていれば(stop_hook_active)、もう止めずに、利用者に警告を見せて終える
- sidebars.tsを読めなければ、止めずに、利用者に警告を見せて終える

--fix・--checkの終了コード: 0 揃っている(書き換えて揃えた場合を含む) / 1 Claudeが登録すべき文書がある、または--checkで揃っていない / 2 sidebars.tsを読めない
"""
from __future__ import annotations

import fnmatch
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"
SIDEBAR = REPO_ROOT / "sidebars.ts"
DOCUSAURUS_CONFIG = REPO_ROOT / "docusaurus.config.ts"

# フックが置き場所を決められない文書を、Claudeに登録させるときに渡すカテゴリの足し方
ADDING_CATEGORY_RULES = [
    "- カテゴリの`label`は、フェーズのフォルダならフェーズ名(例: `D1. ビジネス要求`)、それ以外のフォルダなら、"
    "まとめている成果物やドメインの名前(例: `C4モデル レベル1: シーケンス`・`意向把握`)とする",
    "- 並び順はAIDDフロー順(D0 → D1 → D2 → ...)を維持し、フェーズ内では成果物フロー上の依存順を尊重する",
    "- 文書の`id`は`docs/`からの相対パスから拡張子を除いた値、`label`は文書の最初の見出しとする",
]
# 番号順に並べる文書名(`UC-12_…`・`ACT-1_…`)
ID_NUMBER = re.compile(r"^[A-Z][A-Z0-9]*-(\d+)")

OPEN = re.compile(r"^(?P<indent>\s*)\{\s*$")
CLOSE = re.compile(r"^(?P<indent>\s*)\},?\s*$")
FIELD = re.compile(r'^\s*(?P<key>type|id|label):\s*(?P<value>"(?:[^"\\]|\\.)*"),?\s*$')
ITEMS_OPEN = re.compile(r"^\s*items:\s*\[\s*$")
ITEMS_CLOSE = re.compile(r"^\s*\],?\s*$")
DOCS_OPEN = re.compile(r"^\s*docs:\s*\[\s*$")


class SidebarReadError(ValueError):
    """sidebars.tsを読めない"""


@dataclass(eq=False)
class Item:
    start: int
    indent: str
    parent: Item | None
    end: int = -1
    type: str = ""
    id: str = ""
    label: str = ""
    children: list[Item] = field(default_factory=list)


# ---- 文書を集める ----

def read_excludes() -> list[str]:
    if not DOCUSAURUS_CONFIG.exists():
        return []
    match = re.search(r"exclude:\s*\[([^\]]*)\]", DOCUSAURUS_CONFIG.read_text(encoding="utf-8"))
    return re.findall(r'"([^"]+)"', match.group(1)) if match else []


def is_excluded(relative: str, excludes: list[str]) -> bool:
    if any(part.startswith("_") for part in relative.split("/")):
        return True
    for pattern in excludes:
        candidates = {pattern, pattern.removeprefix("**/")}
        if any(fnmatch.fnmatchcase(relative, p) for p in candidates):
            return True
    return False


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end < 0:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip().strip("'\"")
    return meta, text[end + 4:]


def first_heading(body: str) -> str | None:
    in_fence = False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence and line.startswith("# "):
            return line[2:].strip()
    return None


def collect_docs() -> dict[str, tuple[Path, str]]:
    """文書のidごとに、ファイルとラベルを返す"""
    excludes = read_excludes()
    docs = {}
    for path in sorted(DOCS_DIR.rglob("*")):
        if path.suffix not in (".md", ".mdx") or not path.is_file():
            continue
        relative = path.relative_to(DOCS_DIR).as_posix()
        if is_excluded(relative, excludes):
            continue
        meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
        parts = list(Path(relative).with_suffix("").parts)
        if meta.get("id"):
            parts[-1] = meta["id"]
        label = first_heading(body) or meta.get("title") or parts[-1]
        docs["/".join(parts)] = (path, label)
    return docs


# ---- sidebars.tsを読む ----

def parse_sidebar(lines: list[str]) -> Item:
    """docs配列の中を読み、入れ子の登録を返す。読めない書き方があればSidebarReadError"""
    start = next((i for i, line in enumerate(lines) if DOCS_OPEN.match(line)), None)
    if start is None:
        raise SidebarReadError("sidebars.tsにdocs配列が見つかりません")
    root = Item(start=start, indent="", parent=None)
    stack = [root]
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if not line.strip():
            continue
        if match := OPEN.match(line):
            item = Item(start=i, indent=match.group("indent"), parent=stack[-1])
            stack[-1].children.append(item)
            stack.append(item)
        elif (match := CLOSE.match(line)) and len(stack) > 1 and match.group("indent") == stack[-1].indent:
            stack.pop().end = i
        elif (match := FIELD.match(line)) and len(stack) > 1:
            setattr(stack[-1], match.group("key"), json.loads(match.group("value")))
        elif ITEMS_OPEN.match(line) and len(stack) > 1:
            continue
        elif ITEMS_CLOSE.match(line):
            if len(stack) == 1:
                root.end = i
                break
        else:
            raise SidebarReadError(f"sidebars.tsの{i + 1}行目を読めません: {line.strip()}")
    if len(stack) != 1 or root.end < 0:
        raise SidebarReadError("sidebars.tsの括弧の対応を読めません")
    return root


def walk(item: Item):
    for child in item.children:
        yield child
        yield from walk(child)


def registered_docs(root: Item) -> list[Item]:
    return [item for item in walk(root) if item.type == "doc"]


# ---- 揃える ----

def folder_of(doc_id: str) -> str:
    return doc_id.rpartition("/")[0]


def number_of(doc_id: str) -> int | None:
    match = ID_NUMBER.match(doc_id.rpartition("/")[2])
    return int(match.group(1)) if match else None


def doc_block(indent: str, doc_id: str, label: str) -> list[str]:
    def quote(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)
    return [f"{indent}{{", f"{indent}  type: \"doc\",", f"{indent}  id: {quote(doc_id)},",
            f"{indent}  label: {quote(label)},", f"{indent}}},"]


def insertion_point(siblings: list[Item], doc_id: str) -> tuple[int, str]:
    """足す行の位置と字下げを返す"""
    numbers = [number_of(s.id) for s in siblings]
    number = number_of(doc_id)
    if number is not None and None not in numbers and numbers == sorted(numbers):
        later = next((s for s, n in zip(siblings, numbers) if n > number), None)
        if later is not None:
            return later.start, later.indent
    last = siblings[-1]
    return last.end + 1, last.indent


def add_doc(lines: list[str], root: Item, doc_id: str, label: str) -> bool:
    siblings = [s for s in registered_docs(root) if folder_of(s.id) == folder_of(doc_id)]
    if not siblings:
        return False
    at, indent = insertion_point(siblings, doc_id)
    if at > 0 and lines[at - 1].rstrip().endswith("}"):
        lines[at - 1] = lines[at - 1].rstrip() + ","
    lines[at:at] = doc_block(indent, doc_id, label)
    return True


def remove_doc(lines: list[str], item: Item) -> None:
    target = item
    while target.parent is not None and target.parent.type == "category" and len(target.parent.children) == 1:
        target = target.parent
    del lines[target.start:target.end + 1]


def natural_key(doc_id: str) -> tuple:
    number = number_of(doc_id)
    return (folder_of(doc_id), number is None, number or 0, doc_id)


def read_sidebar() -> list[str]:
    return SIDEBAR.read_text(encoding="utf-8").splitlines()


@dataclass(frozen=True)
class Mismatch:
    """sidebars.tsと文書の食い違い"""
    stale: list[str]  # 文書の無い登録
    missing: list[str]  # 登録の無い文書。足す順に並べる


def find_mismatch(lines: list[str], docs: dict[str, tuple[Path, str]]) -> Mismatch:
    registered = {item.id for item in registered_docs(parse_sidebar(lines))}
    return Mismatch(stale=sorted(registered - set(docs)),
                    missing=sorted(set(docs) - registered, key=natural_key))


# list_mismatches・fix_sidebarが返す結果。そのまま--fix・--checkの終了コードにする
ALIGNED = 0  # 揃っている(書き換えて揃えた場合を含む)
NOT_ALIGNED = 1  # Claudeが登録すべき文書がある、または--checkで揃っていない
UNREADABLE = 2  # sidebars.tsを読めない


def list_mismatches() -> tuple[int, str]:
    """sidebars.tsを書き換えずに、揃っていない箇所の一覧を返す"""
    mismatch = find_mismatch(read_sidebar(), collect_docs())
    report = ([f"- 文書の無い登録: {doc_id}" for doc_id in mismatch.stale]
              + [f"- 登録の無い文書: {doc_id}" for doc_id in mismatch.missing])
    if not report:
        return ALIGNED, ""
    return NOT_ALIGNED, "sidebars.tsと文書が揃っていません。\n" + "\n".join(report)


def fix_sidebar() -> tuple[int, str]:
    """sidebars.tsを書き換えて文書に合わせ、足した登録・消した登録と、Claudeが登録すべき文書を返す"""
    lines = read_sidebar()
    docs = collect_docs()
    mismatch = find_mismatch(lines, docs)

    # 先に足してから消す。名前を変えた文書は、古い登録をそばの登録として使い、同じ位置に入る
    added, unplaced = [], []
    for doc_id in mismatch.missing:
        path, label = docs[doc_id]
        if add_doc(lines, parse_sidebar(lines), doc_id, label):
            added.append(f"{doc_id}({label})")
        else:
            unplaced.append(path.relative_to(REPO_ROOT).as_posix())
    for doc_id in mismatch.stale:
        remove_doc(lines, next(item for item in registered_docs(parse_sidebar(lines)) if item.id == doc_id))

    messages = []
    if added or mismatch.stale:
        SIDEBAR.write_text("\n".join(lines) + "\n", encoding="utf-8")
        messages.append("sidebars.tsを文書に合わせました。")
        messages += [f"- 足した登録: {a}" for a in added] + [f"- 消した登録: {s}" for s in mismatch.stale]
    if not unplaced:
        return ALIGNED, "\n".join(messages)
    messages.append("次の文書はsidebars.tsに登録されていません。同じフォルダの文書が1つも登録されていないため、"
                    "sidebars.tsにカテゴリを足して登録してください。")
    messages += [f"- {u}" for u in unplaced]
    messages += ["", "カテゴリの足し方:", *ADDING_CATEGORY_RULES]
    return NOT_ALIGNED, "\n".join(messages)


# ---- --fix・--checkで単体で走らせる ----

def run(action: Callable[[], tuple[int, str]]) -> int:
    try:
        code, message = action()
    except SidebarReadError as error:
        print(error, file=sys.stderr)
        return UNREADABLE
    if message:
        print(message)
    return code


# ---- Stopフックとして動く ----

BLOCK = 2  # Stopフックで、Claudeを止めずに作業を続けさせる終了コード


def read_hook_input() -> dict:
    try:
        return json.load(sys.stdin)
    except json.JSONDecodeError:
        return {}


def show_user(message: str) -> int:
    print(json.dumps({"systemMessage": message}, ensure_ascii=False))
    return 0


def run_stop_hook() -> int:
    hook_input = read_hook_input()
    try:
        code, message = fix_sidebar()
    except SidebarReadError as error:
        return show_user(f"sidebars.tsを文書に合わせられませんでした。\n{error}")

    if code == ALIGNED:
        return show_user(message) if message else 0
    if hook_input.get("stop_hook_active"):
        return show_user(f"sidebars.tsに、登録しきれていない文書が残っています。\n{message}")
    print(message, file=sys.stderr)
    return BLOCK


def main(args: list[str]) -> int:
    if not args:
        return run_stop_hook()
    if args == ["--fix"]:
        return run(fix_sidebar)
    if args == ["--check"]:
        return run(list_mismatches)
    print("使い方: python3 .claude/hooks/sync-sidebar-with-docs.py [--fix | --check]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
