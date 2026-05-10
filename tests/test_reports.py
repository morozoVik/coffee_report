import pytest
import csv
import tempfile
import os
import sys
from unittest.mock import patch
from io import StringIO

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reports import ClickbaitReport, ReportFactory, BaseReport
import main


# ============= Тесты для логики отчётов =============

class TestClickbaitReport:
    """Тесты для отчёта ClickbaitReport"""

    def test_filter_correct_rows(self):
        """Проверяет, что фильтрация работает по условиям: CTR > 15 и retention < 40"""
        report = ClickbaitReport()
        rows = [
            {'title': 'Video 1', 'ctr': 20.0, 'retention_rate': 35.0},  # Подходит
            {'title': 'Video 2', 'ctr': 10.0, 'retention_rate': 35.0},  # CTR низкий
            {'title': 'Video 3', 'ctr': 20.0, 'retention_rate': 50.0},  # Удержание высокое
            {'title': 'Video 4', 'ctr': 15.0, 'retention_rate': 39.0},  # CTR равно 15 (не подходит)
            {'title': 'Video 5', 'ctr': 16.0, 'retention_rate': 39.0},  # Подходит
            {'title': 'Video 6', 'ctr': 18.0, 'retention_rate': 40.0},  # retention равно 40 (не подходит)
        ]

        filtered = report.filter_rows(rows)

        assert len(filtered) == 2
        titles = [row['title'] for row in filtered]
        assert 'Video 1' in titles
        assert 'Video 5' in titles

    def test_sort_by_ctr_descending(self):
        """Проверяет сортировку по убыванию CTR"""
        report = ClickbaitReport()
        rows = [
            {'title': 'Video A', 'ctr': 25.0, 'retention_rate': 30.0},
            {'title': 'Video B', 'ctr': 18.5, 'retention_rate': 30.0},
            {'title': 'Video C', 'ctr': 30.0, 'retention_rate': 30.0},
            {'title': 'Video D', 'ctr': 22.0, 'retention_rate': 30.0},
        ]

        sorted_rows = report.sort_rows(rows)

        ctr_values = [row['ctr'] for row in sorted_rows]
        assert ctr_values == [30.0, 25.0, 22.0, 18.5]

    def test_empty_list_handling(self):
        """Проверяет обработку пустого списка"""
        report = ClickbaitReport()

        filtered = report.filter_rows([])
        assert filtered == []

        sorted_rows = report.sort_rows([])
        assert sorted_rows == []


class TestReportFactory:
    """Тесты для фабрики отчётов"""

    def test_get_existing_report(self):
        """Проверяет получение существующего отчёта"""
        report = ReportFactory.get_report('clickbait')
        assert isinstance(report, ClickbaitReport)

    def test_get_nonexistent_report(self):
        """Проверяет, что при запросе неизвестного отчёта возникает ошибка"""
        with pytest.raises(ValueError, match="Неизвестный отчёт"):
            ReportFactory.get_report('unknown_report')

    def test_register_new_report(self):
        """Проверяет возможность регистрации нового отчёта"""

        class CustomReport(BaseReport):
            def filter_rows(self, rows):
                return rows

            def sort_rows(self, rows):
                return rows

        ReportFactory.register_report('custom', CustomReport)
        report = ReportFactory.get_report('custom')
        assert isinstance(report, CustomReport)


# ============= Тесты для работы с CSV файлами =============

class TestCSVReading:
    """Тесты для функции read_csv_files"""

    @pytest.fixture
    def valid_csv_file(self):
        """Создаёт временный CSV файл с корректными данными"""
        data = [
            ['title', 'ctr', 'retention_rate', 'views'],
            ['Video 1', '20.5', '35.0', '1000'],
            ['Video 2', '10.0', '80.0', '500'],
            ['Video 3', '18.0', '38.0', '2000'],
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            return f.name

    @pytest.fixture
    def second_csv_file(self):
        """Создаёт второй CSV файл для проверки объединения"""
        data = [
            ['title', 'ctr', 'retention_rate', 'likes'],
            ['Video 4', '22.0', '30.0', '300'],
            ['Video 5', '19.0', '42.0', '200'],
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            return f.name

    def test_read_single_csv(self, valid_csv_file):
        """Проверяет чтение одного CSV файла"""
        rows = main.read_csv_files([valid_csv_file])

        assert len(rows) == 3
        assert rows[0]['title'] == 'Video 1'
        assert rows[0]['ctr'] == 20.5
        assert rows[0]['retention_rate'] == 35.0

    def test_read_multiple_csv_files(self, valid_csv_file, second_csv_file):
        """Проверяет чтение нескольких CSV файлов (объединение данных)"""
        rows = main.read_csv_files([valid_csv_file, second_csv_file])

        assert len(rows) == 5  # 3 + 2
        titles = [row['title'] for row in rows]
        assert 'Video 1' in titles
        assert 'Video 4' in titles
        assert 'Video 5' in titles

    def test_missing_required_columns(self):
        """Проверяет, что при отсутствии обязательных колонок программа завершается с ошибкой"""
        # Создаём CSV без колонки 'title'
        data = [
            ['name', 'ctr', 'retention_rate'],
            ['Video 1', '20.5', '35.0'],
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            bad_file = f.name

        with pytest.raises(SystemExit):
            main.read_csv_files([bad_file])

        os.unlink(bad_file)

    def test_invalid_numeric_values(self, capsys):
        """Проверяет, что строки с некорректными числами пропускаются с предупреждением"""
        data = [
            ['title', 'ctr', 'retention_rate'],
            ['Video 1', 'invalid', '35.0'],
            ['Video 2', '20.0', 'not_a_number'],
            ['Video 3', '18.0', '38.0'],
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            test_file = f.name

        rows = main.read_csv_files([test_file])

        # Только корректная строка должна быть прочитана
        assert len(rows) == 1
        assert rows[0]['title'] == 'Video 3'

        # Проверяем, что были выведены предупреждения
        captured = capsys.readouterr()
        assert 'Предупреждение' in captured.err

        os.unlink(test_file)

    def test_empty_csv(self):
        """Проверяет обработку пустого CSV файла (только заголовки)"""
        data = [['title', 'ctr', 'retention_rate']]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            empty_file = f.name

        rows = main.read_csv_files([empty_file])
        assert len(rows) == 0

        os.unlink(empty_file)


class TestFileValidation:
    """Тесты для функции validate_files"""

    def test_all_files_exist(self, tmp_path):
        """Проверяет, что существующие файлы проходят валидацию"""
        file1 = tmp_path / "file1.csv"
        file2 = tmp_path / "file2.csv"
        file1.touch()
        file2.touch()

        # Не должна вызывать SystemExit
        main.validate_files([str(file1), str(file2)])

    def test_missing_file(self):
        """Проверяет, что при отсутствии файла программа завершается"""
        with pytest.raises(SystemExit):
            main.validate_files(['nonexistent1.csv', 'nonexistent2.csv'])


# ============= Сквозные (E2E) тесты =============

class TestEndToEnd:
    """Сквозные тесты с реальными данными из ТЗ"""

    @pytest.fixture
    def stats1_file(self):
        """Создаёт stats1.csv как в примере ТЗ"""
        data = [
            ['title', 'ctr', 'retention_rate', 'views', 'likes', 'avg_watch_time'],
            ['Я бросил IT и стал фермером', '18.2', '35', '45200', '1240', '4.2'],
            ['Как я спал по 4 часа и ничего не понял', '22.5', '28', '128700', '3150', '3.1'],
            ['Почему сеньоры не носят галстуки', '9.5', '82', '31500', '890', '8.9'],
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            return f.name

    @pytest.fixture
    def stats2_file(self):
        """Создаёт stats2.csv как в примере ТЗ"""
        data = [
            ['title', 'ctr', 'retention_rate', 'views', 'likes', 'avg_watch_time'],
            ['Секрет который скрывают тимлиды', '25.0', '22', '254000', '8900', '2.5'],
            ['Купил джуну макбук и он уволился', '19.0', '38', '87600', '2100', '4.5'],
            ['Честный обзор на печеньки в офисе', '6.0', '91', '12300', '450', '10.2'],
            ['Как я задолжал ревьюеру 1000 строк кода', '21.0', '35', '67300', '1890', '4.0'],
            ['Рефакторинг выходного дня', '8.5', '76', '28900', '780', '7.8'],
            ['Почему я не использую ChatGPT на собесах', '16.5', '42', '54100', '1320', '4.8'],
            ['Я переписал всё на Go и пожалел', '14.2', '68', '43800', '1150', '6.5'],
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            return f.name

    def test_full_pipeline_clickbait_report(self, stats1_file, stats2_file):
        """Проверяет полный цикл работы с отчётом clickbait"""
        # Подменяем аргументы командной строки
        test_args = [
            'main.py',
            '--files', stats1_file, stats2_file,
            '--report', 'clickbait'
        ]

        with patch.object(sys, 'argv', test_args):
            with patch('sys.stdout', new_callable=StringIO) as mock_stdout:
                main.main()
                output = mock_stdout.getvalue()

        # Проверяем, что в выводе есть все кликбейтные видео
        # По условиям: ctr > 15 и retention_rate < 40
        expected_videos = [
            ('Секрет который скрывают тимлиды', 25.0, 22.0),  # Подходит
            ('Как я задолжал ревьюеру 1000 строк кода', 21.0, 35.0),  # Подходит
            ('Купил джуну макбук и он уволился', 19.0, 38.0),  # Подходит
            ('Я бросил IT и стал фермером', 18.2, 35.0),  # Подходит
            ('Как я спал по 4 часа и ничего не понял', 22.5, 28.0),  # Подходит
        ]

        for title, ctr, retention in expected_videos:
            assert title in output
            assert f'{ctr:.2f}' in output or str(ctr) in output

        # Проверяем, что не-кликбейтные видео отсутствуют
        not_expected = [
            'Почему сеньоры не носят галстуки',
            'Честный обзор на печеньки в офисе',
            'Почему я не использую ChatGPT на собесах',  # retention = 42 (>40)
            'Я переписал всё на Go и пожалел',  # ctr = 14.2 (<15)
        ]

        for title in not_expected:
            assert title not in output

        # Проверяем сортировку по убыванию CTR
        # Находим позиции видео в выводе
        output_lines = output.split('\n')
        video_positions = {}

        for i, line in enumerate(output_lines):
            for title, ctr, _ in expected_videos:
                if title in line:
                    video_positions[ctr] = i

        # CTR должны идти в порядке убывания (позиции должны увеличиваться)
        sorted_ctrs = sorted(video_positions.keys(), reverse=True)
        for i in range(len(sorted_ctrs) - 1):
            assert video_positions[sorted_ctrs[i]] < video_positions[sorted_ctrs[i + 1]]

    def test_no_data_case(self, stats1_file):
        """Проверяет случай, когда нет данных, удовлетворяющих условиям"""
        data = [
            ['title', 'ctr', 'retention_rate', 'views'],
            ['Video Low CTR', '10.0', '80.0', '1000'],
            ['Video High Retention', '20.0', '90.0', '1000'],
            ['Video Borderline', '15.0', '39.0', '1000'],
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(data)
            no_data_file = f.name

        test_args = [
            'main.py',
            '--files', no_data_file,
            '--report', 'clickbait'
        ]

        with patch.object(sys, 'argv', test_args):
            with patch('sys.stdout', new_callable=StringIO) as mock_stdout:
                main.main()
                output = mock_stdout.getvalue()

        assert "Нет данных" in output or "нет данных" in output.lower()

        os.unlink(no_data_file)

    def test_unknown_report_error(self, stats1_file):
        """Проверяет обработку неизвестного типа отчёта"""
        test_args = [
            'main.py',
            '--files', stats1_file,
            '--report', 'unknown_report'
        ]

        with patch.object(sys, 'argv', test_args):
            with patch('sys.stderr', new_callable=StringIO) as mock_stderr:
                with pytest.raises(SystemExit):
                    main.main()
                error_output = mock_stderr.getvalue()

        assert "Неизвестный отчёт" in error_output


# ============= Дополнительные тесты =============

class TestDisplayReport:
    """Тесты для функции display_report"""

    def test_display_with_data(self, capsys):
        """Проверяет вывод таблицы с данными"""
        data = [
            {'title': 'Video 1', 'ctr': 25.0, 'retention_rate': 22.0},
            {'title': 'Video 2', 'ctr': 18.5, 'retention_rate': 35.0},
        ]
        columns = ['title', 'ctr', 'retention_rate']

        main.display_report(data, columns)
        captured = capsys.readouterr()

        assert 'Video 1' in captured.out
        assert 'Video 2' in captured.out
        assert '25.00' in captured.out
        assert '18.50' in captured.out

    def test_display_empty_data(self, capsys):
        """Проверяет вывод при пустых данных"""
        main.display_report([], ['title', 'ctr'])
        captured = capsys.readouterr()
        assert "Нет данных" in captured.out


class TestParseArguments:
    """Тесты для парсинга аргументов командной строки"""

    def test_required_arguments(self):
        """Проверяет, что оба аргумента обязательны"""
        with patch.object(sys, 'argv', ['main.py']):
            with pytest.raises(SystemExit):
                main.parse_arguments()

    def test_valid_arguments(self):
        """Проверяет корректный парсинг аргументов"""
        with patch.object(sys, 'argv', ['main.py', '--files', 'a.csv', 'b.csv', '--report', 'clickbait']):
            args = main.parse_arguments()
            assert args.files == ['a.csv', 'b.csv']
            assert args.report == 'clickbait'

    def test_multiple_files(self):
        """Проверяет, что можно передать несколько файлов"""
        with patch.object(sys, 'argv', ['main.py', '--files', 'f1.csv', 'f2.csv', 'f3.csv', '--report', 'test']):
            args = main.parse_arguments()
            assert len(args.files) == 3