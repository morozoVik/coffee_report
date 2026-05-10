import argparse
import csv
import sys
import os
from tabulate import tabulate
from reports import ReportFactory


def parse_arguments():
    """
    Парсит аргументы командной строки.

    Returns:
        Объект с аргументами --files и --report
    """
    parser = argparse.ArgumentParser(
        description='Генератор отчётов по метрикам YouTube-видео'
    )
    parser.add_argument(
        '--files',
        nargs='+',
        required=True,
        help='Пути к CSV файлам с данными (можно указать несколько)'
    )
    parser.add_argument(
        '--report',
        required=True,
        help='Название отчёта (например: clickbait)'
    )
    return parser.parse_args()


def validate_files(file_paths):
    """
    Проверяет, что все указанные файлы существуют.

    Args:
        file_paths: Список путей к файлам

    Raises:
        SystemExit: Если какой-то файл не найден
    """
    missing_files = [f for f in file_paths if not os.path.exists(f)]
    if missing_files:
        print(
            f"Ошибка: следующие файлы не найдены:\n"
            f"{chr(10).join(missing_files)}",
            file=sys.stderr
        )
        sys.exit(1)


def read_csv_files(file_paths):
    """
    Читает все CSV файлы и объединяет данные.

    Args:
        file_paths: Список путей к CSV файлам

    Returns:
        Список словарей, где каждый словарь - одна строка из CSV

    Raises:
        SystemExit: При ошибках чтения файлов или отсутствии нужных колонок
    """
    all_rows = []
    required_fields = {'title', 'ctr', 'retention_rate'}

    for file_path in file_paths:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)

                # Проверяем наличие обязательных колонок
                if reader.fieldnames:
                    missing_fields = required_fields - set(reader.fieldnames)
                    if missing_fields:
                        print(
                            f"Ошибка: в файле '{file_path}' отсутствуют "
                            f"обязательные колонки: {missing_fields}",
                            file=sys.stderr
                        )
                        sys.exit(1)

                # Читаем строки
                for row_num, row in enumerate(reader, start=2):
                    try:
                        # Конвертируем числовые поля
                        row['ctr'] = float(row['ctr'])
                        row['retention_rate'] = float(row['retention_rate'])
                        all_rows.append(row)
                    except (ValueError, KeyError) as e:
                        print(
                            f"Предупреждение: файл '{file_path}', строка {row_num}: "
                            f"не удалось преобразовать числа - {e}",
                            file=sys.stderr
                        )
                        continue

        except FileNotFoundError:
            # Эта ошибка уже обработана в validate_files, но на всякий случай
            print(f"Ошибка: файл '{file_path}' не найден", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(
                f"Ошибка при чтении файла '{file_path}': {e}",
                file=sys.stderr
            )
            sys.exit(1)

    return all_rows


def display_report(data, columns):
    """
    Выводит отчёт в виде таблицы в консоль.

    Args:
        data: Список словарей с данными для вывода
        columns: Список колонок для отображения
    """
    if not data:
        print("Нет данных, удовлетворяющих условиям отчёта.")
        return

    # Подготавливаем данные для таблицы
    table_data = []
    for row in data:
        table_data.append([row[col] for col in columns])

    # Выводим таблицу
    print(tabulate(
        table_data,
        headers=columns,
        tablefmt="grid",
        floatfmt=".2f"
    ))


def main():
    """Главная функция приложения."""
    # 1. Парсим аргументы
    args = parse_arguments()

    # 2. Проверяем существование файлов
    validate_files(args.files)

    # 3. Создаём нужный отчёт через фабрику
    try:
        report = ReportFactory.get_report(args.report)
    except ValueError as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        sys.exit(1)

    # 4. Читаем все CSV файлы
    all_data = read_csv_files(args.files)

    # 5. Применяем фильтрацию и сортировку
    filtered_data = report.filter_rows(all_data)
    sorted_data = report.sort_rows(filtered_data)

    # 6. Выводим результат
    columns = ['title', 'ctr', 'retention_rate']
    display_report(sorted_data, columns)


if __name__ == '__main__':
    main()