# {{UC-N}}: {{UC名}}
## 事前条件・事後条件
- **事前条件**: {{開始時点の業務状態}}
- **事後条件**: 
    * {{正常に終わったときの結果}}
    * {{ガード節で処理を打ち切ったときの結果}}

## シーケンス図
```mermaid
sequenceDiagram
    actor {{actN}} as {{人の名称}}<br/>{{ACT-N}}
    participant {{cntK}} as {{入口のコンテナ名}}<br/>{{CNT-K}}
    participant {{cntN}} as {{コンテナ名}}<br/>{{CNT-N}}
    participant {{cntL}}@{ "type" : "database" } as {{データストア名}}<br/>{{CNT-L}}
    participant {{cntM}} as {{コンテナ名}}<br/>{{CNT-M}}
    participant {{cntP}}@{ "type" : "database" } as {{データストア名}}<br/>{{CNT-P}}
    participant {{extN}} as {{外部システム名}}<br/>{{EXT-N}}

    {{actN}}->>{{cntK}}: {{処理ID}}<br/>{{画面上の操作、または指示の内容}}
    activate {{cntK}}
    {{cntK}}->>{{cntN}}: {{処理ID}}<br/>(仮名){{API名}}
    activate {{cntN}}
    Note over {{cntK}},{{cntN}}: 【リクエストパラメータ】<br/>{{項目の論理名}}<br/>{{項目の論理名}}

    {{cntN}}->>{{cntN}}: {{処理ID}}<br/>リクエストパラメータの形式をチェック
    Note over {{cntN}}: 【チェックの内容】<br/>{{項目の論理名}}: {{必須・型・桁数・文字種・取りうる値}}

    break 形式が合わない項目がある
        {{cntN}}-->>{{cntK}}: (仮名){{API名}}の応答
        Note over {{cntK}},{{cntN}}: 【レスポンスパラメータ】<br/>{{項目の論理名}} = {{決まった値}}<br/>{{項目の論理名}}
        {{cntK}}-->>{{actN}}: {{画面上の表示、または結果の報告}}
    end

    {{cntN}}->>{{extN}}: {{処理ID}}<br/>{{外部システムのAPI名}}
    activate {{extN}}
    Note over {{cntN}},{{extN}}: 【リクエストパラメータ】<br/>{{項目の論理名}}
    {{extN}}-->>{{cntN}}: {{外部システムのAPI名}}の応答
    Note over {{cntN}},{{extN}}: 【レスポンスパラメータ】<br/>{{項目の論理名}}
    deactivate {{extN}}

    break {{処理の前提になる外部システムの操作に失敗する}}
        {{cntN}}-->>{{cntK}}: (仮名){{API名}}の応答
        Note over {{cntK}},{{cntN}}: 【レスポンスパラメータ】<br/>{{項目の論理名}} = {{決まった値}}<br/>{{項目の論理名}}
        {{cntK}}-->>{{actN}}: {{画面上の表示、または結果の報告}}
    end

    {{cntN}}->>{{cntL}}: {{処理ID}}<br/>(仮名){{テーブル名}}に登録
    activate {{cntL}}
    Note over {{cntN}},{{cntL}}: 【登録するカラム】<br/>{{カラムの論理名}} = {{入れる値}}<br/>{{カラムの論理名}} = {{入れる値}}
    {{cntL}}-->>{{cntN}}: 登録件数
    deactivate {{cntL}}

    critical {{外部システムへの一連の操作}}
        loop {{対象}}ごと
            {{cntN}}->>{{extN}}: {{処理ID}}<br/>{{外部システムのAPI名}}
            activate {{extN}}
            Note over {{cntN}},{{extN}}: 【リクエストパラメータ】<br/>{{項目の論理名}}
            {{extN}}-->>{{cntN}}: {{外部システムのAPI名}}の応答
            Note over {{cntN}},{{extN}}: 【レスポンスパラメータ】<br/>{{項目の論理名}}
            deactivate {{extN}}

            Note over {{cntN}}: 【決定論的な判定】{{判定に使う項目}}
            {{cntN}}->>{{cntN}}: {{処理ID}}<br/>{{ビジネスルールのID}}<br/>{{ルールによる判定の内容}}

            break {{正常系から外れる条件}}(次の{{対象}}へ)
                {{cntN}}->>{{cntL}}: {{処理ID}}<br/>(仮名){{テーブル名}}を、{{絞り込みの条件}}で絞り込んで更新
                activate {{cntL}}
                Note over {{cntN}},{{cntL}}: 【更新するカラム】<br/>{{カラムの論理名}} = {{入れる値}}<br/>{{条件}}のときは、{{カラムの論理名}} = {{入れる値}}
                {{cntL}}-->>{{cntN}}: 更新件数
                deactivate {{cntL}}
            end

            {{cntN}}->>{{cntL}}: {{処理ID}}<br/>(仮名){{テーブル名}}を、{{絞り込みの条件}}で絞り込んで参照
            activate {{cntL}}
            {{cntL}}-->>{{cntN}}: {{参照したデータの名前}}レコード
            deactivate {{cntL}}
        end
    option {{一連の操作に共通する失敗}}
        {{cntN}}->>{{cntL}}: {{処理ID}}<br/>(仮名){{テーブル名}}を、{{絞り込みの条件}}で絞り込んで更新
        activate {{cntL}}
        Note over {{cntN}},{{cntL}}: 【更新するカラム】<br/>{{状態のカラム}} = 中断
        {{cntL}}-->>{{cntN}}: 更新件数
        deactivate {{cntL}}
        {{cntN}}-->>{{cntK}}: (仮名){{API名}}の応答
        Note over {{cntK}},{{cntN}}: 【レスポンスパラメータ】<br/>{{項目の論理名}} = {{決まった値}}<br/>{{項目の論理名}}
        {{cntK}}-->>{{actN}}: {{画面上の表示、または結果の報告}}
    end

    {{cntN}}-){{cntM}}: 【非同期】{{処理ID}}<br/>(仮名){{API名}}
    activate {{cntM}}
    Note over {{cntN}},{{cntM}}: 【リクエストパラメータ】<br/>{{項目の論理名}}

    {{cntM}}->>{{cntM}}: {{処理ID}}<br/>リクエストパラメータの形式をチェック
    Note over {{cntM}}: 【チェックの内容】<br/>{{項目の論理名}}: {{必須・型・桁数・文字種・取りうる値}}

    break 形式が合わない項目がある({{次に行う処理}}へ)
        {{cntM}}-->>{{cntN}}: (仮名){{API名}}の応答
        Note over {{cntN}},{{cntM}}: 【レスポンスパラメータ】<br/>{{項目の論理名}} = {{決まった値}}<br/>{{項目の論理名}}
    end

    {{cntM}}->>{{cntP}}: {{処理ID}}<br/>(仮名){{テーブル名}}に登録
    activate {{cntP}}
    Note over {{cntM}},{{cntP}}: 【登録するカラム】<br/>{{カラムの論理名}} = {{入れる値}}
    {{cntP}}-->>{{cntM}}: 登録件数
    deactivate {{cntP}}
    {{cntM}}-->>{{cntN}}: (仮名){{API名}}の応答
    Note over {{cntN}},{{cntM}}: 【レスポンスパラメータ】<br/>{{項目の論理名}} = {{決まった値}}<br/>{{項目の論理名}}
    deactivate {{cntM}}

    {{cntN}}-->>{{cntK}}: (仮名){{API名}}の応答
    Note over {{cntK}},{{cntN}}: 【レスポンスパラメータ】<br/>{{項目の論理名}} = {{決まった値}}<br/>{{項目の論理名}}
    deactivate {{cntN}}
    {{cntK}}-->>{{actN}}: {{画面上の表示、または結果の報告}}
    deactivate {{cntK}}

    rect rgba(66, 133, 244, 0.15)
        Note over {{cntN}},{{cntM}}: 【非同期の処理】<br/>{{呼び出した側のコンテナ名}}は、<br/>この枠の中の処理の完了を待たない
        activate {{cntM}}
        {{cntM}}-){{cntM}}: 【非同期】{{処理ID}}<br/>{{応答を返したあとに続ける処理}}を開始<br/>({{渡す項目の論理名}}を渡す)
        Note over {{cntM}}: {{参照先のUC-N}}({{参照先のUC名}})を参照
        deactivate {{cntM}}
    end
```

> ⚠️ **要確認**: {{推測・仮置きした前提}}

## 機能との対応

シーケンス図の処理IDが、機能一覧のどの機能に対応するかを示します。

| 機能ID | 機能名 | 処理ID |
|---|---|---|
| {{FUNC-N}} | {{機能名}} | {{処理ID}}<br/>{{処理ID}} |
