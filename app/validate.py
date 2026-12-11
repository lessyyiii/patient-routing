"""Проверка исходных данных без обращения к базе."""


def check_text(value, field, max_length):
    """Проверяет обязательную строку и её длину."""
    if not isinstance(value, str) or not value.strip():
        return [f"{field}: значение не заполнено"]

    if len(value) > max_length:
        return [f"{field}: допускается не более {max_length} символов"]

    return []


def validate_patient(patient):
    """Возвращает список ошибок пациента."""
    errors = []

    errors.extend(check_text(patient.pid, "Код пациента", 32))
    errors.extend(check_text(patient.needs, "Требуемый ресурс", 64))

    if type(patient.triage) is not int:
        errors.append("Приоритет должен быть целым числом")
    elif not 1 <= patient.triage <= 5:
        errors.append("Приоритет должен быть от 1 до 5")

    if type(patient.arrival) is not int:
        errors.append("Время поступления должно быть целым числом")
    elif patient.arrival < 0:
        errors.append("Время поступления не может быть отрицательным")

    if type(patient.duration) is not int:
        errors.append("Длительность должна быть целым числом")
    elif patient.duration <= 0:
        errors.append("Длительность должна быть положительной")

    return errors


def validate_resource(resource):
    """Возвращает список ошибок ресурса."""
    errors = []

    errors.extend(check_text(resource.name, "Название ресурса", 128))
    errors.extend(check_text(resource.kind, "Вид ресурса", 64))

    if type(resource.free_at) is not int:
        errors.append("Время освобождения должно быть целым числом")
    elif resource.free_at < 0:
        errors.append("Время освобождения не может быть отрицательным")

    return errors
