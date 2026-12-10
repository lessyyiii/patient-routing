# Проектирование базы данных

Название базы: patient_routing.
СУБД: Microsoft SQL Server 2022.

Время поступления, начала обслуживания и освобождения ресурса
измеряется в целых минутах от начала симуляции.

Дата запуска хранится отдельно в формате UTC.

## Таблицы

| Таблица | Назначение |
|---|---|
| patient | Корректные исходные данные пациентов |
| resource | Справочник ресурсов |
| routing_run | История запусков распределения |
| routing_result | Результаты распределения по запускам |
| rejected | Некорректные входные данные и причины отклонения |

## ER-диаграмма

```mermaid
erDiagram
    PATIENT ||--o{ ROUTING_RESULT : "имеет результаты"
    RESOURCE o|--o{ ROUTING_RESULT : "назначается"
    ROUTING_RUN ||--o{ ROUTING_RESULT : "содержит"
    ROUTING_RUN ||--o{ REJECTED : "фиксирует ошибки"

    PATIENT {
        int id PK
        nvarchar code UK
        int triage
        int arrival_min
        nvarchar needs
        int duration_min
    }

    RESOURCE {
        int id PK
        nvarchar code UK
        nvarchar name
        nvarchar kind
        int free_at_min
    }

    ROUTING_RUN {
        int id PK
        datetime2 created_at
    }

    ROUTING_RESULT {
        int id PK
        int run_id FK
        int patient_id FK
        int resource_id FK
        int start_min
        int wait_min
        int sla_limit_min
        bit sla_ok
        nvarchar note
    }

    REJECTED {
        int id PK
        int run_id FK
        nvarchar source_code
        nvarchar raw_data
        nvarchar reason
    }
```

## Правила хранения

1. Каждая таблица имеет первичный ключ id.
2. Код пациента уникален в таблице patient.
3. Код ресурса уникален в таблице resource.
4. Приоритет пациента находится в диапазоне от 1 до 5.
5. Время поступления и исходного освобождения ресурса неотрицательно.
6. Продолжительность обслуживания положительна.
7. Для пациента допускается один результат в пределах одного запуска.
8. Связи результатов с пациентами, ресурсами и запусками
   оформляются внешними ключами.
9. Если подходящего ресурса нет, resource_id, start_min,
   wait_min и sla_ok остаются NULL. Причина записывается в note.
10. Отсутствие подходящего ресурса является результатом
    распределения, а не ошибкой входных данных.
11. Некорректные входные данные сохраняются в rejected.
    Ссылка на patient не требуется: запись могла не пройти проверку.
12. Допустимое ожидание сохраняется в результате,
    чтобы было видно, по какому пределу проверялся SLA.
13. free_at_min в resource — исходная доступность ресурса.
    Изменение его занятости во время симуляции не должно
    перезаписывать исходные данные справочника.