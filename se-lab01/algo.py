"""Лабораторна робота 1. Варіант 2: Перевірка контрольної цифри ISBN-13."""


def isbn13_valid(isbn: str) -> bool:
    """Перевірити контрольну цифру 13-значного ISBN (дефіси й пробіли допускаються).

    Джерело правила: International ISBN Agency. ISBN Users' Manual,
    розділ про контрольну цифру (ISBN-13 check digit).

    Передумови:
        - isbn має бути екземпляром str.
    Постумови:
        - Повертає True, якщо isbn містить рівно 13 ASCII-цифр (окрім дефісів '-' і пробілів ' ')
          та сума цифр із чергуванням ваг 1 і 3 кратна 10 (total % 10 == 0).
        - Повертає False для будь-якого іншого рядка (некоректний символ, довжина != 13,
          невідповідна контрольна цифра).
        - Для '978-0-306-40615-7' повертає True.
    """
    if not isinstance(isbn, str):
        raise TypeError("Вхідний аргумент isbn має бути рядком (str).")

    total = 0
    count = 0

    for ch in isbn:
        if ch == "-" or ch == " ":
            continue
        if not ("0" <= ch <= "9"):
            return False
        if count % 2 == 0:
            weight = 1
        else:
            weight = 3
        total += int(ch) * weight
        count += 1

    if count != 13:
        return False

    return total % 10 == 0


def isbn13_valid_counted(isbn: str) -> tuple[bool, int]:
    """Варіант isbn13_valid із підрахунком кроків (перевірок умов та ітерацій циклу)."""
    steps = 1  # перевірка isinstance
    if not isinstance(isbn, str):
        raise TypeError("Вхідний аргумент isbn має бути рядком (str).")

    total = 0
    count = 0

    for ch in isbn:
        steps += 1  # ітерація циклу та перевірка роздільника
        if ch == "-" or ch == " ":
            continue
        steps += 1  # перевірка цифри '0'..'9'
        if not ("0" <= ch <= "9"):
            return False, steps
        steps += 1  # вибір ваги та накопичення суми
        if count % 2 == 0:
            weight = 1
        else:
            weight = 3
        total += int(ch) * weight
        count += 1

    steps += 1  # перевірка count != 13
    if count != 13:
        return False, steps

    steps += 1  # перевірка total % 10 == 0
    return (total % 10 == 0), steps


def isbn13_batch_counted(isbns: list[str]) -> tuple[list[bool], int]:
    """Перевірити список ISBN-13 і повернути сумарну кількість кроків."""
    results: list[bool] = []
    total_steps = 0
    for code in isbns:
        total_steps += 1  # ітерація по списку номерів
        ok, steps = isbn13_valid_counted(code)
        results.append(ok)
        total_steps += steps
    return results, total_steps


def _run_tests() -> None:
    # 1. Контрольний приклад з картки варіанта
    assert isbn13_valid("978-0-306-40615-7") is True

    # 2. Звичайні валідні ISBN-13 (з дефісами, пробілами і без роздільників)
    assert isbn13_valid("9780306406157") is True
    assert isbn13_valid("978 0 306 40615 7") is True
    assert isbn13_valid("978-3-16-148410-0") is True  # контрольна цифра 0
    assert isbn13_valid("979-10-90636-07-1") is True  # префікс 979

    # 3. Невалідна контрольна цифра
    assert isbn13_valid("978-0-306-40615-8") is False
    assert isbn13_valid("9780306406150") is False

    # 4. Граничні входи: порожній рядок, самі роздільники, граничні нулі
    assert isbn13_valid("") is False
    assert isbn13_valid("---   ---") is False
    assert isbn13_valid("0000000000000") is True

    # 5. Неправильна кількість цифр (12 або 14, напр. ISBN-10)
    assert isbn13_valid("978-0-306-40615") is False
    assert isbn13_valid("978-0-306-40615-70") is False
    assert isbn13_valid("0-306-40615-2") is False

    # 6. Недопустимі символи в рядку (літери, 'X', підкреслення, не-ASCII цифри)
    assert isbn13_valid("978-0-306-40615-X") is False
    assert isbn13_valid("978-0-306-4061A-7") is False
    assert isbn13_valid("978_0_306_40615_7") is False
    assert isbn13_valid("٩٧٨٠٣٠٦٤٠٦١٥٧") is False

    # 7. Недопустимий тип аргументу (TypeError)
    for bad_input in (None, 9780306406157, ["9780306406157"], b"9780306406157"):
        try:
            isbn13_valid(bad_input)  # type: ignore[arg-type]
        except TypeError:
            pass
        else:
            raise AssertionError(f"Очікувався TypeError для {bad_input!r}")


if __name__ == "__main__":
    _run_tests()

    sample = "978-0-306-40615-7"
    print(f"{sample} -> {isbn13_valid(sample)}")

    for size in (1, 100, 10_000):
        batch = ["978-0-306-40615-7" for _ in range(size)]
        _, total_steps = isbn13_batch_counted(batch)
        print(f"size={size}: steps={total_steps}")
