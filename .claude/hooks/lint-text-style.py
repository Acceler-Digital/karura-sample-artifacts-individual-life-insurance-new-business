#!/usr/bin/env python3
"""CLAUDE.mdの表記規約のうち、機械的に扱えるものを強制するPostToolUseフック(ファイル作成かファイル編集した直後に走るフック)。

直し方が一意に決まる規約は自動で修正し、判断を要する規約は検出して差し戻す。

  §7: 和欧間スペース      → 自動修正(Markdown)
  §2: HTMLコメント破壊    → 検出のみ(Markdown)
  強調記法の不成立        → 検出のみ(Markdown)
  §1: プレースホルダ残存  → 検出のみ(docs/配下のMarkdown)
  §8: ID形式              → 検出のみ(docs/配下のMarkdown)

スコープの粒度・文体・参照元の境界のような判断を要する規約は扱わない。

一括適用: python3 lint-text-style.py --fix <path>...
"""
import io
import json
import os
import re
import sys
import unicodedata

JP = r'ぁ-んァ-ヶー一-龥々〆'
JP_CHAR = re.compile(r'[' + JP + r']')
ALNUM = re.compile(r'[0-9A-Za-z]')
MAX_REPORT = 8

# 自動修正の対象となる空白(キャプチャ1が削除対象)
SPACE_PATTERNS = [
    re.compile(r'(?<=[' + JP + r'])( +)(?=[0-9A-Za-z`%])'),
    re.compile(r'(?<=[0-9A-Za-z`%])( +)(?=[' + JP + r'])'),
]

# 正規表現の補足
# マークダウンにおいて`**`が太字になるには、内側(太字にする文字列の側)が空白でないことに加えて、
# 内側が記号(「 ( 、 等)なら外側も空白か記号である必要がある
#
#   太字になる    ...を **「なぜやるのか」** と...   内側=「 外側=空白
#   太字になる    ...は**候補者評価**を...           内側=候(記号でない)
#   ならない      ...を**「なぜやるのか」**と...     内側=「 外側=を
#
# そのため、和欧間の半角スペースを詰める際、内側が記号になっている`**`については、
# 外側の空白を残す。消すと太字が効かなくなったり、開始と終了の対応がずれて別の範囲が太字になったりする。
# また、英単語どうしの間の空白(`use **strict** mode`)は和欧間ではないため残す。
BOLD_CLOSE = re.compile(r'\*\*( +)(?=\S)')   # `**`の後ろの空白(閉じ側)
BOLD_OPEN = re.compile(r'( +)\*\*(?=\S)')    # `**`の前の空白(開き側)

ASCII_PUNCT = set('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')


# 見出しの先頭の番号と見出し名の間の空白(`#### 2.1 上流を読む`)は、和欧間の空白の例外として残す
HEADING_NUMBER = re.compile(r'^#{1,6} [0-9]+(?:\.[0-9]+)*\.?( +)')


def base_before(sh, i):
    """位置iの直前の文字を返す。異体字セレクタなどの結合文字は飛ばし、その前の文字を返す。

    `⚠️`は`⚠`の後ろに見えない異体字セレクタが付いた2文字で、セレクタだけを見ると記号と判定できない。
    """
    i -= 1
    while i >= 0 and unicodedata.category(sh[i])[0] == 'M':
        i -= 1
    return sh[i] if i >= 0 else ''


def is_punct(ch):
    """記号か(括弧・句読点を含む)。空文字は行頭・行末を表す。"""
    if not ch:
        return True
    if ch in ASCII_PUNCT:
        return True
    return unicodedata.category(ch)[0] in 'PS'


def is_jp(ch):
    return bool(ch) and JP_CHAR.match(ch) is not None


def is_alnum(ch):
    return bool(ch) and ALNUM.match(ch) is not None


def removable_pair(a, b):
    """空白を挟む2文字が、空白を詰めてよい組か。片方が和文で、もう片方が和文か英数字の場合に限る。

    記号を含む組(太字が効かなくなる)と、英数字どうしの組(英単語の区切り)は詰めない。
    """
    return (is_jp(a) and (is_jp(b) or is_alnum(b))) or (is_alnum(a) and is_jp(b))


def bold_space_spans(sh):
    """強調記法に隣接する削除可能な空白の範囲を返す。"""
    spans = []
    for m in BOLD_CLOSE.finditer(sh):   # 内側=`**`の直前、外側=空白の直後
        inner = base_before(sh, m.start())
        outer = sh[m.end():m.end() + 1]
        if removable_pair(inner, outer):
            spans.append(m.span(1))
    for m in BOLD_OPEN.finditer(sh):    # 外側=空白の直前、内側=`**`の直後
        outer = base_before(sh, m.start())
        inner = sh[m.end():m.end() + 1]
        if removable_pair(outer, inner):
            spans.append(m.span(1))
    return spans

CODE_SPAN = re.compile(r'``.*?``|`[^`]*`')
URL = re.compile(r'(?:https?://|www\.)[^\s<>]*')
PAT_ROW = re.compile(r'^\|\s*([A-Za-z0-9_-]+)\s*\|')
PAT_ID_NOHYPHEN = re.compile(r'^[A-Z]{2,}[0-9]+$')
PAT_ID_LOWER = re.compile(r'^[a-z][a-z0-9]*(-[a-z0-9]+)+$')


def shadow(line):
    """インラインコードの中身とURLを中立文字に置いた同じ長さの文字列を返す。

    インラインコードは前後のバッククォートを残すため、和文とコードの境界は判定できる。
    URLは全体を置き換え、前後の空白を残す。空白を詰めるとURLが自動リンクにならないか、後ろの和文までURLに含まれるため。
    """
    buf = list(line)
    for m in CODE_SPAN.finditer(line):
        s, e = m.span()
        n = 2 if line[s:s + 2] == '``' else 1
        for i in range(s + n, e - n):
            buf[i] = '\x01'
    # インラインコードの中のURLは置き換え済みのため、置き換え後の文字列から探す
    for m in URL.finditer(''.join(buf)):
        for i in range(*m.span()):
            buf[i] = '\x01'
    return ''.join(buf)


def fix_line(line):
    """1行から和欧間スペースを取り除く。コードブロック外の行にのみ適用する。"""
    sh = shadow(line)
    spans = []
    for pat in SPACE_PATTERNS:
        spans.extend(m.span(1) for m in pat.finditer(sh))
    spans.extend(bold_space_spans(sh))
    m = HEADING_NUMBER.match(sh)
    if m:
        spans = [s for s in spans if s != m.span(1)]
    if not spans:
        return line, 0
    for s, e in sorted(set(spans), reverse=True):
        line = line[:s] + line[e:]
    return line, len(set(spans))


def fix_text(text):
    """本文全体を修正し、(修正後テキスト, [(行番号, 修正前, 修正後)]) を返す。"""
    out, changes, in_fence = [], [], False
    for no, ln in enumerate(text.split('\n'), 1):
        if ln.lstrip().startswith('```'):
            in_fence = not in_fence
            out.append(ln)
            continue
        if in_fence:
            out.append(ln)
            continue
        fixed, n = fix_line(ln)
        if n:
            changes.append((no, ln.strip(), fixed.strip()))
        out.append(fixed)
    return '\n'.join(out), changes


def outside_fence(lines):
    out, in_fence = [], False
    for i, ln in enumerate(lines, 1):
        if ln.lstrip().startswith('```'):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append((i, ln))
    return out


def blank_fences(lines):
    """フェンスコードブロックの行を空行に置き換える(行番号は保つ)。"""
    out, in_fence = [], False
    for ln in lines:
        if ln.lstrip().startswith('```'):
            in_fence = not in_fence
            out.append('')
            continue
        out.append('' if in_fence else ln)
    return out


def check_html_comment(raw_lines):
    lines = blank_fences(raw_lines)
    hits, i, n = [], 0, len(lines)
    while i < n:
        pos = lines[i].find('<!--')
        if pos < 0:
            i += 1
            continue
        if '-->' in lines[i][pos + 4:]:
            i += 1
            continue
        j, close = i + 1, -1
        while j < n:
            if '-->' in lines[j]:
                close = j
                break
            if '<!--' in lines[j]:
                break
            j += 1
        if close < 0:
            hits.append((i + 1, 'HTMLコメントが閉じられていない'))
            i += 1
            continue
        k = close + 1
        while k < n and k <= close + 40:
            if '<!--' in lines[k]:
                break
            if lines[k].strip() == '-->':
                hits.append((close + 1, 'コメント本文中の`-->`でコメントが早期に閉じている'))
                break
            k += 1
        i = close + 1
    return hits


def is_space(ch):
    """空白か。行頭・行末(空文字)も空白と同じ扱いにする。"""
    return not ch or ch.isspace()


def check_emphasis(lines):
    """太字にならない強調記法を検出する。条件はBOLD_CLOSE手前のコメント参照。"""
    hits = []
    for no, ln in outside_fence(lines):
        sh = shadow(ln)
        runs = list(re.finditer(r'\*{2,}', sh))
        # 個数が奇数の行はペアを特定できないため判定しない(誤検出を避ける)
        if not runs or len(runs) % 2:
            continue
        for k, m in enumerate(runs):
            prev = sh[m.start() - 1] if m.start() > 0 else ''
            nxt = sh[m.end():m.end() + 1]
            if k % 2 == 0:      # 開き側: 内側=直後、外側=直前
                ok = (not is_space(nxt)
                      and (not is_punct(nxt) or is_space(prev) or is_punct(prev)))
            else:               # 閉じ側: 内側=直前、外側=直後
                ok = (not is_space(prev)
                      and (not is_punct(prev) or is_space(nxt) or is_punct(nxt)))
            if not ok:
                hits.append((no, '`%s`の外側に空白が要る: %s'
                             % (m.group(0), ln.strip()[:80])))
                break
    return hits


def check_placeholder(lines):
    return [(no, ln.strip()) for no, ln in outside_fence(lines)
            if '{{' in shadow(ln)]


def check_id_format(lines):
    hits = []
    for no, ln in outside_fence(lines):
        m = PAT_ROW.match(ln)
        if not m:
            continue
        cell = m.group(1)
        if PAT_ID_NOHYPHEN.match(cell):
            hits.append((no, '%s: 成果物略号とカテゴリ/連番をハイフンで区切る' % cell))
        elif PAT_ID_LOWER.match(cell):
            hits.append((no, '%s: IDの英字は大文字で書く' % cell))
    return hits


def render(title, ref, hits):
    body = ['[%s] %s (%d件)' % (ref, title, len(hits))]
    for no, text in hits[:MAX_REPORT]:
        body.append('  L%d: %s' % (no, text[:120]))
    if len(hits) > MAX_REPORT:
        body.append('  ... ほか%d件' % (len(hits) - MAX_REPORT))
    return '\n'.join(body)


SKIP_DIR = ('.git/', 'node_modules/', 'build/', 'dist/', '.docusaurus/',
            '__pycache__/', '.pnpm-store/')


def in_scope(rel):
    """リポジトリ内のMarkdownファイルか。

    コードや設定ファイルは対象にしない。シェルの引数のように、和文と英数字の間の空白が区切りとして意味を持つことがあるため。
    """
    if rel.startswith('..') or os.path.isabs(rel):
        return False
    norm = rel.replace(os.sep, '/')
    if any(part in norm for part in SKIP_DIR):
        return False
    return norm.endswith('.md')


def repo_root():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def process(path, rel):
    """1ファイルを修正・検査し、(修正内容, 差し戻すべき指摘) を返す。"""
    src = io.open(path, encoding='utf-8').read()
    fixed, changes = fix_text(src)
    if changes:
        io.open(path, 'w', encoding='utf-8').write(fixed)

    lines = fixed.split('\n')
    reports = []
    hits = check_html_comment(lines)
    if hits:
        reports.append(render('HTMLコメントの閉じ方が不正', 'CLAUDE.md §2', hits))
    hits = check_emphasis(lines)
    if hits:
        reports.append(render('強調記法が太字にならない', 'Markdown', hits))
    if rel.startswith('docs/'):
        hits = check_placeholder(lines)
        if hits:
            reports.append(render('未置換のプレースホルダ`{{`が残っている', 'CLAUDE.md §1', hits))
        hits = check_id_format(lines)
        if hits:
            reports.append(render('IDの表記が規約外', 'CLAUDE.md §8', hits))
    return changes, reports


def run_cli(paths):
    root = repo_root()
    total = 0
    for path in paths:
        rel = os.path.relpath(os.path.abspath(path), root)
        if not os.path.isfile(path) or not in_scope(rel):
            continue
        changes, reports = process(path, rel)
        total += len(changes)
        if changes:
            print('%-60s %d行を修正' % (rel, len(changes)))
        for r in reports:
            print('  ! %s' % r.replace('\n', '\n  '))
    print('---\n合計%d行を修正' % total)
    return 0


def run_hook():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    ti = payload.get('tool_input') or {}
    tr = payload.get('tool_response') or {}
    path = tr.get('filePath') or ti.get('file_path')
    if not path:
        return 0
    try:
        rel = os.path.relpath(os.path.abspath(path), repo_root())
    except ValueError:
        return 0
    if not in_scope(rel) or not os.path.isfile(path):
        return 0

    try:
        changes, reports = process(path, rel)
    except Exception:
        return 0

    if changes:
        detail = '\n'.join('  L%d: %s' % (no, after[:120]) for no, _, after in changes[:MAX_REPORT])
        if len(changes) > MAX_REPORT:
            detail += '\n  ... ほか%d行' % (len(changes) - MAX_REPORT)
        fixed_note = ('%sの和欧間スペースを自動削除しました(CLAUDE.md §7・%d行)。\n'
                      'ファイルは書き換わっているため、以降の編集は最新内容を前提にしてください。\n%s'
                      % (rel, len(changes), detail))
    else:
        fixed_note = ''

    if reports:
        sys.stderr.write(
            ((fixed_note + '\n\n') if fixed_note else '')
            + '自動修正できない表記規約違反があります: %s\n\n%s\n\n'
              '該当箇所を修正してください。検出が誤りだと判断した場合は、'
              '自分で修正を繰り返さず、その旨をユーザーに伝えてください。\n'
            % (rel, '\n\n'.join(reports)))
        return 2

    if fixed_note:
        print(json.dumps({
            'systemMessage': '表記規約: %sの和欧間スペースを%d行自動修正しました' % (rel, len(changes)),
            'hookSpecificOutput': {
                'hookEventName': 'PostToolUse',
                'additionalContext': fixed_note,
            },
        }, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--fix':
        sys.exit(run_cli(sys.argv[2:]))
    sys.exit(run_hook())
