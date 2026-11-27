<!--
振る舞いルールは`.claude/skills/d4-batch-code/SKILL.md`、汎用規約はリポジトリ直下の`CLAUDE.md`を参照
-->

# ディレクトリ構成

```
src/{{パッケージ名}}/
    main/{{バッチの物理名}}.py    main: 設定の読み込みと部品の組み立て
    domain/{{業務の言葉}}.py      ドメイン層: 業務の型と判定
    usecase/{{手順の名前}}.py     ユースケース層: 手順と境界の定義
    adapter/{{境界の名前}}.py     アダプタ層: 境界の実装と変換
    infra/settings.py             インフラ層: 設定の読み込み
    infra/logging.py              インフラ層: ログの設定
db/
    alembic.ini
    alembic/env.py
    alembic/versions/{{版}}_{{変更の名前}}.py   DDL
    dml/seed/{{テーブル名}}.sql                 初期投入データ
    dml/sample/{{テーブル名}}.sql               動作確認用のサンプルデータ
    dml/query/{{問い合わせの名前}}.sql          運用の問い合わせ文
tests/
    test_{{対象}}.py
pyproject.toml
Dockerfile
compose.yaml
.env.example
```
