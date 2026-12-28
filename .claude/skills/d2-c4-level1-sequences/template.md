<!--
振る舞いルールは`.claude/skills/d2-c4-level1-sequences/SKILL.md`、汎用規約はリポジトリ直下の`CLAUDE.md`を参照
-->

# {{UC-N}}: {{UC名}}

- **事前条件**: {{開始時点の業務状態}}
- **事後条件**: {{正常に終わったときの業務状態と、ガード節で処理を打ち切ったときの結果}}

```mermaid
sequenceDiagram
    autonumber
    actor {{actN}} as {{アクター名}}<br/>{{ACT-N}}
    participant sys as {{対象システム名}}
    participant {{extN}} as {{外部システム名}}<br/>{{EXT-N}}

    {{actN}}->>sys: {{画面名}}で{{操作(例: 「〜」ボタンをクリック)}}
    activate sys

    opt {{FUNC-N}}: {{機能名}}
        sys->>sys: {{何を判定し、何を記録・更新するか}}
        sys-->>{{actN}}: {{画面名}}に{{表示内容}}を表示
    end

    opt {{FUNC-M}}: {{機能名}}
        sys->>{{extN}}: {{外部システムに渡すもの・受け取りたいもの}}
        activate {{extN}}
        {{extN}}-->>sys: {{外部システムから受け取るもの}}
        deactivate {{extN}}

        break {{不成立の条件}}・照会不達
            sys->>sys: {{保持する業務状態と記録内容}}
            sys-->>{{actN}}: {{画面名}}に{{不成立の理由と、次に取るべき操作の案内}}を表示
        end

        sys->>sys: {{業務状態の更新と記録内容}}
        sys-->>{{actN}}: {{画面名}}に{{正常に終わったときの表示内容}}を表示
    end

    deactivate sys
```
