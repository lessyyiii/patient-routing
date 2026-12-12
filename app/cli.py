"""Короткие сообщения для ожидаемых ошибок команд обмена."""

import csv
import sys


def run_command(action):
    """Возвращает код 2 для ошибок пользователя, не скрывая неожиданные ошибки кода."""
    try:
        action()
    except UnicodeError:
        print("Ошибка: файл должен быть сохранён в кодировке UTF-8.", file=sys.stderr)
        return 2
    except csv.Error:
        print("Ошибка: нарушен формат CSV. Проверьте кавычки и разделитель ';'.", file=sys.stderr)
        return 2
    except FileNotFoundError as error:
        print(f"Ошибка: файл или папка не найдены: {error.filename}", file=sys.stderr)
        return 2
    except PermissionError:
        print("Ошибка: нет доступа к файлу. Проверьте права и закройте файл в другой программе.", file=sys.stderr)
        return 2
    except IsADirectoryError:
        print("Ошибка: вместо файла указана папка. Укажите полный путь к CSV-файлу.", file=sys.stderr)
        return 2
    except OSError:
        print("Ошибка: не удалось прочитать или записать файл. Проверьте путь и доступ к диску.", file=sys.stderr)
        return 2
    except ValueError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    return 0
