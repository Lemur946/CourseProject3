import requests
from typing import Any, Dict, List, Optional


class HHParser:
    """
    A class for interacting with the HeadHunter API (hh.ru) to obtain information about employers and vacancies.
    """

    def __init__(self)-> None:
        """
        Initializes the HH parser.
        """
        self.__url_employer: str  = "https://api.hh.ru/employers"
        self.__url_vacancies: str  = "https://api.hh.ru/vacancies"

    def get_employers(
        self, employer_names: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves information about employers from hh.ru.
        If a list of employer names is provided, searches by them.
        Otherwise, returns 10 popular employers.
        """
        employers_found: List[Dict[str, Any]] = []

        if employer_names:
            for name in employer_names:
                params = {"text": name, "per_page": 1}
                response = requests.get(self.__url_employer, params=params)
                response.raise_for_status()
                items = response.json().get("items", [])
                if items:
                    employer = items[0]
                    employers_found.append(
                        {"id": employer["id"], "name": employer["name"]}
                    )
        else:
            params = {"sort_by": "by_vacancies_open", "per_page": 10}
            response = requests.get(self.__url_employer, params=params)
            response.raise_for_status()
            items = response.json()["items"]
            employers_found = [
                {"id": employer["id"], "name": employer["name"]} for employer in items
            ]

        return employers_found

    def get_vacancies_by_employer(self, employer_id: str) -> List[Dict[str, Any]]:
        """
        Gets a list of vacancies for a specific employer by its ID.
        """
        params = {"employer_id": employer_id, "per_page": 100, "only_with_salary": True}
        response = requests.get(self.__url_vacancies, params=params)
        response.raise_for_status()
        vacancies = response.json()["items"]
        return vacancies

    def get_all_vacancies_for_employers(
        self, employers_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Gets all vacancies for a list of employers and adds employer_id to them.
        """
        all_vacancies: List[Dict[str, Any]] = []
        for employer in employers_data:
            vacancies = self.get_vacancies_by_employer(employer["id"])
            for vacancy in vacancies:
                filtered_vacancy = self.filter_vacancy(vacancy)
                if filtered_vacancy:
                    filtered_vacancy["employer_id"] = employer["id"]
                    all_vacancies.append(filtered_vacancy)
        return all_vacancies

    @staticmethod
    def filter_vacancy(vacancy: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Filters and formats job posting data.
        If salary is not specified or incomplete, returns None.
        """
        # Secure access to the 'salary' key
        salary_data = vacancy.get("salary")

        if not salary_data:
            return None

        salary_from = (
            salary_data.get("from") if salary_data.get("from") is not None else 0
        )
        salary_to = salary_data.get("to") if salary_data.get("to") is not None else 0

        if salary_from == 0 and salary_to == 0:
            return None

        # Secure access to other fields
        area_name = vacancy.get("area", {}).get("name", "Не указан")
        url = vacancy.get("alternate_url", "Неизвестно")
        vacancy_name = vacancy.get("name", "Название вакансии не указано")
        vacancy_id = vacancy.get("id")

        if not vacancy_id:
            return None

        return {
            "id": vacancy_id,
            "name": vacancy_name,
            "area": area_name,
            "salary_from": salary_from,
            "salary_to": salary_to,
            "url": url,
        }
