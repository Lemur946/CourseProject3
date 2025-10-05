import psycopg2
from psycopg2 import sql
from typing import List
from psycopg2 import extras
from src.config import config
from src.hh_api import HHParser


def create_database(db_name: str) -> None:
    """
    Creates a new PostgreSQL database. If the database already exists, it is dropped and recreated.
    """
    params = config()
    conn = psycopg2.connect(dbname="postgres", **params)
    conn.autocommit = True
    cur = conn.cursor()

    try:
        cur.execute(
            sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(db_name))
        )
        cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
        print(f"База данных '{db_name}' успешно создана.")
    except psycopg2.Error as e:
        print(f"Ошибка при создании/удалении базы данных: {e}")
    finally:
        cur.close()
        conn.close()


def create_tables(db_name: str) -> None:
    """
    Creates the 'employers' and 'vacancies' tables in the specified database.
    """
    params = config()
    conn = None
    try:
        conn = psycopg2.connect(dbname=db_name, **params)
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS employers (
                    id INTEGER PRIMARY KEY,
                    name VARCHAR(255) NOT NULL
                );
            """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS vacancies (
                    id INTEGER PRIMARY KEY,
                    employer_id INTEGER REFERENCES employers(id) ON DELETE CASCADE,
                    name VARCHAR(255) NOT NULL,
                    area VARCHAR(255),
                    salary_from INTEGER,
                    salary_to INTEGER,
                    url TEXT
                );
            """
            )

        conn.commit()
        print(
            f"Таблицы 'employers' и 'vacancies' успешно созданы или обновлены в БД '{db_name}'."
        )
    except psycopg2.Error as e:
        print(f"Ошибка при создании таблиц: {e}")
    finally:
        if conn:
            conn.close()


def insert_tables(db_name: str, employer_names: List[str]) -> None:
    """
    Populates the 'employers' and 'vacancies' tables with data obtained from hh.ru.
    """
    hh_parser = HHParser()
    print("\nПолучаю данные о работодателях с HH.ru...")
    employers_data = hh_parser.get_employers(employer_names)

    if not employers_data:
        print("Не удалось получить данные о работодателях. Заполнение таблиц отменено.")
        return

    print("Получаю данные о вакансиях с HH.ru...")
    all_vacancies_data = hh_parser.get_all_vacancies_for_employers(employers_data)

    params = config()
    conn = None
    try:
        conn = psycopg2.connect(dbname=db_name, **params)
        with conn.cursor() as cur:
            # Adding data to the employers table
            print(f"Заполняю таблицу 'employers' ({len(employers_data)} записей)...")
            for employer in employers_data:
                cur.execute(
                    "INSERT INTO employers (id, name) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING",
                    (employer["id"], employer["name"]),
                )

            # Adding data to the vacancies table
            print(
                f"Заполняю таблицу 'vacancies' ({len(all_vacancies_data)} записей)..."
            )

            data_to_insert = [
                (
                    v["id"],
                    v["employer_id"],
                    v["name"],
                    v["area"],
                    v["salary_from"],
                    v["salary_to"],
                    v["url"],
                )
                for v in all_vacancies_data
            ]
            extras.execute_values(
                cur,
                """
                INSERT INTO vacancies (id, employer_id, name, area, salary_from, salary_to, url)
                VALUES %s ON CONFLICT (id) DO NOTHING
                """,
                data_to_insert,
            )
            count_vacancies_inserted = len(data_to_insert)

            print(f"Добавлено {count_vacancies_inserted} вакансий.")
        conn.commit()
        print(f"Все данные успешно загружены в базу данных '{db_name}'.")
    except psycopg2.Error as e:
        print(f"Ошибка при заполнении таблиц: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()
