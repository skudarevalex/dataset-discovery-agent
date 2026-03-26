# Dataset Discovery Agent — CLAUDE.md

## Project purpose
Автоматический поиск и мониторинг публичных WSI-датасетов для задач патоморфологии рака молочной железы. Два целевых домена:
- **HER2 IHC WSI** — слайды с ИГХ-окраской HER2, лейблы 0 / 1+ / 2+ / 3+
- **Lymph node metastasis WSI** — срезы лимфоузлов с метастазами (категории: negative / micro / macro / ITC)

Назначение датасетов: обучение ML/DL-моделей для computational pathology.

---

## Directory layout

```
dataset-discovery-agent/
├── CLAUDE.md
├── skills/
│   ├── master/SKILL.md          # оркестратор — запускает всё
│   ├── search/SKILL.md          # Skill 1: поиск по источникам
│   │   └── scripts/             # per-source Python-скрипты
│   ├── parse/SKILL.md           # Skill 2: парсинг → структура
│   │   └── scripts/
│   ├── filter/SKILL.md          # Skill 3: дедупликация + фильтрация
│   │   └── scripts/
│   └── monitor/SKILL.md         # Skill 4: diff + алерты
│       └── scripts/
├── data/
│   ├── datasets.json            # итоговый реестр найденных датасетов
│   └── previous_run.json        # снимок предыдущего запуска (для diff)
└── config/
    └── criteria.json            # критерии фильтрации
```

---

## Architecture rules

**Пайплайн всегда запускается через master-скилл**, который оркестрирует четыре скилла в цепочке:
`search → parse → filter → monitor`

Каждый скилл — атомарный: читает входной файл, пишет выходной файл, не знает о соседях.

**Интерфейс между скиллами — файлы в `data/`:**
- `search` → пишет `data/raw_results.json`
- `parse` → читает raw, пишет `data/parsed.json`
- `filter` → читает parsed, пишет `data/datasets.json`
- `monitor` → читает datasets.json + previous_run.json, пишет `data/diff.json`

---

## Target sources (Skill 1)

| Источник | Метод доступа |
|---|---|
| TCIA | REST API (`https://services.cancerimagingarchive.net/nbia-api/`) |
| Zenodo | REST API (`https://zenodo.org/api/records`) |
| Kaggle | `kaggle datasets list` CLI или API |
| HuggingFace Datasets | `datasets` Python lib или HF API |
| GitHub | GitHub Search API (поиск по README, topics) |
| PubMed | E-utilities API (поиск статей → DataAvailability) |

Если API недоступен — fallback на `requests` + HTML-парсинг с `BeautifulSoup`.

---

## Output schema (datasets.json)

Каждый датасет в реестре — объект:

```json
{
  "id": "camelyon16",
  "name": "CAMELYON16",
  "domain": "lymph_node_metastasis",
  "task_types": ["detection", "classification"],
  "wsi_count": 400,
  "label_types": ["slide_level", "pixel_level"],
  "label_classes": ["negative", "macro"],
  "modality": "H&E",
  "access": "open",
  "license": "CC0",
  "source_url": "https://camelyon16.grand-challenge.org/",
  "doi": "10.5524/100439",
  "hosting": "AWS Open Data",
  "year": 2016,
  "last_updated": "2025-01-01",
  "notes": ""
}
```

Поле `domain` — одно из: `her2_ihc` | `lymph_node_metastasis` | `other`

---

## Filter criteria (Skill 3 rules)

**HER2 IHC** — принять, если:
- Изображения — именно IHC-окраска (не H&E с HER2-статусом)
- Есть лейблы хотя бы двух из классов: 0, 1+, 2+, 3+
- Формат — WSI (svs / ndpi / tiff / mrxs) или задокументированные патчи из WSI

**Lymph node metastasis** — принять, если:
- Ткань — лимфоузел (не первичная опухоль)
- Есть хотя бы slide-level лейбл метастаза (positive/negative)
- Бонус: micro / macro / ITC разметка

**Отклонить**, если:
- Только H&E с HER2 status (без IHC-изображений)
- Нет информации о количестве слайдов
- Требуется индивидуальное рассмотрение заявки на доступ (не open / registration)

---

## Monitor output (diff.json)

```json
{
  "run_date": "2025-03-24",
  "new_datasets": [...],
  "removed_datasets": [...],
  "changed_fields": [
    {"id": "camelyon16", "field": "wsi_count", "old": 399, "new": 400}
  ]
}
```

---

## Environment

- **OS:** Windows (Claude Code через VS Code)
- **Python:** 3.x, стандартные библиотеки + `requests`, `pandas`, `beautifulsoup4`
- **Запуск скриптов:** `python scripts/<script>.py` из директории скилла

---

## NEVER

- Не скачивать WSI-файлы — только метаданные
- Не хардкодить API-ключи в коде (использовать переменные окружения)
- Не изменять `data/previous_run.json` в процессе работы — только monitor-скилл перезаписывает его в конце
- Не объединять логику двух скиллов в одном скрипте

---

## Compact Instructions

При сжатии контекста сохранять в приоритете:
1. Интерфейсы между скиллами (какой файл читает/пишет каждый скилл)
2. Output schema датасета
3. Filter criteria (правила включения/отклонения)
4. Директивы NEVER
