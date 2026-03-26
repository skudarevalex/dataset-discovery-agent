# Master Skill — Pipeline Orchestrator

## Purpose
Запускает четыре скилла в строгой цепочке: search → parse → filter → monitor.
Логирует статус каждого шага и прерывает цепочку при ошибке.

## INPUT FILES
Мастер не читает данные напрямую, но валидирует наличие:
- `config/criteria.json` — перед запуском search и filter
- `data/previous_run.json` — перед запуском monitor

## OUTPUT FILES
Мастер не пишет данных напрямую. Артефакты создаются дочерними скиллами:
- `data/raw_results.json` — пишет **search**
- `data/parsed.json` — пишет **parse**
- `data/datasets.json` — пишет **filter**
- `data/diff.json` — пишет **monitor**

## Pipeline

```
[STEP 1] skills/search   →  читает: config/criteria.json
                         →  пишет:  data/raw_results.json

[STEP 2] skills/parse    →  читает: data/raw_results.json
                         →  пишет:  data/parsed.json

[STEP 3] skills/filter   →  читает: data/parsed.json + config/criteria.json
                         →  пишет:  data/datasets.json

[STEP 4] skills/monitor  →  читает: data/datasets.json + data/previous_run.json
                         →  пишет:  data/diff.json
                         →  обновляет: data/previous_run.json
```

## Scripts
| Скрипт | Описание |
|---|---|
| `scripts/run_pipeline.py` | Точка входа: запускает все 4 скилла через subprocess последовательно |

## Run
```bash
cd skills/master
python scripts/run_pipeline.py
```

## Error handling
- Если любой шаг завершается с ненулевым кодом — пайплайн прерывается немедленно
- Каждый шаг логируется в stdout с префиксом `[STEP N/4]`
- После завершения пайплайна выводится итоговый статус и путь к `data/diff.json`
