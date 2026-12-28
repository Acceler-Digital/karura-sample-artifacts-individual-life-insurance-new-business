# {{アクター名: ACT-N}}

```mermaid
flowchart LR
    {{inN}}(["{{図の外からの入口}}"])

    subgraph {{分類N}}["{{画面分類}}"]
        {{SCRN}}["{{画面名}}<br/>{{SCR-N}}"]
        {{SCRM}}["{{画面名}}<br/>{{SCR-M}}"]
    end

    subgraph {{分類K}}["{{画面分類}}"]
        {{SCRK}}["{{画面名}}<br/>{{SCR-K}}"]
    end

    {{outN}}(["{{図の外への出口}}"])

    {{inN}} --> {{SCRN}}
    {{SCRN}} -->|"{{遷移の契機}}"| {{SCRM}}
    {{分類N}} -->|"{{遷移の契機}}"| {{SCRK}}
    {{SCRM}} -->|"{{遷移の契機}}"| {{outN}}
```
