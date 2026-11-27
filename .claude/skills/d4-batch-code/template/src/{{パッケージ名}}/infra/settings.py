"""実行環境の設定。値は環境変数から受け取り、既定値をここに置く。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    {{設定の名前}}: {{設定の型}}
    """{{何を指す設定か}}"""


def load_settings() -> Settings:
    """環境変数から設定を読み込む。"""
    {{読み込み}}
