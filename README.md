# Dataset Discovery Agent for Breast Cancer Pathology WSI

![Python](https://img.shields.io/badge/Python-3.x-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## Обзор

**Dataset Discovery Agent** — инструмент для автоматического поиска, парсинга, фильтрации и мониторинга публичных датасетов цифровой патологии (WSI — Whole Slide Images) в области рака молочной железы. Агент обходит несколько публичных источников (Zenodo, TCIA, Kaggle, HuggingFace) и собирает метаданные в единый структурированный реестр.

Агент фокусируется на двух целевых доменах: **HER2 IHC** — датасеты с иммуногистохимической окраской HER2 и разметкой по классам 0 / 1+ / 2+ / 3+, и **Lymph Node Metastasis** — срезы лимфоузлов с разметкой метастазов (negative / micro / macro / ITC).

Основное назначение — помочь ML-инженерам и исследователям в области computational pathology быстро находить и отслеживать изменения в публично доступных WSI-датасетах для обучения DL-моделей.

---

## Архитектура

Пайплайн запускается через единую точку входа `master` и состоит из четырёх последовательных скиллов:

```mermaid
flowchart LR
    A([master\nrun_pipeline.py]) --> B

    subgraph B[search]
        B1[tcia] & B2[zenodo] & B3[kaggle] & B4[huggingface] & B5[manual]
        B6[run_all.py]
        B1 & B2 & B3 & B4 & B5 --> B6
    end

    B6 -->|data/raw_results.json| C[parse\nparse_results.py]
    C -->|data/parsed.json| D[filter\nfilter_datasets.py]
    D -->|data/datasets.json| E[monitor\nmonitor_diff.py]
    E -->|data/diff.json| F([done])
```

| Скилл | Что делает | Читает | Пишет |
|---|---|---|---|
| **search** | Запрашивает 5 источников, собирает сырые метаданные | `config/criteria.json` | `data/raw_results_<source>.json` |
| **parse** | Нормализует к единой output schema, определяет domain и modality | `data/raw_results_*.json` | `data/parsed.json` |
| **filter** | Применяет критерии HER2/LN, дедуплицирует по DOI/id | `data/parsed.json` | `data/datasets.json` |
| **monitor** | Diff с предыдущим прогоном, фиксирует новые/удалённые/изменённые | `data/datasets.json` + `data/previous_run.json` | `data/diff.json` |

---

## Реестр датасетов

Текущее состояние реестра (`data/datasets.json`) — 14 датасетов:

### HER2 IHC (8 датасетов)

| Название | WSI | Модальность | Лицензия | Источник |
|---|---|---|---|---|
| [HER2-IHC-40x-WSI](https://zenodo.org/record/15179608) | 107 | IHC | CC BY-SA | Zenodo |
| [HER2-IHC-40x](https://zenodo.org/record/15179607) | — | IHC | CC BY-SA | Zenodo |
| [HER2match](https://zenodo.org/record/15797050) | 17 | H&E + IHC | CC BY-NC-SA 4.0 | Zenodo |
| [HER2 Scoring Contest Nottingham 2016](https://warwick.ac.uk/fac/cross_fac/tia/software/her2contest) | ~86 | IHC | research only | Warwick TIA |
| [ACROBAT](https://doi.org/10.48723/hgx2-6871) | — | H&E + IHC | CC BY 4.0 | DRYAD |
| [Multiplex histology IHC — ER, PR, HER2, Ki67](https://zenodo.org/record/18938721) | — | H&E + IHC | CC BY 4.0 | Zenodo |
| [Breast Cancer IHC image generation metadata](https://zenodo.org/record/17200604) | — | IHC | CC BY 4.0 | Zenodo |
| [ssa-breast-ihc-profiles](https://huggingface.co/datasets/electricsheepafrica/ssa-breast-ihc-profiles) | — | IHC | CC BY-NC 4.0 | HuggingFace |

### Lymph Node Metastasis (6 датасетов)

| Название | WSI | Модальность | Лицензия | Источник |
|---|---|---|---|---|
| [CAMELYON16](https://camelyon16.grand-challenge.org/) | 400 | H&E | CC0 | Grand Challenge |
| [CAMELYON17](https://camelyon17.grand-challenge.org/) | 1000 | H&E | CC0 | Grand Challenge |
| [Camelyon+ 2025](https://doi.org/10.57760/sciencedb.16442) | 1399 | H&E | CC BY 4.0 | ScienceDB |
| [SLN-Breast (TCIA)](https://doi.org/10.7937/tcia.2019.3xbn2jcc) | 130 | H&E | CC BY 3.0 | TCIA |
| [A Blood Dataset from Camelyon 17](https://zenodo.org/record/11268269) | — | H&E | CC0 | Zenodo |
| [PathoROB-camelyon](https://huggingface.co/datasets/bifold-pathomics/PathoROB-camelyon) | — | — | CC0 1.0 | HuggingFace |

---

## Структура проекта

```
dataset-discovery-agent/
├── CLAUDE.md                        # инструкции для Claude Code
├── README.md
├── .env.example                     # шаблон переменных окружения
├── .gitignore
├── requirements.txt
│
├── config/
│   └── criteria.json                # критерии фильтрации и поисковые запросы
│
├── data/
│   ├── datasets.json                # финальный реестр (продукт пайплайна)
│   ├── previous_run.json            # снимок предыдущего прогона (для diff)
│   └── diff.json                    # отчёт последнего прогона
│
└── skills/
    ├── master/
    │   ├── SKILL.md
    │   └── scripts/run_pipeline.py  # точка входа
    ├── search/
    │   ├── SKILL.md
    │   └── scripts/
    │       ├── run_all.py           # мерж всех источников
    │       ├── search_tcia.py
    │       ├── search_zenodo.py
    │       ├── search_kaggle.py
    │       ├── search_huggingface.py
    │       ├── search_manual.py     # вручную верифицированный список
    │       ├── search_github.py     # заглушка
    │       └── search_pubmed.py     # заглушка
    ├── parse/
    │   ├── SKILL.md
    │   └── scripts/parse_results.py
    ├── filter/
    │   ├── SKILL.md
    │   └── scripts/filter_datasets.py
    └── monitor/
        ├── SKILL.md
        └── scripts/monitor_diff.py
```

---

## Быстрый старт

```bash
git clone https://github.com/skudarevalex/dataset-discovery-agent.git
cd dataset-discovery-agent

pip install -r requirements.txt

cp .env.example .env
# Отредактируйте .env — добавьте KAGGLE_API_TOKEN

python skills/master/scripts/run_pipeline.py
```

Результат — `data/datasets.json` с актуальным реестром и `data/diff.json` с изменениями.

---

## Источники

| Источник | Метод доступа | Статус |
|---|---|---|
| Zenodo | REST API | ✅ реализован |
| TCIA | REST API (NBIA) | ✅ реализован |
| Kaggle | API (`KAGGLE_API_TOKEN`) | ✅ реализован |
| HuggingFace Datasets | HF API | ✅ реализован |
| GitHub Search | GitHub Search API | ❌ заглушка |
| PubMed | E-utilities API | ❌ заглушка |
| Ручной список | `search_manual.py` | ✅ 9 верифицированных датасетов |

---

## Формат выходных данных

Каждая запись в `data/datasets.json`:

```json
{
  "id": "camelyon16",
  "name": "CAMELYON16",
  "domain": "lymph_node_metastasis",
  "task_types": [],
  "wsi_count": 400,
  "label_types": ["slide_level", "pixel_level"],
  "label_classes": ["negative", "macro"],
  "modality": "H&E",
  "access": "open",
  "license": "CC0",
  "source_url": "https://camelyon16.grand-challenge.org/",
  "doi": "10.5524/100439",
  "hosting": "manual",
  "year": null,
  "last_updated": null,
  "notes": ""
}
```

| Поле | Описание |
|---|---|
| `id` | Уникальный slug (slugify от name) |
| `domain` | `her2_ihc` / `lymph_node_metastasis` / `other` |
| `wsi_count` | Число слайдов (null если неизвестно) |
| `label_types` | `slide_level` / `pixel_level` |
| `label_classes` | Классы разметки (0/1+/2+/3+ или negative/micro/macro/ITC) |
| `modality` | IHC / H&E / H&E + IHC |
| `access` | `open` / `registration` / `restricted` |
| `hosting` | Площадка размещения данных |

---

## Критерии фильтрации

**HER2 IHC** — принять, если выполняется одно из условий:
- Сигнал HER2 **и** сигнал IHC/immunohistochem
- Сигнал HER2 **и** сигнал WSI/pathology/histology

Отклонить при наличии в названии/описании: `expression`, `RNA`, `gene`, `DCE`, `MRI`, `radiol`.

**Lymph Node Metastasis** — принять, если:
- Сигнал `lymph node` / `camelyon` / `sentinel`
- **И** сигнал `metastasis` / `breast cancer` / `carcinoma` / `tumor` **или** WSI/pathology

Отклонить при модальности MR / CT / MG (радиология без гистологии).

**Дедупликация:** сначала по `doi`, затем по `id`. При совпадении — оставляется запись с большим числом заполненных полей.

---

## Известные ограничения

- **9 из 14 датасетов взяты из ручного списка** (`search_manual.py`) — автоматический поиск по TCIA/Zenodo/HF/Kaggle возвращает мало релевантных WSI-датасетов патологии, так как они хостятся преимущественно на Grand Challenge и GDC Portal (без реализованного API-доступа)
- **GitHub и PubMed скрипты не реализованы** — заглушки, планируется в следующих итерациях
- **`wsi_count` заполнен только у 33 из 745 raw-записей** — API источников редко указывают число слайдов в метаданных
- `label_types` / `label_classes` / `task_types` заполнены только у ручных записей

---

## Контекст

Учебный проект в рамках курса анализа данных, Университет ИТМО. Цель — освоить построение многоскильного агента для автоматизации рутинных задач сбора и мониторинга данных в области computational pathology.
