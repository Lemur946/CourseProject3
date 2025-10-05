from src.db_manager import DBManager
from src.utils import create_tables, create_database, insert_tables
from typing import List

# List of companies that will be used for data collection
USER_EMPLOYERS: List[str] = [
    "Яндекс",
    "VK",
    "Тинькофф",
    "Сбербанк",
    "Ozon",
    "Лаборатория Касперского",
    "Avito",
    "KROK",
    "Positive Technologies",
    "Wildberries"
]

DATABASE_NAME: str = "hh_vacancies_db"


def print_menu() -> None:
    """Displays the main menu of the program."""
    print("\n--- МЕНЮ УПРАВЛЕНИЯ ВАКАНСИЯМИ ---")
    print("1. Получить список компаний и количество вакансий у каждой")
    print("2. Получить список всех вакансий")
    print("3. Получить среднюю зарплату по вакансиям")
    print("4. Получить список вакансий с зарплатой выше средней")
    print("5. Найти вакансии по ключевому слову")
    print("0. Выйти")
    print("---------------------------------")


def format_vacancy_output(company_name: str, vacancy_name: str, salary_from: int, salary_to: int, url: str) -> str:
    """Formats the output string for job posting information."""
    salary_info = ""
    if salary_from > 0 and salary_to > 0:
        salary_info = f"Зарплата: от {salary_from} до {salary_to} руб."
    elif salary_from > 0:
        salary_info = f"Зарплата: от {salary_from} руб."
    elif salary_to > 0:
        salary_info = f"Зарплата: до {salary_to} руб."
    else:
        salary_info = "Зарплата: не указана"
    return f"Компания: {company_name}, Вакансия: {vacancy_name}, {salary_info}, Ссылка: {url}"


def user_interaction() -> None:
    """
   A user interaction function that provides an interface for working with the database.
    """
    print("Добро пожаловать в программу по анализу вакансий HH.ru!")

    # Initialization and filling of the database
    print(f"\nВыполняется подготовка базы данных '{DATABASE_NAME}'...")
    create_database(DATABASE_NAME)
    create_tables(DATABASE_NAME)
    insert_tables(DATABASE_NAME, USER_EMPLOYERS)

    db_manager = DBManager(DATABASE_NAME)

    while True:
        print_menu()
        choice = input("Выберите действие: ")

        if choice == '1':
            print("\n--- Компании и количество их вакансий ---")
            companies_data = db_manager.get_companies_and_vacancies_count()
            if companies_data:
                for company_name, vacancy_count in companies_data:
                    print(f"Компания: {company_name}, Вакансий: {vacancy_count}")
            else:
                print("Данные не найдены.")

        elif choice == '2':
            print("\n--- Все вакансии ---")
            all_vacancies = db_manager.get_all_vacancies()
            if all_vacancies:
                for vacancy in all_vacancies:
                    print(format_vacancy_output(*vacancy))
            else:
                print("Данные не найдены.")

        elif choice == '3':
            print("\n--- Средняя зарплата ---")
            avg_salary = db_manager.get_avg_salary()
            if avg_salary is not None:
                print(f"Средняя зарплата по всем вакансиям: {avg_salary:.2f} руб.")
            else:
                print("Не удалось рассчитать среднюю зарплату (нет данных).")

        elif choice == '4':
            print("\n--- Вакансии с зарплатой выше средней ---")
            vacancies_higher_salary = db_manager.get_vacancies_with_higher_salary()
            if vacancies_higher_salary:
                for vacancy in vacancies_higher_salary:
                    print(format_vacancy_output(*vacancy))
            else:
                print("Вакансии с зарплатой выше средней не найдены.")

        elif choice == '5':
            keyword = input("Введите ключевое слово для поиска: ")
            print(f"\n--- Вакансии, содержащие '{keyword}' ---")
            vacancies_with_keyword = db_manager.get_vacancies_with_keyword(keyword)
            if vacancies_with_keyword:
                for vacancy in vacancies_with_keyword:
                    print(format_vacancy_output(*vacancy))
            else:
                print(f"Вакансии по ключевому слову '{keyword}' не найдены.")

        elif choice == '0':
            print("Выход из программы. До свидания!")
            break
        else:
            print("Некорректный ввод. Пожалуйста, выберите пункт из меню.")


if __name__ == "__main__":
    user_interaction()
