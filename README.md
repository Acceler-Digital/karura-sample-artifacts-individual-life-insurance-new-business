# KARURA成果物サンプル - 生命保険 新契約システム
## はじめに
エンタープライズ向けAI駆動開発統合ソリューション「[KARURA](https://github.com/Acceler-Digital/karura)」（以下、KARURA）を使って実プロジェクトを進めた場合に、どのような成果物体系が生まれるのかを具体的に示すサンプルリポジトリです。

架空の生命保険会社「Sample生命保険株式会社」における 個人保険（終身保険・定期保険・医療保険・がん保険 等）の新契約手続きWebという題材で、成果物を順次配置していきます。

## 何が置いてあるか

成果物本体は [docs/](docs/) 配下、Claudeによる生成・更新を支援するスキル定義(章構成・書き方ヒントを埋め込んだテンプレート同梱)は [.claude/skills/](.claude/skills/) 配下に、それぞれフェーズ区分で収録しています。

| フェーズ | 成果物本体 | スキル(テンプレート同梱) |
|---|---|---|
| **D0**プロジェクト管理 | [docs/D0.project-management/](docs/D0.project-management/) | — |
| **D1**ビジネス要求 | [docs/D1.business-requirements/](docs/D1.business-requirements/) | [.claude/skills/](.claude/skills/)(各`d1-*/SKILL.md` + `template.md`) |

フェーズ間の依存関係や成果物の生成順については [docs/D0.project-management/artifact-flow.md](docs/D0.project-management/artifact-flow.md) を参照してください。

また、[Docusaurusで作成される成果物Wiki](http://karura-sample-life-insurance-artifacts.s3-website-ap-northeast-1.amazonaws.com/)はAWS S3より公開しているので、ローカルにインストールしなくても確認することができます。

## 環境構築
### ドキュメントサイトをローカルで立ち上げる

[docs/](docs/) 配下のMarkdownは [Docusaurus 3](https://docusaurus.io/) でWikiサイトとしてプレビューできます。サイドバー構成は [sidebars.ts](sidebars.ts) を参照してください。

```bash
# 依存関係インストール
pnpm install

# 開発サーバー起動（ホットリロード付き）
pnpm start
# → http://localhost:3000 で閲覧

# 本番ビルド
pnpm build

# ビルド後のプレビュー
pnpm serve

# ビルド結果にNUL文字が混ざっていないかの検査(デプロイ時にも実行)
pnpm check:null-bytes-in-build
```

#### 前提条件

既知の脆弱性が修正済みのバージョンに固定しています。

| 言語・ツール | バージョン | 指定箇所 |
|---|---|---|
| Node.js | 26.13.1(LTS) | [.nvmrc](.nvmrc)・`package.json`の`engines` |
| pnpm | 10.34.9 | `package.json`の`packageManager` |
| Python | 3.15.2 | [.python-version](.python-version) |

`nvm use`で[.nvmrc](.nvmrc)のNode.jsに切り替わります。pnpmは`packageManager`の版に自動で切り替わります。`engines`を満たさないNode.jsでは`pnpm install`が失敗します([.npmrc](.npmrc)の`engine-strict`)。pnpmはNode.jsのバージョンごとに入れる必要があるため、切り替えた先で`pnpm`が見つからない場合は`npm install -g pnpm@10.34.9`で入れます。

Pythonは表記規約フック([.claude/hooks/](.claude/hooks/))と[scripts/](scripts/)配下のスクリプトで使います。pyenvなどの[.python-version](.python-version)を読むツールで、指定のバージョンに切り替わります。

### 成果物の整備状況を確認する

[docs/](docs/) 配下に残っている未確定マーカー（プレースホルダ`{{xxx}}`と要確認マーカー`要確認`）の件数・該当ファイルを表示します。レビュー時の気付き支援用で、CIでfailさせる目的ではありません（スクリプトは常にexit 0）。

```bash
pnpm check:markers
```

実体は [scripts/check-markers.sh](scripts/check-markers.sh) です。マーカー記法そのものについては [CLAUDE.md](CLAUDE.md) §1〜§3を参照してください。

### 成果物一覧を生成する

成果物フロー図と各スキルの定義から、全成果物の一覧をCSVで生成できます。成果物ごとに、フェーズ・成果物略号・出力パス・対応するスキル名・上流成果物を1行にまとめます。

```bash
python3 scripts/generate-artifact-list.py
```

既定の出力先は`docs/D0.project-management/artifact-list.csv`です。引数でパスを渡すと、別の場所に出力します。各列の情報源は次のとおりです。

| 列 | 情報源 |
| --- | --- |
| フェーズ・成果物名・上流成果物 | [成果物フロー図](docs/D0.project-management/artifact-flow.drawio.svg) |
| スキル名 | 各スキルの`SKILL.md`のフロントマター`artifacts-ja`(フロー図の成果物名と同じ名前を書く) |
| 出力パス | 各スキルの`SKILL.md`の「outputする成果物」(または「アウトプットする成果物」)の表 |
| 成果物略号 | [CLAUDE.md](CLAUDE.md) §8の成果物略号の表 |

フロー図にない成果物のスキルは、同じフェーズの末尾に上流成果物を空欄にして出力します。`artifacts-ja`の記載漏れや、フロー図と名前が合わない成果物があると、実行時に警告を表示します。フロー図の読み取りルールの詳細は、スクリプト冒頭のコメントを参照してください。

#### CSV出力の文字コード

付属スクリプトが出力するCSVは、すべて**BOM付きUTF-8**です。Excelで開く想定のため、BOMを付けて文字化けを防いでいます。

> [!WARNING]
> プログラムからCSVを読み込む場合は、先頭のBOMに注意してください。たとえばPythonで`encoding="utf-8"`を指定して読み込むと、1列目の見出しの先頭にBOM(`﻿`)が残り、見出し名での列の参照に失敗するなどの不具合が起きることがあります。Pythonでは`encoding="utf-8-sig"`を指定して読み込んでください。

### 表記規約とリンク切れを検査する

リポジトリ内のMarkdownすべてについて、表記規約(和欧間スペース・HTMLコメント・強調記法・表の列数・コードブロックの閉じ忘れ 等)とリンク切れ(リンク先のファイルや見出しが無い)を検査します。ファイルは書き換えず、問題があればexit 1で終わります。Docusaurusを使わないため、ドキュメントサイトを持たないリポジトリでも同じ検査ができます。

```bash
pnpm check:markdown
```

実体は[.claude/hooks/lint-text-style.py](.claude/hooks/lint-text-style.py)です。Claudeがファイルを作成・編集したときはPostToolUseフックとして同じ検査が走り、和欧間スペースと、その削除で変わった見出しのアンカーへのリンクは自動で直ります。手で編集したファイルの和欧間スペースは`python3 .claude/hooks/lint-text-style.py --fix <path>...`で直せます。

## Claudeで成果物を生成・更新する

本リポジトリはClaude（Claude Code等）を介した成果物の生成・更新を前提に整備されています。

- **プロジェクト共通の慣習**: [CLAUDE.md](CLAUDE.md) にプレースホルダ書式（`{{xxx}}`）・要確認マーカー運用・ファイル配置規約・サイドバー登録ルール・参照元の境界（D0は明示指示なしには参照しない 等）が集約されており、Claudeが自動で参照します
- **成果物固有の慣習**: 各成果物のスキルが [.claude/skills/](.claude/skills/) に配置されており、Claude Codeから`/d1-business-requirement-document`のようにスラッシュコマンドで呼び出すと、章構成・上下流の伝搬関係を踏まえた生成・更新ができます
- **テンプレート**: 各スキルディレクトリ`.claude/skills/<skill-name>/template.md`に、章構成と書き方ヒント（HINTコメント）を埋め込んだ雛形を同梱しています。本リポジトリはClaudeを中核に据える前提のため、テンプレートはスキルが読み込む内部リソースとして扱い、スキル+テンプレートを1単位で他プロジェクトへ流用できる構成にしています

## 画面・デザイン成果物の前提（Figma併走）

本リポジトリでは、**画面に関わる成果物はFigmaを併走させることを前提**としています。Markdown側は「画面体験の方向性・原則・代表シーンの言葉」を、Figma側は「ムードボード・代表シーン・全画面ワイヤーの絵」を、それぞれフェーズ別に持つ役割分担です。

| 成果物 | Markdown側の責務 | Figma側の責務 |
|---|---|---|
| [画面コンセプト集（D1）](docs/D1.business-requirements/screen-concepts.md) | 画面体験のコンセプト宣言・体験原則（3-5）・代表シーン（2-3、最大5）の正本 | ムードボード/スタイルタイル + 代表シーン用ラフ（数枚） |
| 画面要件群（D2、未整備） | 全画面の画面要件項目（表示項目・状態・遷移・バリデーション）の正本 | 全画面のワイヤーフレーム（中忠実度） |
| デザインカンプ・デザインシステム（D3以降、未整備） | — | ハイファイ・コンポーネント・トークン |

D1段階は**ビジネスサイドが議論・合意できるサイズ**（数枚の代表シーン + 体験原則の合意）にFigma投資を絞り、全画面のワイヤー網羅はD2以降に降ろします。下流のワイヤーフレーム・画面遷移図・全画面要件は、D1で合意した体験原則と代表シーンを**判断基準にして**設計者・エンジニアが起こす建付けです。

### Figma MCP

Claude Code（claude.ai経由）からFigma fileを読み取り操作できます。本リポジトリには以下が設定済みです:

- **読み取り系ツール11件**（`whoami` / `get_metadata` / `get_design_context` / `get_screenshot`等）を [.claude/settings.json](.claude/settings.json) でallowlist済み（権限プロンプトを省略）
- **書き込み系ツール**（`use_figma` / `create_new_file`等）は**意図的にallowlist外**（設計成果物の生成・上書きは常に明示確認を経由）

初回利用時はclaude.ai経由のOAuth認証が必要です。Figma fileの作成・編集をClaudeに依頼するには**Editor以上のシート**が必要です（Viewシートでは書き込み不可）。

## リポジトリ構成

```
.
├── docs/                          # 成果物本体
│   ├── D0.project-management/     # D0 プロジェクト管理
│   └── D1.business-requirements/  # D1 ビジネス要求
├── .claude/
│   └── skills/                    # Claude スキル定義（フェーズ別、テンプレート同梱）
│       └── d1-business-requirement-document/
│           ├── SKILL.md           # スキル本体
│           └── template.md        # 成果物テンプレート（章構成・書き方ヒント入り）
├── scripts/                       # 補助スクリプト
│   ├── check-markers.sh           # 未確定マーカー集計
│   └── generate-artifact-list.py  # 成果物一覧CSVの生成
├── sidebars.ts                    # Docusaurus サイドバー定義
├── docusaurus.config.ts           # Docusaurus 設定
├── CLAUDE.md                      # プロジェクト共通の慣習（Claude が自動参照）
└── package.json
```

## 関連リポジトリ

- [KARURA](https://github.com/Acceler-Digital/karura) — 本サンプルの元となるAI駆動開発ソリューション本体

## ライセンス

本リポジトリに含まれるドキュメント・図・設定ファイルは [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) の下で提供されます。全文は同梱の [LICENSE](LICENSE) を参照してください。
