# Parse Skill — Schema Normalization

## Purpose
Нормализует сырые ответы из всех источников к единой output schema проекта.
Заполняет все обязательные поля; недоступные поля помечает `null`.

## INPUT FILE
**Читает:** `data/raw_results.json`
- Массив сырых записей от search-скилла
- Каждая запись содержит `source`, `raw_metadata`, `source_url`

## OUTPUT FILE
**Пишет:** `data/parsed.json`
- Массив объектов, соответствующих output schema проекта
- Формат каждого объекта:
```json
{
  "id": "...",
  "name": "...",
  "domain": "her2_ihc | lymph_node_metastasis | other",
  "task_types": [...],
  "wsi_count": 0,
  "label_types": [...],
  "label_classes": [...],
  "modality": "...",
  "access": "...",
  "license": "...",
  "source_url": "...",
  "doi": "...",
  "hosting": "...",
  "year": 0,
  "last_updated": "...",
  "notes": ""
}
```

## Scripts
| Скрипт | Описание |
|---|---|
| `scripts/parse_results.py` | Читает `data/raw_results.json`, нормализует каждую запись по источнику, пишет `data/parsed.json` |

## Run
```bash
cd skills/parse
python scripts/parse_results.py
```

## Notes
- Дубли на этом этапе **не удаляются** — это задача filter-скилла
- Если обязательное поле не извлекается — ставится `null`, запись не отбрасывается
- `domain` определяется эвристически по ключевым словам в названии и описании
- `id` генерируется как slug из `name` (lowercase, дефисы вместо пробелов)
- Логика нормализации специфична для каждого источника (разные структуры ответов)
