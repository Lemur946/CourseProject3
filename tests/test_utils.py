import unittest
import psycopg2
from psycopg2 import sql
from unittest.mock import patch
from src.utils import create_database, create_tables, insert_tables

from tests.tests_config import TEST_DB_CONNECT_PARAMS, TEST_DATABASE_NAME

MOCK_HH_API_PARAMS = {
    "per_page_items": 100,
    "headers": {"User-Agent": "CourseProject3-TestApp/1.0"},
}


class TestUtils(unittest.TestCase):
    _patcher_config = None
    _mock_config_instance = None

    @classmethod
    def setUpClass(cls):
        # Patch the config function
        cls._patcher_config = patch("src.config.config")
        cls._mock_config_instance = cls._patcher_config.start()

        # Define side_effect for the mocked config function
        def mock_config_side_effect(section="postgresql"):
            if section == "postgresql":
                return TEST_DB_CONNECT_PARAMS
            elif section == "hh_api":
                return MOCK_HH_API_PARAMS
            else:
                # Return an empty dictionary or raise an error for unknown sections
                return {}

        cls._mock_config_instance.side_effect = mock_config_side_effect

        cls.db_name = TEST_DATABASE_NAME + "_utils"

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
            # Important: First, close all connections to the database being deleted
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

        # Stop the patch
        cls._patcher_config.stop()

    def setUp(self):
        """Clears tables before each test (tables are now guaranteed to exist)."""
        conn = None
        try:
            conn = psycopg2.connect(dbname=self.db_name, **TEST_DB_CONNECT_PARAMS)
            with conn.cursor() as cur:
                cur.execute("DELETE FROM vacancies;")
                cur.execute("DELETE FROM employers;")
            conn.commit()
        except psycopg2.Error as e:
            self.fail(f"Ошибка при очистке таблиц: {e}")
        finally:
            if conn:
                conn.close()

    def test_create_database(self):
        """
        Checks database creation.
        """
        temp_db_name = "temp_create_db_test_for_func"
        create_database(temp_db_name)
        conn = None
        try:
            conn = psycopg2.connect(dbname=temp_db_name, **TEST_DB_CONNECT_PARAMS)
            self.assertIsNotNone(conn)
        except psycopg2.Error:
            self.fail(f"Не удалось подключиться к созданной БД {temp_db_name}")
        finally:
            if conn:
                conn.close()
            # Очищаем за собой
            conn_pg = psycopg2.connect(dbname="postgres", **TEST_DB_CONNECT_PARAMS)
            conn_pg.autocommit = True
            cur_pg = conn_pg.cursor()
            cur_pg.execute(
                sql.SQL(
                    """
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = {}
                  AND pid <> pg_backend_pid();
            """
                ).format(sql.Literal(temp_db_name))
            )
            cur_pg.execute(
                sql.SQL("DROP DATABASE IF EXISTS {}").format(
                    sql.Identifier(temp_db_name)
                )
            )
            cur_pg.close()
            conn_pg.close()

    def test_create_tables(self):
        """
        Checks the creation of the 'employers' and 'vacancies' tables.
        """
        create_tables(self.db_name)

        conn = None
        try:
            conn = psycopg2.connect(dbname=self.db_name, **TEST_DB_CONNECT_PARAMS)
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_schema = 'public' AND table_name = 'employers'
                    );
                """
                )
                self.assertTrue(cur.fetchone()[0], "Table 'employers' should exist.")

                cur.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_schema = 'public' AND table_name = 'vacancies'
                    );
                """
                )
                self.assertTrue(cur.fetchone()[0], "Table 'vacancies' should exist.")

                cur.execute(
                    """
                    SELECT COUNT(*) FROM information_schema.table_constraints AS tc
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage AS ccu
                      ON ccu.constraint_name = tc.constraint_name
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                      AND tc.table_name = 'vacancies'
                      AND kcu.column_name = 'employer_id'
                      AND ccu.table_name = 'employers';
                """
                )
                self.assertTrue(
                    cur.fetchone()[0] > 0, "Foreign key for 'employer_id' should exist."
                )

        except psycopg2.Error as e:
            self.fail(f"Ошибка БД при проверке создания таблиц: {e}")
        finally:
            if conn:
                conn.close()

    @patch("src.utils.HHParser")
    def test_insert_tables(self, MockHHParser):
        """Checks whether tables are filled with data."""
        mock_parser_instance = MockHHParser.return_value
        mock_parser_instance.get_employers.return_value = [
            {"id": "10", "name": "Inserted Company 1"},
            {"id": "11", "name": "Inserted Company 2"},
        ]
        mock_parser_instance.get_all_vacancies_for_employers.return_value = [
            {
                "id": "1001",
                "employer_id": "10",
                "name": "Vacancy 101 for C10",
                "area": "Area C",
                "salary_from": 50000,
                "salary_to": 70000,
                "url": "url101",
            },
            {
                "id": "1002",
                "employer_id": "10",
                "name": "Vacancy 102 for C10",
                "area": "Area D",
                "salary_from": 60000,
                "salary_to": 80000,
                "url": "url102",
            },
            {
                "id": "1101",
                "employer_id": "11",
                "name": "Vacancy 111 for C11",
                "area": "Area C",
                "salary_from": 70000,
                "salary_to": 90000,
                "url": "url111",
            },
        ]

        insert_tables(self.db_name, ["Inserted Company 1", "Inserted Company 2"])

        conn = None
        try:
            conn = psycopg2.connect(dbname=self.db_name, **TEST_DB_CONNECT_PARAMS)
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM employers;")
                self.assertEqual(
                    cur.fetchone()[0],
                    2,
                    "Должно быть 2 работодателя после insert_tables.",
                )

                cur.execute("SELECT COUNT(*) FROM vacancies;")
                self.assertEqual(
                    cur.fetchone()[0], 3, "Должно быть 3 вакансии после insert_tables."
                )

                cur.execute("SELECT name FROM employers WHERE id = '10';")
                self.assertEqual(cur.fetchone()[0], "Inserted Company 1")

                cur.execute("SELECT name FROM vacancies WHERE id = '1001';")
                self.assertEqual(cur.fetchone()[0], "Vacancy 101 for C10")

        except psycopg2.Error as e:
            self.fail(f"Ошибка БД при проверке insert_tables: {e}")
        finally:
            if conn:
                conn.close()


if __name__ == "__main__":
    unittest.main()
