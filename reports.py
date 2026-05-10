from abc import ABC, abstractmethod
from typing import List, Dict


class BaseReport(ABC):
    """Базовый класс для всех отчётов"""

    @abstractmethod
    def filter_rows(self, rows: List[Dict]) -> List[Dict]:
        """
        Фильтрует строки согласно логике отчёта.

        Args:
            rows: Список словарей с данными из CSV

        Returns:
            Отфильтрованный список словарей
        """
        pass

    @abstractmethod
    def sort_rows(self, rows: List[Dict]) -> List[Dict]:
        """
        Сортирует строки.

        Args:
            rows: Список словарей для сортировки

        Returns:
            Отсортированный список словарей
        """
        pass


class ClickbaitReport(BaseReport):
    """
    Отчёт о кликбейтных видео.

    Условия:
    - CTR > 15%
    - Удержание (retention_rate) < 40%

    Сортировка: по убыванию CTR
    """

    def filter_rows(self, rows: List[Dict]) -> List[Dict]:
        """
        Оставляет только видео с CTR > 15 и удержанием < 40.
        """
        return [
            row for row in rows
            if row['ctr'] > 15 and row['retention_rate'] < 40
        ]

    def sort_rows(self, rows: List[Dict]) -> List[Dict]:
        """
        Сортирует по убыванию CTR.
        """
        return sorted(rows, key=lambda x: x['ctr'], reverse=True)


class ReportFactory:
    """
    Фабрика для создания отчётов по имени.

    При добавлении нового отчёта нужно:
    1. Создать класс, унаследованный от BaseReport
    2. Добавить его в словарь _reports
    """

    _reports = {
        'clickbait': ClickbaitReport,
    }

    @classmethod
    def get_report(cls, report_name: str) -> BaseReport:
        """
        Возвращает экземпляр отчёта по его имени.

        Args:
            report_name: Имя отчёта (например, 'clickbait')

        Returns:
            Экземпляр класса отчёта

        Raises:
            ValueError: Если отчёт с таким именем не зарегистрирован
        """
        if report_name not in cls._reports:
            available = ', '.join(cls._reports.keys())
            raise ValueError(
                f"Неизвестный отчёт: '{report_name}'. "
                f"Доступные отчёты: {available}"
            )
        return cls._reports[report_name]()

    @classmethod
    def register_report(cls, name: str, report_class):
        """
        Регистрирует новый отчёт (для расширяемости).

        Args:
            name: Имя отчёта
            report_class: Класс отчёта (наследник BaseReport)
        """
        cls._reports[name] = report_class