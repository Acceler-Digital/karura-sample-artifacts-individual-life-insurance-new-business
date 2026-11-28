#!/usr/bin/env python3
"""ビルド結果(build/)のテキストファイルにNUL文字が無いことを確かめる。

React 18のサーバー描画には、日本語の文字の間にNUL文字が混ざるバグがあった(React 19で修正済み)。
NUL文字は画面には見えないが、見出しへのリンクが飛ばない・検索に当たらない等の不具合を起こすため、
混ざっていたら終了コード1を返し、デプロイを止める。

  python3 scripts/check-build-output.py [<ビルド結果のディレクトリ>]   省略時はbuild
"""
import pathlib
import sys

# 画像などのバイナリはNULを含むのが正常なため、テキストのファイルだけを見る
TEXT_SUFFIXES = {'.html', '.js', '.css', '.json', '.xml', '.txt'}


def main(argv):
    root = pathlib.Path(argv[0] if argv else 'build')
    if not root.is_dir():
        print('%sがありません。先にビルドしてください' % root)
        return 1
    bad = []
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.suffix in TEXT_SUFFIXES:
            n = p.read_bytes().count(b'\0')
            if n:
                bad.append((p, n))
    for p, n in bad:
        print('%s: NUL文字が%d個ある' % (p, n))
    if bad:
        print('---\n%dファイルにNUL文字が混ざっています' % len(bad))
        return 1
    print('NUL文字はありません')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
