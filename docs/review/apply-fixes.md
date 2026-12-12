# Как применить исправления по отзыву

Патч подготовлен для версии `main` с коммитом `dbbba7b`.
Не заменяйте целиком рабочую папку с `.env`, `.git` и базой 1С.
Схема SQL и том Docker не меняются.

1. Сохраните файл `teacher-review.patch` в корень рабочего `patient-routing`.
2. В VS Code сохраните открытые файлы и выполните `git status --short`.
   Если изменены исходники, кроме локального `.vscode/settings.json`,
   сначала сохраните эти изменения отдельно: проверка патча может не пройти.
3. Создайте ветку:

```powershell
git switch main
git pull --ff-only origin main
git switch -c fix/teacher-review
```

4. Сначала только проверьте применимость:

```powershell
git apply --check --whitespace=error .\teacher-review.patch
```

Если есть ошибка, не продолжайте: покажите её для разбора.
Проверка сама не меняет исходники. Если вывода нет, примените патч:

```powershell
git apply --whitespace=error .\teacher-review.patch
```

5. Соберите контейнер и выполните проверки:

```powershell
docker compose build app
docker compose run --rm --no-deps app python -m pytest tests t18_patient_routing -v
docker compose run --rm --no-deps app python -m flake8 app tests t18_patient_routing/core.py t18_patient_routing/demo.py --max-line-length=120
docker compose run --rm --no-deps app python -m t18_patient_routing.demo --scenario overload --patients 1000 --resources 1
docker compose run --rm --no-deps app python -m t18_patient_routing.demo --scenario overload --patients 1000 --resources 5
```

Ожидается 82 теста без ошибок, линтер без замечаний.
Проверьте рабочий расчёт, импорт и экспорт командами из `teacher-review.md`.
Не применяйте `docker compose down -v`: удалять данные не требуется.

6. После проверок подготовьте изменения:

```powershell
git add -A -- app tests t18_patient_routing README.md docs .github/workflows/ci.yml
git diff --cached --stat
git commit -m "Исправлены замечания: алгоритм, перегрузка и ошибки CSV"
git push -u origin fix/teacher-review
```

Файл патча и `.vscode/settings.json` этими командами не добавляются.
На GitHub создать Pull Request в `main`; дождаться зелёных проверок.
Описание изменений — `docs/review/teacher-review.md`.

Полный ZIP содержит ту же исправленную версию для отдельного просмотра.
Он не содержит `.env`, `.git`, рабочей базы или паролей.
Не распаковывайте его поверх рабочей папки без проверки.
