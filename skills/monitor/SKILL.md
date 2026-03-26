# Monitor Skill — Diff & Alerts

## Purpose
Сравнивает текущий реестр с предыдущим прогоном.
Формирует отчёт об изменениях: новые, удалённые, изменённые датасеты.
Обновляет снимок для следующего прогона.

## INPUT FILES
**Читает:**
1. `data/datasets.json` — текущий реестр (результат filter-скилла)
2. `data/previous_run.json` — снимок датасетов предыдущего прогона

## OUTPUT FILES
**Пишет:**
1. `data/diff.json` — отчёт об изменениях (новый файл каждый прогон)
2. `data/previous_run.json` — **перезаписывает** текущим состоянием `datasets.json`

> ⚠️ `data/previous_run.json` изменяет **только** monitor-скилл.
> Никакой другой скилл не должен его касаться.

## Output format (diff.json)
```json
{
  "run_date": "YYYY-MM-DD",
  "new_datasets": [ { ...dataset object... } ],
  "removed_datasets": [ { ...dataset object... } ],
  "changed_fields": [
    {
      "id": "camelyon16",
      "field": "wsi_count",
      "old": 399,
      "new": 400
    }
  ]
}
```

## Scripts
| Скрипт | Описание |
|---|---|
| `scripts/monitor_diff.py` | Читает `data/datasets.json` + `data/previous_run.json`, вычисляет diff, пишет `data/diff.json`, обновляет `data/previous_run.json` |

## Run
```bash
cd skills/monitor
python scripts/monitor_diff.py
```

## Notes
- Если `previous_run.json` пуст (`{}` или `[]`) — первый прогон:
  все датасеты из `datasets.json` считаются новыми, `removed_datasets` = []
- Сравнение ведётся по полю `id`
- Отслеживаются изменения всех полей schema, **кроме** `last_updated` и `notes`
- `previous_run.json` перезаписывается в самом конце, после успешной записи `diff.json`
