"""{{この変更で何をするか}}

Revision ID: {{版}}
Revises: {{前の版}}
"""

import sqlalchemy as sa
from alembic import op

revision = "{{版}}"
down_revision = "{{前の版}}"


def upgrade() -> None:
    op.create_table(
        "{{テーブル名}}",
        sa.Column("{{カラム名}}", {{型}}, nullable={{NULL可否}}, comment="{{カラムの説明}}"),
        sa.PrimaryKeyConstraint("{{主キーのカラム名}}"),
        comment="{{1行が表すもの}}",
    )
    op.create_index("{{索引の名前}}", "{{テーブル名}}", ["{{索引のカラム名}}"])


def downgrade() -> None:
    op.drop_table("{{テーブル名}}")
