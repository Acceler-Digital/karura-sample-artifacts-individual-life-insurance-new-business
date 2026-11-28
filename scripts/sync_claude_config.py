#!/usr/bin/env python3
"""本リポジトリとkaruraリポジトリのClaude設定(.claude/ 配下とCLAUDE.md)を突き合わせ、同期を支援する。

サブコマンド:
  check: 差分を報告する(既定)。報告するのは次の2種類
    - 片方にしか存在しないファイル(相手側にディレクトリごと無い場合はディレクトリ単位でまとめる)
    - 両方に存在するが内容が異なるファイル
  push: 本リポジトリにのみ存在するファイルをkaruraへコピーする
  pull: karuraにのみ存在するファイルを本リポジトリへコピーする

push/pullは相手側に無いファイルを新しく作るだけで、既存ファイルの上書き・削除はしない。
内容が異なるファイルは対象外なので、check --diffで中身を見て手で揃える。

比較するのは各リポジトリでgit管理対象となるファイル(コミット済みのファイルと、
.gitignoreで除外されていない未追跡ファイル)。gitリポジトリでない場合はTARGETS配下の全ファイル。
いずれの場合もEXCLUDE_PATTERNSに一致するファイルは比較しない。

使い方:
  python3 scripts/sync_claude_config.py                                     # 差分を報告する(checkと同じ)
  python3 scripts/sync_claude_config.py check --diff                        # 内容が異なるファイルの差分も表示する
  python3 scripts/sync_claude_config.py push --dry-run                      # karuraへコピーするファイルを確認する
  python3 scripts/sync_claude_config.py push .claude/skills/d4-batch-code   # 指定したパス配下だけkaruraへコピーする
  python3 scripts/sync_claude_config.py pull                                # karuraにのみ存在するファイルを取り込む

パス(複数指定可)はリポジトリ直下からの相対パスかfnmatchパターンで、指定するとそのパス配下に絞り込む。
比較先は --other、環境変数KARURA_REPO、本リポジトリと同階層のkaruraの順で決まる。

終了コード: checkは0 = 同期済み / 1 = 差分あり、push・pullは0 = 完了。いずれも2 = 実行エラー
"""
from __future__ import annotations

import argparse
import difflib
import fnmatch
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent

# 比較対象(リポジトリ直下からの相対パス。ディレクトリは配下の全ファイルが対象)
TARGETS = [".claude", "CLAUDE.md"]
TARGET_LABEL = ".claude/ 配下とCLAUDE.md"

# 比較から外すファイル。意図的に差分を許容するファイルはここに追記する。
# `/`を含まないパターンはファイル名に、含むパターンはリポジトリ直下からの相対パスに一致させる
# (fnmatchのため`*`は`/`もまたいで一致する)。
EXCLUDE_PATTERNS = [
    ".DS_Store",
    "Thumbs.db",
    "*.pyc",
    "settings.local.json",
    ".claude/worktrees/*",
]


def is_excluded(rel: str, patterns: list[str]) -> bool:
    name = rel.rsplit("/", 1)[-1]
    for pattern in patterns:
        target = rel if "/" in pattern else name
        if fnmatch.fnmatchcase(target, pattern):
            return True
    return False


def git_listed_paths(repo: Path) -> list[str] | None:
    """git管理対象となるTARGETS配下のパス(repoからの相対)を返す。gitが使えなければNone。"""
    try:
        inside = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
        )
        if inside.returncode != 0 or inside.stdout.strip() != b"true":
            return None
        listed = subprocess.run(
            ["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others",
             "--exclude-standard", "--", *TARGETS],
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return [os.fsdecode(p) for p in listed.stdout.split(b"\0") if p]


def git_ignored(repo: Path, rels: list[str]) -> set[str]:
    """repoの.gitignore等で除外されるパスを返す。gitが使えなければ空集合。"""
    if not rels:
        return set()
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "check-ignore", "-z", "--stdin"],
            input=b"".join(os.fsencode(p) + b"\0" for p in rels),
            capture_output=True,
        )
    except OSError:
        return set()
    if result.returncode not in (0, 1):  # 0 = 除外あり、1 = 除外なし、それ以外 = gitリポジトリでない等
        return set()
    return {os.fsdecode(p) for p in result.stdout.split(b"\0") if p}


def walk_paths(repo: Path) -> list[str]:
    """TARGETS配下の全ファイル(repoからの相対)を返す。"""
    paths = []
    for target in TARGETS:
        path = repo / target
        if path.is_dir():
            paths += [p.relative_to(repo).as_posix() for p in path.rglob("*") if p.is_file()]
        elif path.is_file():
            paths.append(target)
    return paths


def list_files(repo: Path, patterns: list[str]) -> tuple[set[str], bool]:
    """比較対象となるパス(repoからの相対)の集合と、git管理対象で絞り込んだかどうかを返す。"""
    listed = git_listed_paths(repo)
    if listed is None:
        rels = set(walk_paths(repo))
        used_git = False
    else:
        # ls-files --cachedは作業ツリーで削除済みのファイルも返すため、実在するものに限る
        rels = {p for p in listed if (repo / p).is_file()}
        used_git = True
    return {r for r in rels if not is_excluded(r, patterns)}, used_git


def normalize_selector(selector: str, repos: list[Path]) -> str:
    """コマンドラインで受け取ったパスを、リポジトリ直下からの相対パスにそろえる。"""
    path = Path(selector).expanduser()
    if path.is_absolute():
        for repo in repos:
            try:
                return path.resolve().relative_to(repo).as_posix()
            except ValueError:
                continue
    return selector.removeprefix("./").rstrip("/")


def matches(rel: str, selector: str) -> bool:
    return rel == selector or rel.startswith(selector + "/") or fnmatch.fnmatchcase(rel, selector)


def select(rels: list[str], selectors: list[str]) -> list[str]:
    if not selectors:
        return rels
    return [r for r in rels if any(matches(r, s) for s in selectors)]


def group_missing(paths: list[str], present: set[str]) -> list[tuple[str, list[str]]]:
    """相手側にディレクトリごと存在しないファイルを、その最上位ディレクトリ単位でまとめる。"""
    present_dirs = set()
    for p in present:
        parts = p.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            present_dirs.add("/".join(parts[:i]))

    groups: dict[str, list[str]] = {}
    for p in paths:
        parts = p.split("/")
        key = p
        for i in range(1, len(parts)):
            d = "/".join(parts[:i])
            if d not in present_dirs:
                key = d + "/"
                break
        groups.setdefault(key, []).append(p)
    return sorted(groups.items())


def read_text(path: Path) -> list[str] | None:
    try:
        return path.read_text(encoding="utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        return None


def print_groups(title: str, groups: list[tuple[str, list[str]]],
                 note: Callable[[list[str]], str] = lambda files: "") -> None:
    total = sum(len(files) for _, files in groups)
    print(f"  ── {title} ({total}ファイル) ──")
    for key, files in groups:
        label = f"{key} ({len(files)}ファイル)" if key.endswith("/") else key
        print(f"    {label}{note(files)}")
    print()


def untracked_note(repo: Path, used_git: bool) -> Callable[[list[str]], str]:
    """相手側にも実体はあるのにgit管理対象外になっているものは、同期しても共有されないので注記する。"""
    def note(files: list[str]) -> str:
        found = [f for f in files if used_git and (repo / f).is_file()]
        if not found:
            return ""
        if len(found) == len(files):
            return "  ※ 相手側にも実体あり(git管理対象外)"
        return f"  ※ うち{len(found)}ファイルは相手側にも実体あり(git管理対象外)"
    return note


class Repo:
    def __init__(self, path: Path, patterns: list[str]):
        self.path = path
        self.name = path.name
        self.files, self.used_git = list_files(path, patterns)


def run_check(self_repo: Repo, other_repo: Repo, selectors: list[str], show_diff: bool) -> int:
    only_self = select(sorted(self_repo.files - other_repo.files), selectors)
    only_other = select(sorted(other_repo.files - self_repo.files), selectors)
    differ = select(differing_files(self_repo, other_repo), selectors)

    print("比較対象:")
    for repo in (self_repo, other_repo):
        print(f"  {repo.name}: {repo.path}{'' if repo.used_git else ' (git管理外として全ファイルを比較)'}")
    print()

    if not (only_self or only_other or differ):
        count = len(select(sorted(self_repo.files), selectors))
        print(f"✅ {TARGET_LABEL}は同期しています({count}ファイル)")
        return 0

    print(f"⚠️  {TARGET_LABEL}に差分があります")
    print()

    if only_self:
        print_groups(f"{self_repo.name} にのみ存在", group_missing(only_self, other_repo.files),
                     untracked_note(other_repo.path, other_repo.used_git))
    if only_other:
        print_groups(f"{other_repo.name} にのみ存在", group_missing(only_other, self_repo.files),
                     untracked_note(self_repo.path, self_repo.used_git))

    if differ:
        print(f"  ── 内容が異なる ({len(differ)}ファイル) ──")
        diffs: list[list[str]] = []
        for p in differ:
            self_lines = read_text(self_repo.path / p)
            other_lines = read_text(other_repo.path / p)
            if self_lines is None or other_lines is None:
                print(f"    {p} (バイナリ)")
                continue
            diff = list(difflib.unified_diff(
                other_lines, self_lines,
                fromfile=f"{other_repo.name}/{p}",
                tofile=f"{self_repo.name}/{p}",
            ))
            if [l.rstrip("\r\n") for l in self_lines] == [l.rstrip("\r\n") for l in other_lines]:
                print(f"    {p} (改行コード・末尾改行のみ異なる)")
            else:
                body = [line for line in diff[2:] if not line.startswith("@@")]
                added = sum(1 for line in body if line.startswith("+"))
                removed = sum(1 for line in body if line.startswith("-"))
                print(f"    {p} ({self_repo.name} のみ {added}行 / {other_repo.name} のみ {removed}行)")
            diffs.append(diff)
        print()

        if show_diff:
            for diff in diffs:
                for line in diff:
                    sys.stdout.write(line if line.endswith("\n") else line + "\n")
                print()
        else:
            print("  差分の中身を見るにはcheck --diffを付けて実行してください。")

    if only_self or only_other:
        print("  片方にのみ存在するファイルはpush(karuraへ送る)/ pull(取り込む)でコピーできます。")
    print("  意図的な差分はscripts/sync_claude_config.pyのEXCLUDE_PATTERNSに追記すると比較から外せます。")
    return 1


def run_copy(src: Repo, dst: Repo, command: str, selectors: list[str], dry_run: bool,
             self_repo: Repo, other_repo: Repo) -> int:
    all_candidates = sorted(src.files - dst.files)
    candidates = select(all_candidates, selectors)
    differ = select(differing_files(self_repo, other_repo), selectors)

    print(f"{command}: {src.name} → {dst.name}{' (dry-run: 実際にはコピーしない)' if dry_run else ''}")
    print(f"  コピー元: {src.path}")
    print(f"  コピー先: {dst.path}")
    print()

    for s in selectors:
        if not any(matches(r, s) for r in all_candidates):
            print(f"  ⚠️  {s}: コピー対象({src.name} にのみ存在するファイル)に該当しません")

    copied: list[str] = []
    skipped: list[str] = []
    for rel in candidates:
        target = dst.path / rel
        # git管理対象外のファイルが実体として置かれている場合があるため、上書きしない
        if target.exists() or target.is_symlink():
            skipped.append(rel)
            continue
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src.path / rel, target)
        copied.append(rel)

    if not copied and not skipped:
        print("✅ コピー対象のファイルはありません")
        print()
    if copied:
        print_groups("コピーするファイル" if dry_run else "コピーしたファイル", group_missing(copied, dst.files))
    if skipped:
        print(f"  ── スキップしたファイル ({len(skipped)}ファイル) ──")
        for rel in skipped:
            print(f"    {rel}  ※ コピー先に実体があるため上書きしない(コピー先ではgit管理対象外)")
        print()

    ignored = sorted(git_ignored(dst.path, copied))
    if ignored:
        print_groups("⚠️  コピー先の.gitignoreで除外されるため、git管理対象にならないファイル",
                     group_missing(ignored, dst.files))

    if differ:
        print(f"  内容が異なる{len(differ)}ファイルは対象外です。check --diffで中身を確認し、手で揃えてください。")
    if copied and not dry_run:
        print(f"  コピー先({dst.path})でgit statusを確認し、コミットしてください。")
    return 0


def differing_files(a: Repo, b: Repo) -> list[str]:
    return sorted(
        p for p in a.files & b.files
        if (a.path / p).read_bytes() != (b.path / p).read_bytes()
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=f"本リポジトリとkaruraリポジトリの{TARGET_LABEL}を突き合わせ、同期を支援する。",
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="check",
        choices=["check", "push", "pull"],
        help="check = 差分を報告(既定)/ push = 本リポジトリにのみ存在するファイルをkaruraへコピー"
             " / pull = karuraにのみ存在するファイルを本リポジトリへコピー",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        metavar="PATH",
        help="対象を絞り込むパス(リポジトリ直下からの相対パスかfnmatchパターン。複数指定可)",
    )
    parser.add_argument(
        "--other",
        type=Path,
        default=Path(os.environ.get("KARURA_REPO", REPO_ROOT.parent / "karura")),
        help="比較先リポジトリのパス(既定: 環境変数KARURA_REPO、なければ本リポジトリと同階層のkarura)",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="比較から外すパターンを追加する(複数指定可。書式はEXCLUDE_PATTERNSと同じ)",
    )
    parser.add_argument("--diff", action="store_true", help="check: 内容が異なるファイルのunified diffを表示する")
    parser.add_argument("-n", "--dry-run", action="store_true", help="push/pull: コピーせず、コピーするファイルだけ表示する")
    args = parser.parse_args()

    if args.diff and args.command != "check":
        parser.error("--diffはcheckでのみ使えます")
    if args.dry_run and args.command == "check":
        parser.error("--dry-runはpush/pullでのみ使えます")

    other_path = args.other.expanduser().resolve()
    # 比較対象が1つも無いなら、比較先の指定誤りとみなす
    if not any((other_path / t).exists() for t in TARGETS):
        print(f"❌ {other_path} に{TARGET_LABEL}が見つかりません。", file=sys.stderr)
        print("   --otherまたは環境変数KARURA_REPOで比較先リポジトリを指定してください。", file=sys.stderr)
        return 2

    patterns = EXCLUDE_PATTERNS + args.exclude
    self_repo = Repo(REPO_ROOT, patterns)
    other_repo = Repo(other_path, patterns)
    selectors = [normalize_selector(p, [self_repo.path, other_repo.path]) for p in args.paths]

    if args.command == "check":
        return run_check(self_repo, other_repo, selectors, args.diff)
    src, dst = (self_repo, other_repo) if args.command == "push" else (other_repo, self_repo)
    try:
        return run_copy(src, dst, args.command, selectors, args.dry_run, self_repo, other_repo)
    except OSError as e:
        print(f"❌ コピーに失敗しました: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
