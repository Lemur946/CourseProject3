import unittest
from decimal import Decimal

import psycopg2
from psycopg2 import sql
from unittest.mock import patch
from src.db_manager import DBManager
from src.utils import (
    create_database,
    create_tables,
)  # Нужна для создания таблиц перед тестами
from tests.tests_config import TEST_DB_CONNECT_PARAMS, TEST_DATABASE_NAME


class TestDBManager(unittest.TestCase):
    """Tests for the DBManager class from src.db_manager."""

    _patcher_config = patch("src.config.config", return_value=TEST_DB_CONNECT_PARAMS)
    _mock_config_instance = None

    @classmethod
    def setUpClass(cls):
        """
        Creates a test database and tables before all class tests.
        """

        cls._mock_config_instance = cls._patcher_config.start()

        cls.db_name = TEST_DATABASE_NAME + "_dbmanager"

        create_database(cls.db_name)
        create_tables(cls.db_name)

    @classmethod
    def tearDownClass(cls):
        """
        Deletes the test database after all class tests.
        """

        conn = None
        cur = None
        try:
            conn = psycopg2.connect(dbname="postgres", **TEST_DB_CONNECT_PARAMS)
            conn.autocommit = True
            cur = conn.cursor()

            cur.execute(
                sql.SQL(
                    """
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = {}
                  AND pid <> pg_backend_pid();
            """
                ).format(sql.Literal(cls.db_name))
            )
            cur.execute(
                sql.SQL("DROP DATABASE IF EXISTS {}").format(
                    sql.Identifier(cls.db_name)
                )
            )

        except psycopg2.Error:

            raise
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        cls._patcher_config.stop()

    def setUp(self):
        """
        Initializes DBManager and clears tables before each test, then populates them with test data.
        """

        self.db_manager = DBManager(self.db_name)

        conn = None
        try:
            conn = psycopg2.connect(dbname=self.db_name, **TEST_DB_CONNECT_PARAMS)
            with conn.cursor() as cur:

                cur.execute("DELETE FROM vacancies;")
                cur.execute("DELETE FROM employers;")

                # Filling with test data
                cur.execute("INSERT INTO employers (id, name) VALUES ('1', 'Yandex');")
                cur.execute("INSERT INTO employers (id, name) VALUES ('2', 'VK');")
                cur.execute("INSERT INTO employers (id, name) VALUES ('3', 'Tinkoff');")

                cur.execute(
                    """
                    INSERT INTO vacancies (id, employer_id, name, area, salary_from, salary_to, url) VALUES
                    ('101', '1', 'Python Developer', 'Moscow', 100000, 150000, 'url_yandex_python'),
                    ('102', '1', 'Frontend Developer', 'Moscow', 120000, 180000, 'url_yandex_frontend'),
                    ('103', '1', 'Junior Tester', 'Kazan', 40000, 60000, 'url_yandex_tester'),
                    ('201', '2', 'C++ Engineer', 'St. Petersburg', 130000, 200000, 'url_vk_cpp'),
                    ('202', '2', 'Go Developer', 'Moscow', 150000, 220000, 'url_vk_go'),
                    ('301', '3', 'Data Scientist', 'Moscow', 160000, 250000, 'url_tinkoff_ds'),
                    ('302', '3', 'Analyst (no salary)', 'Remote', 0, 0, 'url_tinkoff_analyst'),
                    ('303', '3', 'High-Paid Manager', 'Moscow', 200000, 300000, 'url_tinkoff_manager')
                """
                )
            conn.commit()
        except psycopg2.Error:

            raise
        finally:
            if conn:
                conn.close()

    def test_get_companies_and_vacancies_count(self):
        """Checks receipt of the list of companies and the number of vacancies."""
        result = self.db_manager.get_companies_and_vacancies_count()
        self.assertEqual(len(result), 3)
        self.assertIn(("Yandex", 3), result)
        self.assertIn(("VK", 2), result)
        self.assertIn(("Tinkoff", 3), result)

    def test_get_all_vacancies(self):
        """Checks to receive a list of all vacancies with details."""
        result = self.db_manager.get_all_vacancies()
        self.assertEqual(len(result), 8)
        self.assertIn(
            ("Yandex", "Python Developer", 100000, 150000, "url_yandex_python"), result
        )
        self.assertIn(
            ("Tinkoff", "Analyst (no salary)", 0, 0, "url_tinkoff_analyst"), result
        )

    def test_get_avg_salary(self):
        """Checks the average salary for vacancies."""

        total_salary = (
            Decimal("100000")
            + Decimal("150000")
            + Decimal("50000")
            + Decimal("130000")
            + Decimal("150000")
            + Decimal("160000")
            + Decimal("200000")
            + Decimal("250000")
        )

        expected_sum_of_averages = (
            Decimal("125000")
            + Decimal("150000")
            + Decimal("50000")
            + Decimal("165000")
            + Decimal("185000")
            + Decimal("205000")
            + Decimal("250000")
        )

        expected_avg = expected_sum_of_averages / Decimal("7")
        result = self.db_manager.get_avg_salary()
        self.assertAlmostEqual(result, expected_avg, places=2)

    def test_get_vacancies_with_higher_salary(self):
        """Checks for vacancies with above-average salaries."""
        result = self.db_manager.get_vacancies_with_higher_salary()
        self.assertEqual(len(result), 4)
        self.assertIn(("VK", "C++ Engineer", 130000, 200000, "url_vk_cpp"), result)
        self.assertIn(("VK", "Go Developer", 150000, 220000, "url_vk_go"), result)
        self.assertIn(
            ("Tinkoff", "Data Scientist", 160000, 250000, "url_tinkoff_ds"), result
        )
        self.assertIn(
            ("Tinkoff", "High-Paid Manager", 200000, 300000, "url_tinkoff_manager"),
            result,
        )

    def test_get_vacancies_with_keyword(self):
        """Checks whether a list of all vacancies whose titles
        contain the words passed to the method has been received."""
        result_dev = self.db_manager.get_vacancies_with_keyword("Developer")
        self.assertEqual(len(result_dev), 3)
        self.assertIn(
            ("Yandex", "Python Developer", 100000, 150000, "url_yandex_python"),
            result_dev,
        )

        result_python = self.db_manager.get_vacancies_with_keyword("Python")
        self.assertEqual(len(result_python), 1)

        result_non_existent = self.db_manager.get_vacancies_with_keyword("NonExistent")
        self.assertEqual(len(result_non_existent), 0)

        result_case_insensitive = self.db_manager.get_vacancies_with_keyword("python")
        self.assertEqual(len(result_case_insensitive), 1)

    def test_execute_query_commit(self):
        """Checks the execution of a query with a commit (DML/DDL)."""
        self.db_manager.execute_query(
            "INSERT INTO employers (id, name) VALUES (%s, %s);",
            ("4", "New Company"),
            commit=True,
        )
        conn = None
        try:
            conn = psycopg2.connect(dbname=self.db_name, **TEST_DB_CONNECT_PARAMS)
            with conn.cursor() as cur:
                cur.execute("SELECT name FROM employers WHERE id = '4';")
                self.assertEqual(cur.fetchone()[0], "New Company")
        except psycopg2.Error as e:
            self.fail(f"Error checking committed insert: {e}")
        finally:
            if conn:
                conn.close()

    def test_execute_query_fetch_one(self):
        """Checks if the request with fetch_one was executed."""
        result = self.db_manager.execute_query(
            "SELECT name FROM employers WHERE id = '1';", fetch_one=True
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, ("Yandex",))

        result_none = self.db_manager.execute_query(
            "SELECT name FROM employers WHERE id = '999';", fetch_one=True
        )
        self.assertIsNone(result_none)

    def test_execute_query_error_handling(self):
        """Checks error handling when executing a request."""
        result = self.db_manager.execute_query(
            "SELECT * FROM non_existent_table;", fetch_one=False
        )
        self.assertIsNone(result)

        result_insert_error = self.db_manager.execute_query(
            "INSERT INTO employers (id, name) VALUES ('1', 'Duplicate');", commit=True
        )
        self.assertIsNone(result_insert_error)
