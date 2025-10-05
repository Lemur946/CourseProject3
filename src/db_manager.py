import psycopg2
from typing import Any, List, Optional, Tuple, Union

from src.config import config


class DBManager:
    """
    Class for managing the PostgreSQL database,
    """

    def __init__(self, db_name: str):
        """
        Initializes DBManager with the database name.
        """
        self.__db_name = db_name
        self.__params = config()

    def __get_connection(self) -> Any:
        """
        Internal method for obtaining a connection to the database.
        """
        return psycopg2.connect(dbname=self.__db_name, **self.__params)

    def execute_query(
        self,
        query: str,
        params: Optional[Tuple[Any, ...]] = None,
        fetch_one: bool = False,
        commit: bool = False,
    ) -> Optional[Union[List[Tuple[Any, ...]], Tuple[Any, ...]]]:
        """
        Executes an SQL query to the database.
        """
        conn = None
        try:
            conn = self.__get_connection()
            with conn.cursor() as cur:
                cur.execute(query, params)
                if commit:
                    conn.commit()
                    return None
                else:
                    try:
                        if fetch_one:
                            return cur.fetchone()
                        return cur.fetchall()
                    except psycopg2.ProgrammingError:
                        return None
        except (Exception, psycopg2.Error):
            if conn and not commit:
                conn.rollback()
            return None
        finally:
            if conn:
                conn.close()

    def get_companies_and_vacancies_count(self) -> List[Tuple[str, int]]:
        """
        Gets a list of all companies and the number of vacancies for each company.
        """
        query = """
            SELECT e.name, COUNT(v.id) AS vacancies_count
            FROM employers e
            LEFT JOIN vacancies v ON e.id = v.employer_id
            GROUP BY e.name
            ORDER BY vacancies_count DESC, e.name;
        """
        return self.execute_query(query) or []

    def get_all_vacancies(self) -> List[Tuple[str, str, int, int, str]]:
        """
        Gets a list of all job openings, including the company name, job title,
        salary (from and to), and job posting link.
        """
        query = """
            SELECT e.name AS company_name, v.name AS vacancy_name, v.salary_from, v.salary_to, v.url
            FROM vacancies v
            JOIN employers e ON v.employer_id = e.id
            ORDER BY company_name, vacancy_name;
        """
        return self.execute_query(query) or []

    def get_avg_salary(self) -> Optional[float]:
        """
        Receives the average salary for vacancies.
        """
        query = """
            SELECT AVG(
                CASE
                    WHEN v.salary_from > 0 AND v.salary_to > 0 THEN (v.salary_from + v.salary_to) / 2
                    WHEN v.salary_from > 0 THEN v.salary_from
                    WHEN v.salary_to > 0 THEN v.salary_to
                    ELSE NULL
                END
            )
            FROM vacancies v
            WHERE v.salary_from > 0 OR v.salary_to > 0;
        """
        result = self.execute_query(query, fetch_one=True)
        return result[0] if result and result[0] is not None else None

    def get_vacancies_with_higher_salary(self) -> List[Tuple[str, str, int, int, str]]:
        """
        Gets a list of all vacancies where the salary is higher than the average for all vacancies.
        """
        query = """
            SELECT e.name AS company_name, v.name AS vacancy_name, v.salary_from, v.salary_to, v.url
            FROM vacancies v
            JOIN employers e ON v.employer_id = e.id
            WHERE (
                CASE
                    WHEN v.salary_from > 0 AND v.salary_to > 0 THEN (v.salary_from + v.salary_to) / 2
                    WHEN v.salary_from > 0 THEN v.salary_from
                    WHEN v.salary_to > 0 THEN v.salary_to
                    ELSE 0
                END
            ) > (
                SELECT AVG(
                    CASE
                        WHEN salary_from > 0 AND salary_to > 0 THEN (salary_from + salary_to) / 2
                        WHEN salary_from > 0 THEN salary_from
                        WHEN salary_to > 0 THEN salary_to
                        ELSE NULL
                    END
                )
                FROM vacancies
                WHERE salary_from > 0 OR salary_to > 0
            )
            ORDER BY company_name, vacancy_name;
        """
        return self.execute_query(query) or []

    def get_vacancies_with_keyword(
        self, keyword: str
    ) -> List[Tuple[str, str, int, int, str]]:
        """
        Gets a list of all vacancies whose titles contain the words passed to the method.
        """
        query = """
            SELECT e.name AS company_name, v.name AS vacancy_name, v.salary_from, v.salary_to, v.url
            FROM vacancies v
            JOIN employers e ON v.employer_id = e.id
            WHERE v.name ILIKE %s
            ORDER BY company_name, vacancy_name;
        """
        return self.execute_query(query, params=(f"%{keyword}%",)) or []
