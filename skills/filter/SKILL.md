# Filter Skill — Deduplication & Criteria Filtering

## Purpose
Применяет критерии включения/отклонения для двух целевых доменов,
удаляет дубликаты, формирует финальный реестр датасетов.

## INPUT FILES
**Читает:**
1. `data/parsed.json` — нормализованные записи от parse-скилла
2. `config/criteria.json` — правила фильтрации (accepted_formats, reject_if и др.)

## OUTPUT FILE
**Пишет:** `data/datasets.json`
- Финальный реестр датасетов, прошедших все проверки
- Тот же формат объектов, что и `parsed.json` (output schema)

## Filter rules

### HER2 IHC (`domain == "her2_ihc"`) — принять, если:
- Модальность — IHC-окраска (не H&E с HER2-статусом)
- Есть лейблы ≥ 2 классов из: `0`, `1+`, `2+`, `3+`
- Формат — WSI (`svs` / `ndpi` / `tiff` / `mrxs`) или задокументированные патчи из WSI

### Lymph node metastasis (`domain == "lymph_node_metastasis"`) — принять, если:
- Ткань — лимфоузел (не первичная опухоль)
- Есть slide-level лейбл метастаза (`positive` / `negative`)
- Бонус (не обязательно): `micro` / `macro` / `ITC` разметка

### Отклонить, если:
- Только H&E с HER2 status без IHC-изображений
- `wsi_count == null` (нет информации о количестве слайдов)
- `access == "restricted"` (требуется индивидуальное рассмотрение заявки)

### Дедупликация (порядок приоритета):
1. По полю `doi` (если не `null`)
2. По полю `id` (нормализованному slug)
При совпадении — оставляется запись с большим `wsi_count`.

## Scripts
| Скрипт | Описание |
|---|---|
| `scripts/filter_datasets.py` | Читает `data/parsed.json` + `config/criteria.json`, применяет правила, пишет `data/datasets.json` |

## Run
```bash
cd skills/filter
python scripts/filter_datasets.py
```

## Notes
- Записи с `domain == "other"` отклоняются автоматически
- Причина отклонения каждой записи логируется в stdout для отладки
