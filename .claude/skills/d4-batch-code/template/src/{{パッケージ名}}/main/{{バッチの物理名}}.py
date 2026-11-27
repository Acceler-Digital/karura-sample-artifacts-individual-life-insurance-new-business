"""{{バッチ名(論理)}}({{BATCH-N}})のmain。

実行: python -m {{パッケージ名}}.main.{{バッチの物理名}}
"""

from {{パッケージ名}}.adapter.{{境界のモジュール}} import {{境界のクラス}}
from {{パッケージ名}}.infra.logging import configure_logging
from {{パッケージ名}}.infra.settings import load_settings
from {{パッケージ名}}.usecase.{{手順のモジュール}} import {{手順のクラス}}


def main() -> int:
    settings = load_settings()
    configure_logging(settings)

    usecase = {{手順のクラス}}(
        {{依存の名前}}={{境界のクラス}}(settings.{{設定の名前}}),
    )
    result = usecase.execute({{起動時の引数}})
    return 0 if result.{{成否を表す属性}} else 1


if __name__ == "__main__":
    raise SystemExit(main())
