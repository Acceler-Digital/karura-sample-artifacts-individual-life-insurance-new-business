"""{{業務の言葉}}を表す型と判定。"""

from dataclasses import dataclass
from enum import Enum


class {{区分の型}}(Enum):
    """{{区分が表すもの}}"""

    {{区分の名前}} = "{{区分の値}}"


@dataclass(frozen=True)
class {{型の名前}}:
    """{{この型が1件として表すもの}}"""

    {{属性の名前}}: {{属性の型}}

    def {{判定の名前}}(self, {{引数の名前}}: {{引数の型}}) -> {{戻り値の型}}:
        """{{判定の内容}}"""
        {{判定}}
