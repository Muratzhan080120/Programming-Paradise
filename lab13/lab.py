                records.append((student_id, lesson_id, status))
    return records


def split_by_student(records, block_count=8):
    """Делит данные по диапазонам студентов; записи одного студента не расходятся."""
    students = sorted({row[0] for row in records})
    if not students:
        return [[]]
    chunks = [[] for _ in range(block_count)]
    student_to_chunk = {
        student_id: min((student_id - 1) * block_count // (max(students)), block_count - 1)
        for student_id in students
    }
    for row in records:
        chunks[student_to_chunk[row[0]]].append(row)
    return chunks


def test_registration(limit=5, request_count=20, workers=4):
    """Проверяет безопасное резервирование мест с помощью Lock."""
    remaining = limit
    lock = Lock()

    def register(student_id):
        nonlocal remaining
        with lock:
            if remaining <= 0:
                return student_id, False
            remaining -= 1
            return student_id, True

    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(register, range(1, request_count + 1)))

    accepted = sum(1 for _, success in results if success)
    rejected = request_count - accepted
    assert accepted == limit
    assert remaining == 0
    return accepted, rejected, remaining


def run_tests():
    """Набор проверок из методички и дополнительных проверок варианта."""
    assert combine([{}]) == {}
    assert combine([summarize_block([(1, 1, "P")])])[1] == {
        "present": 1, "lessons": 1, "rate": 100.0
    }
    sample = [(1, 1, "A"), (1, 2, "A"), (1, 3, "P"), (1, 4, "P")]
    assert combine([summarize_block(sample)])[1] == {
        "present": 2, "lessons": 4, "rate": 50.0
    }
    # Дубликат не увеличивает число занятий.
    duplicate = [(7, 1, "P"), (7, 1, "P"), (7, 2, "A")]
    assert combine([summarize_block(duplicate)])[7] == {
        "present": 1, "lessons": 2, "rate": 50.0
    }
    # Пустой блок среди непустых.
    assert run_blocks([[(1, 1, "P")], [], [(2, 1, "A")]],
                      summarize_block)[2]["rate"] == 0.0
    try:
        summarize_block([(1, 1, "X")])
    except ValueError:
        pass
    else:
        raise AssertionError("Некорректная отметка не была отклонена")

    accepted, rejected, remaining = test_registration()
    assert (accepted, rejected, remaining) == (5, 15, 0)
    print("Тесты: все проверки пройдены.")


def main():
    run_tests()
    records = make_data()
    blocks = split_by_student(records, block_count=8)
    print("\nЛАБОРАТОРНАЯ РАБОТА №13 — ВАРИАНТ 2: ПОСЕЩАЕМОСТЬ")
    print(f"Студентов: 500 | Записей с возможными дубликатами: {len(records)}")
    print(f"Блоков обработки: {len(blocks)} | Повторов отметок: "
          f"{len(records) - len({(r[0], r[1]) for r in records})}")

    expected = run_blocks(blocks, summarize_block)
    scenarios = [
        ("Последовательная обработка", summarize_block, None, 1),
        ("Потоки (имитация I/O)", load_and_summarize, ThreadPoolExecutor, 1),
        ("Процессы (CPU)", summarize_block, ProcessPoolExecutor, 1),
    ]

    print("\nСравнение моделей (3 измерения, выводится медиана):")
    for title, worker, pool_class, _ in scenarios:
        for workers in ([1, 2, 4] if pool_class else [1]):
            result, times, med = measure(
                blocks, worker, pool_class, max_workers=workers, repeats=3
            )
            assert result == expected
            times_text = ", ".join(f"{value:.4f}" for value in times)
            print(f"{title:30} workers={workers} | "
                  f"времена: [{times_text}] с | медиана={med:.4f} с")

    print("\nПервые 10 результатов посещаемости:")
    for student_id, item in list(expected.items())[:10]:
        print(f"Студент {student_id:03}: {item['present']}/{item['lessons']} "
              f"занятий, посещаемость {item['rate']:.2f}%")

    accepted, rejected, remaining = test_registration()
    print("\nРегистрация на отработку:")
    print(f"Заявок: 20 | Мест: 5 | Принято: {accepted} | "
          f"Отказано: {rejected} | Осталось мест: {remaining}")
    print("\nВсе модели дали одинаковые результаты: ASSERT успешно пройден.")


if __name__ == "__main__":
    main()

