from dataclasses import dataclass


# ==========================================
# 1. OBJECT MODEL
# ==========================================

@dataclass(frozen=True)
class Student:
    student_id: int
    name: str
    study_year: int

    def __post_init__(self):
        if type(self.student_id) is not int or self.student_id <= 0:
            raise ValueError("ID студента должен быть положительным")

        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Имя студента не задано")

        if type(self.study_year) is not int or not 1 <= self.study_year <= 6:
            raise ValueError("Курс обучения должен быть от 1 до 6")


@dataclass(frozen=True)
class Application:
    application_id: int
    student_id: int
    elective: str
    submitted_at: int

    def __post_init__(self):
        if type(self.application_id) is not int or self.application_id <= 0:
            raise ValueError("ID заявки должен быть положительным")

        if type(self.student_id) is not int or self.student_id <= 0:
            raise ValueError("ID студента должен быть положительным")

        if not isinstance(self.elective, str) or not self.elective.strip():
            raise ValueError("Название факультатива не задано")

        if type(self.submitted_at) is not int or self.submitted_at < 0:
            raise ValueError("Время подачи заявки указано неверно")


# ==========================================
# 2. PRIORITY POLICIES
# ==========================================

def priority_by_course(application, students):
    """Приоритет у студентов старших курсов."""
    student = students[application.student_id]

    return (
        -student.study_year,
        application.submitted_at,
        application.application_id
    )


def priority_by_time(application, students):
    """Приоритет у студентов, подавших заявку раньше."""
    student = students[application.student_id]

    return (
        application.submitted_at,
        -student.study_year,
        application.application_id
    )


# ==========================================
# 3. PURE DISTRIBUTION FUNCTION
# ==========================================

def distribute_applications(
    students,
    applications,
    available_places,
    priority_policy
):
    """
    Распределяет заявки на факультативы.

    Возвращает:
    accepted - принятые заявки;
    waiting - очередь ожидания.
    """

    if not callable(priority_policy):
        raise ValueError("Политика приоритета должна быть функцией")

    # Проверка студентов
    students_dict = {}

    for student in students:
        if student.student_id in students_dict:
            raise ValueError("Повторяющийся ID студента")

        students_dict[student.student_id] = student

    # Проверка доступных мест
    for elective, places in available_places.items():
        if not isinstance(elective, str) or not elective.strip():
            raise ValueError("Название факультатива некорректно")

        if type(places) is not int or places < 0:
            raise ValueError("Количество мест не может быть отрицательным")

    # Проверка заявок
    application_ids = set()
    student_electives = set()
    grouped = {}

    for application in applications:

        if application.application_id in application_ids:
            raise ValueError("Повторяющийся ID заявки")

        application_ids.add(application.application_id)

        if application.student_id not in students_dict:
            raise ValueError("Студент не найден")

        if application.elective not in available_places:
            raise ValueError("Факультатив отсутствует в списке")

        key = (application.student_id, application.elective)

        if key in student_electives:
            raise ValueError("Повторная заявка на один факультатив")

        student_electives.add(key)

        grouped.setdefault(application.elective, []).append(application)

    # Распределение заявок
    accepted = []
    waiting = []

    for elective, group in grouped.items():

        sorted_group = sorted(
            group,
            key=lambda app: priority_policy(app, students_dict)
        )

        places = available_places[elective]

        accepted.extend(sorted_group[:places])
        waiting.extend(sorted_group[places:])

    return tuple(accepted), tuple(waiting)


# ==========================================
# 4. TESTING
# ==========================================

def expect_error(action):
    try:
        action()
    except ValueError:
        return

    raise AssertionError("Ожидалась ошибка ValueError")


def run_tests():

    students = (
        Student(1, "Алия", 1),
        Student(2, "Дамир", 3),
        Student(3, "Мадина", 2),
        Student(4, "Арман", 4)
    )

    applications = (
        Application(101, 1, "Python", 10),
        Application(102, 2, "Python", 20),
        Application(103, 3, "Python", 15),
        Application(104, 4, "Python", 30)
    )

    # Тест 1. Распределение по курсу
    accepted, waiting = distribute_applications(
        students,
        applications,
        {"Python": 2},
        priority_by_course
    )

    assert [a.student_id for a in accepted] == [4, 2]
    assert len(waiting) == 2

    # Тест 2. Распределение по времени
    accepted, waiting = distribute_applications(
        students,
        applications,
        {"Python": 2},
        priority_by_time
    )

    assert [a.student_id for a in accepted] == [1, 3]

    # Тест 3. Отсутствие свободных мест
    accepted, waiting = distribute_applications(
        students,
        applications,
        {"Python": 0},
        priority_by_course
    )

    assert len(accepted) == 0
    assert len(waiting) == 4

    # Тест 4. Неограниченное количество мест
    accepted, waiting = distribute_applications(
        students,
        applications,
        {"Python": 10},
        priority_by_course
    )

    assert len(accepted) == 4
    assert len(waiting) == 0

    # Тест 5. Пустой список заявок
    accepted, waiting = distribute_applications(
        students,
        (),
        {"Python": 5},
        priority_by_course
    )

    assert accepted == ()
    assert waiting == ()

    # Тест 6. Повторяющийся ID студента
    expect_error(lambda: distribute_applications(
        (students[0], students[0]),
        (),
        {"Python": 2},
        priority_by_course
    ))

    # Тест 7. Несуществующий студент
    expect_error(lambda: distribute_applications(
        students,
        (Application(105, 99, "Python", 10),),
        {"Python": 2},
        priority_by_course
    ))

    # Тест 8. Повторная заявка
    expect_error(lambda: distribute_applications(
        students,
        (
            Application(105, 1, "Python", 10),
            Application(106, 1, "Python", 20)
        ),
        {"Python": 2},
        priority_by_course
    ))

    # Тест 9. Отрицательное количество мест
    expect_error(lambda: distribute_applications(
        students,
        (),
        {"Python": -1},
        priority_by_course
    ))

    # Тест 10. Некорректный ID студента
    expect_error(lambda: Student(0, "Алия", 1))

    # Тест 11. Неизвестный факультатив
    expect_error(lambda: distribute_applications(
        students,
        (Application(107, 1, "Java", 10),),
        {"Python": 2},
        priority_by_course
    ))

    # Тест 12. Неизменность входных данных
    original_students = students
    original_applications = applications

    distribute_applications(
        students,
        applications,
        {"Python": 2},
        priority_by_course
    )

    assert students == original_students
    assert applications == original_applications

    # Тест 13. Повторный вызов
    result1 = distribute_applications(
        students,
        applications,
        {"Python": 2},
        priority_by_course
    )

    result2 = distribute_applications(
        students,
        applications,
        {"Python": 2},
        priority_by_course
    )

    assert result1 == result2

    print("Все 13 тестов успешно пройдены!")


# ==========================================
# 5. PROCEDURAL SHELL
# ==========================================

def main():

    students = (
        Student(1, "Алия", 1),
        Student(2, "Дамир", 3),
        Student(3, "Мадина", 2),
        Student(4, "Арман", 4),
        Student(5, "Диас", 2),
        Student(6, "Аружан", 1)
    )

    applications = (
        Application(101, 1, "Python", 10),
        Application(102, 2, "Python", 20),
        Application(103, 3, "Python", 15),
        Application(104, 4, "Python", 30),
        Application(105, 5, "Java", 12),
        Application(106, 6, "Java", 18)
    )

    available_places = {
        "Python": 2,
        "Java": 1
    }

    print("=== РЕГИСТРАЦИЯ НА ФАКУЛЬТАТИВ ===")

    try:
        accepted, waiting = distribute_applications(
            students,
            applications,
            available_places,
            priority_by_course
        )

        students_dict = {
            student.student_id: student
            for student in students
        }

        print("\nПРИНЯТЫЕ ЗАЯВКИ:")

        for application in accepted:
            student = students_dict[application.student_id]

            print(
                f"Заявка №{application.application_id} | "
                f"{student.name} | "
                f"{application.elective} | "
                f"{student.study_year} курс"
            )

        print("\nОЧЕРЕДЬ ОЖИДАНИЯ:")

        if not waiting:
            print("Очередь отсутствует.")

        for application in waiting:
            student = students_dict[application.student_id]

            print(
                f"Заявка №{application.application_id} | "
                f"{student.name} | "
                f"{application.elective}"
            )

        print("\nВсего принято:", len(accepted))
        print("В очереди:", len(waiting))

    except ValueError as error:
        print("Ошибка:", error)


if __name__ == "__main__":
    run_tests()
    main()
