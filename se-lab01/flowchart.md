# Блок-схема (ISO 5807, Mermaid)

```mermaid
flowchart TD
    S([Початок isbn13_valid]) --> IN[/Вхід: isbn/]
    IN --> C1{isinstance isbn, str ?}
    C1 -- Ні --> ERR([Викинути TypeError])
    ERR --> E([Кінець])
    C1 -- Так --> INIT[total = 0; count = 0]
    INIT --> L1{Є наступний символ ch у isbn ?}
    L1 -- Так --> C2{ch == '-' або ch == ' ' ?}
    C2 -- Так --> L1
    C2 -- Ні --> C3{'0' <= ch <= '9' ?}
    C3 -- Ні --> RET_BAD[/Повернути False/]
    RET_BAD --> E
    C3 -- Так --> C4{count % 2 == 0 ?}
    C4 -- Так --> W1[weight = 1]
    C4 -- Ні --> W3[weight = 3]
    W1 --> ACC[total += int ch * weight; count += 1]
    W3 --> ACC
    ACC --> L1
    L1 -- Ні --> C5{count != 13 ?}
    C5 -- Так --> RET_BAD
    C5 -- Ні --> OUT[/Повернути total % 10 == 0/]
    OUT --> E
```

| Ромб | Умова в коді (рядок `algo.py`) |
|---|---|
| `isinstance isbn, str ?` | `if not isinstance(isbn, str):` (рядок 19) |
| `Є наступний символ ch у isbn ?` | `for ch in isbn:` (рядок 25) |
| `ch == '-' або ch == ' ' ?` | `if ch == "-" or ch == " ":` (рядок 26) |
| `'0' <= ch <= '9' ?` | `if not ("0" <= ch <= "9"):` (рядок 28) |
| `count % 2 == 0 ?` | `if count % 2 == 0:` (рядок 30) |
| `count != 13 ?` | `if count != 13:` (рядок 37) |
