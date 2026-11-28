#!/usr/bin/env python3
"""ビルド結果のテキストファイルに、NUL文字(ヌルバイト)が混ざっていないかを検査する。

React 18のサーバー描画には、日本語の文字の間にNUL文字が混ざるバグがあった(React 19で修正済み)。
NUL文字は画面には見えないが、見出しへのリンクが飛ばない・検索に当たらない等の不具合を起こすため、
混ざっていたら終了コード1を返し、デプロイを止める。

  python3 scripts/check-null-bytes-in-build.py [<ビルド結果のディレクトリ>]   省略時はbuild
"""
import pathlib
import sys

DEFAULT_BUILD_DIR = 'build'

# 画像などのバイナリはNULを含むのが正常なため、テキストのファイルだけを見る
TEXT_FILE_SUFFIXES = {'.html', '.js', '.css', '.json', '.xml', '.txt'}


def find_files_with_null_bytes(build_dir):
    """build_dir配下のテキストファイルのうち、NUL文字を含むものを(パス, NUL文字の個数)の一覧で返す。"""
    files_with_null_bytes = []
    for path in sorted(build_dir.rglob('*')):
        if path.is_file() and path.suffix in TEXT_FILE_SUFFIXES:
            null_byte_count = path.read_bytes().count(b'\0')
            if null_byte_count:
                files_with_null_bytes.append((path, null_byte_count))
    return files_with_null_bytes


def main(args):
    build_dir = pathlib.Path(args[0] if args else DEFAULT_BUILD_DIR)
    if not build_dir.is_dir():
        print('%sがありません。先にビルドしてください' % build_dir)
        return 1
    files_with_null_bytes = find_files_with_null_bytes(build_dir)
    for path, null_byte_count in files_with_null_bytes:
        print('%s: NUL文字が%d個ある' % (path, null_byte_count))
    if files_with_null_bytes:
        print('---\n%dファイルにNUL文字が混ざっています' % len(files_with_null_bytes))
        return 1
    print('NUL文字はありません')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
