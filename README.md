# HeadHunter Vacancy Parser & Database Manager

## Description:
This application is designed to interact with the HeadHunter API, retrieve vacancy data, and store it efficiently in a PostgreSQL database. It provides a command-line interface (CLI) for users to populate the database and then query the stored data for various insights.

Key features at this stage of development include:
1.  **Data Retrieval:** Fetching information about employers and their vacancies directly from the HeadHunter API.
2.  **Database Integration:** Storing the retrieved employer and vacancy data into a PostgreSQL database, with proper table structures (`employers`, `vacancies`) and relationships.
3.  **Database Management (via CLI interaction):**
    *   Retrieving a list of all companies and their respective vacancy counts.
    *   Displaying detailed information about all stored vacancies (company name, vacancy title, salary range, URL).
    *   Calculating the average salary across all vacancies.
    *   Finding vacancies with salaries higher than the calculated average.
    *   Searching for vacancies by specific keywords in their titles.

## Installation:
1.  **Clone the repository:**
2.  **Create and activate a virtual environment:**
3.  **Install dependencies:**
4.  **Set up PostgreSQL Database:**
    *   Ensure you have a PostgreSQL server running (e.g., locally or in a container).
    *   Create a `database.ini` file in the root directory of the project based on the `database.ini.example` template. This file will store your PostgreSQL connection details and HH API configuration.
    [hh_api]
    per_page_items=100 # Number of items per page in HH API requests
    headers={"User-Agent": "CourseProject3-App/1.0 (your.email@example.com)"} # Replace with your app name and email
    ```
*   The `main.py` script will automatically create the specified database (if it doesn't exist) and the necessary tables (`employers`, `vacancies`) using the credentials from `database.ini` when you first run it.
Usage:
To start the project:
Run the main.py file. If using an IDE like PyCharm, simply click the green triangle next to the line if __name__ == "__main__":.
Follow the interactive prompts in the terminal. You will first be asked to provide employer names to fetch data from HeadHunter and populate the database. After that, you can choose from various options to query and analyze the stored vacancy information.
Testing:
All available features of the application have been thoroughly tested using pytest.
To run the tests, execute the following command in your terminal (within the activated virtual environment):
bash
pytest
To check the test coverage percentage:
bash
pytest --cov=src
You can also open the detailed coverage report by navigating to htmlcov/index.html in your browser after running pytest --cov.

Documentation:
Detailed information regarding the project's structure, classes, and functions can be found within the code comments and docstrings.

Feedback:
Please send your feedback and suggestions by email to taifyn932802@gmail.com

Developer:
Artem Lemur Stytsko, developed as part of a SkyPro course.
GitHub Profile

License:
Not yet