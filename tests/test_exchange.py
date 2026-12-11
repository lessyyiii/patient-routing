import csv

import pytest

from app.import_1c import HEADERS, read_resources


BASE_ROW = ["D-001", "Врач-1", "терапевт", "0"]


def write_csv(tmp_path, rows, encoding="utf-8-sig", header=None):
    path = tmp_path / "resources.csv"

    with path.open("w", encoding=encoding, newline="") as source:
        writer = csv.writer(source, delimiter=";")
        writer.writerow(HEADERS if header is None else header)
        writer.writerows(rows)

    return path


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_csv_supports_utf8_with_and_without_bom(tmp_path, encoding):
    path = write_csv(tmp_path, [BASE_ROW], encoding=encoding)

    assert read_resources(path) == [
        ("D-001", "Врач-1", "терапевт", 0)
    ]


@pytest.mark.parametrize(
    "value, valid",
    [
        ("0", True),
        ("2147483647", True),
        ("-1", False),
        ("2147483648", False),
        ("abc", False),
        ("1.5", False),
    ],
)
def test_availability_boundaries(tmp_path, value, valid):
    row = BASE_ROW.copy()
    row[3] = value
    path = write_csv(tmp_path, [row])

    if valid:
        assert read_resources(path)[0][3] == int(value)
    else:
        with pytest.raises(ValueError):
            read_resources(path)


@pytest.mark.parametrize("field", [0, 1])
def test_duplicate_code_or_name_is_rejected(tmp_path, field):
    second = ["S-001", "Хирург-1", "хирург", "0"]
    second[field] = BASE_ROW[field]
    path = write_csv(tmp_path, [BASE_ROW, second])

    with pytest.raises(ValueError):
        read_resources(path)


def test_wrong_header_is_rejected(tmp_path):
    path = write_csv(tmp_path, [BASE_ROW], header=["wrong"])

    with pytest.raises(ValueError):
        read_resources(path)


def test_empty_resource_list_is_rejected(tmp_path):
    path = write_csv(tmp_path, [])

    with pytest.raises(ValueError):
        read_resources(path)


@pytest.mark.parametrize(
    "field, length, valid",
    [
        (0, 32, True),
        (0, 33, False),
        (1, 128, True),
        (1, 129, False),
        (2, 64, True),
        (2, 65, False),
    ],
)
def test_text_length_boundaries(tmp_path, field, length, valid):
    row = BASE_ROW.copy()
    row[field] = "x" * length
    path = write_csv(tmp_path, [row])

    if valid:
        assert read_resources(path)[0][field] == row[field]
    else:
        with pytest.raises(ValueError):
            read_resources(path)


def test_quoted_name_with_separator_is_preserved(tmp_path):
    name = 'Врач; кабинет "А"'
    row = ["D-001", name, "терапевт", "0"]
    path = write_csv(tmp_path, [row])

    assert read_resources(path)[0][1] == name
