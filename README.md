# Coffee Report CLI

CLI приложение для анализа метрик YouTube-видео из CSV файлов.
Формирует отчёты по заданным критериям.

## Функциональность

- Чтение одного или нескольких CSV файлов с метриками
- Формирование отчёта "clickbait" (видео с CTR > 15% и удержанием < 40%)
- Вывод результатов в виде таблицы в консоль
- Сортировка результатов по убыванию CTR
- Расширяемая архитектура для добавления новых отчётов

## Установка

### Клонирование репозитория
```
git clone https://github.com/morozoVik/coffee_report.git
cd coffee_report
pip install -r requirements.txt
```

### Создание виртуального окружения
```
python -m venv venv
```
### Активация виртуального окружения

#### Windows:
```
venv\Scripts\activate
```

#### Mac/Linux:
```
source venv/bin/activate
```

### Установка зависимостей
```
pip install -r requirements-dev.txt
```

## Использование
```
python main.py --files stats1.csv stats2.csv --report clickbait
```

## Пример вывода
```
![Скриншот работы](screenshot.png)
```

## Отчёт clickbait
Условия отбора: ctr > 15 и retention_rate < 40.
Сортировка: по убыванию CTR.
Выводимые колонки: title, ctr, retention_rate.

## Тестирование
```
pip install -r requirements-dev.txt
pytest tests/ -v --cov=.
```

## Добавление нового отчёта

- Унаследоваться от BaseReport в reports.py
- Реализовать filter_rows() и sort_rows()
- Зарегистрировать в ReportFactory._reports