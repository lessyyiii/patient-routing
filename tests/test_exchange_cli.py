"""Пользовательские ошибки обмена: сообщение, ненулевой код, без traceback."""

import subprocess
import sys
from pathlib import Path

import pytest

from app.cli import run_command


ROOT = Path(__file__).resolve().parents[1]
HEADER = "Код;Наименование;Вид;СвободенСМинуты\n"


@pytest.mark.parametrize(
    "content, expected",
    [
        (b"wrong\n", "Неверный заголовок"),
        (HEADER.encode(), "не содержит ресурсов"),
        ((HEADER + 'D-1;Врач;терапевт;-1\n').encode(), "вне допустимого диапазона"),
        ((HEADER + 'D-1;Врач;терапевт;abc\n').encode(), "целым числом"),
        ((HEADER + 'D-1;Врач;терапевт\n').encode(), "ровно 4 поля"),
        ((HEADER + '"D-1;Врач;терапевт;0\n').encode(), "формат CSV"),
        (b"\xff\xfe\x00", "UTF-8"),
    ],
)
def test_bad_csv_command_has_short_error_without_traceback(tmp_path, content, expected):
    path = tmp_path / "bad.csv"
    path.write_bytes(content)
    result = subprocess.run(
        [sys.executable, "-m", "app.import_1c", "--file", str(path)],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False,
    )

    assert result.returncode == 2
    assert expected in result.stderr
    assert result.stderr.startswith("Ошибка:")
    assert "Traceback" not in result.stderr
    assert result.stdout == ""


def test_missing_csv_command_has_short_error(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "app.import_1c", "--file", str(tmp_path / "missing.csv")],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 2
    assert "не найдены" in result.stderr
    assert "Traceback" not in result.stderr


def test_directory_instead_of_csv_has_short_error(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "app.import_1c", "--file", str(tmp_path)],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 2
    # Windows может сообщать PermissionError вместо IsADirectoryError.
    assert result.stderr.startswith("Ошибка:")
    assert "Traceback" not in result.stderr


def test_unexpected_programming_error_is_not_hidden():
    def broken_action():
        raise TypeError("programming error")

    with pytest.raises(TypeError):
        run_command(broken_action)


def test_success_returns_zero():
    assert run_command(lambda: None) == 0


def test_permission_error_has_short_message(capsys):
    def denied():
        raise PermissionError("private technical details")

    assert run_command(denied) == 2
    output = capsys.readouterr().err
    assert "нет доступа" in output
    assert "private technical details" not in output
