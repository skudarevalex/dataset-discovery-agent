# Search Skill — Source Discovery

## Purpose
Запрашивает 6 публичных источников датасетов и собирает сырые метаданные
о WSI-датасетах по патоморфологии рака молочной железы (HER2 IHC + lymph node metastasis).

## INPUT FILE
**Читает:** `config/criteria.json`
- Использует `search_terms` для формирования запросов к каждому источнику
- Использует `domains` для фокусировки поиска

## OUTPUT FILE
**Пишет:** `data/raw_results.json`
- Массив сырых записей от всех источников
- Формат каждой записи:
```json
{
  "source": "zenodo",
  "raw_metadata": { ... },
  "source_url": "https://..."
}
```

## Sources
| Источник | Метод доступа | Скрипт |
|---|---|---|
| TCIA | REST API (`services.cancerimagingarchive.net/nbia-api/`) | `scripts/search_tcia.py` |
| Zenodo | REST API (`zenodo.org/api/records`) | `scripts/search_zenodo.py` |
| Kaggle | `kaggle datasets list` CLI / API | `scripts/search_kaggle.py` |
| HuggingFace | `datasets` lib / HF API | `scripts/search_huggingface.py` |
| GitHub | GitHub Search API (README, topics) | `scripts/search_github.py` |
| PubMed | E-utilities API (статьи → DataAvailability) | `scripts/search_pubmed.py` |

Fallback: если API недоступен — `requests` + `BeautifulSoup` HTML-парсинг.

## Scripts
| Скрипт | Описание |
|---|---|
| `scripts/run_all.py` | Запускает все источники, мёржит результаты → `data/raw_results.json` |
| `scripts/search_tcia.py` | TCIA NBIA REST API |
| `scripts/search_zenodo.py` | Zenodo REST API |
| `scripts/search_kaggle.py` | Kaggle CLI / API |
| `scripts/search_huggingface.py` | HuggingFace Datasets API |
| `scripts/search_github.py` | GitHub Search API |
| `scripts/search_pubmed.py` | PubMed E-utilities |

## Run
```bash
cd skills/search
python scripts/run_all.py
```

## Environment variables
| Переменная | Источник | Обязательна? |
|---|---|---|
| `KAGGLE_USERNAME` | Kaggle | Да |
| `KAGGLE_KEY` | Kaggle | Да |
| `GITHUB_TOKEN` | GitHub (rate limit) | Нет |
| `HF_TOKEN` | HuggingFace | Нет |

## Notes
- Каждый скрипт источника работает независимо и возвращает список записей
- `run_all.py` конкатенирует все списки и пишет итоговый `raw_results.json`
- Не скачивать WSI-файлы — только метаданные
