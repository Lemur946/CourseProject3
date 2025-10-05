import unittest
from unittest.mock import patch, MagicMock
from src.hh_api import HHParser



class TestHHParser(unittest.TestCase):
    """Tests for the HHParser class from src.hh_api."""

    def setUp(self):
        """Initialize the parser before each test."""
        self.parser = HHParser()
        self.mock_employers_data = [
            {"id": "1", "name": "Company A"},
            {"id": "2", "name": "Company B"},
        ]
        self.mock_vacancies_data = {
            "1": [
                {
                    "id": "101",
                    "name": "Vacancy A1",
                    "area": {"name": "Moscow"},
                    "salary": {"from": 100000, "to": 120000, "currency": "RUR"},
                    "alternate_url": "http://example.com/va1",
                },
                {
                    "id": "102",
                    "name": "Vacancy A2",
                    "area": {"name": "St. Petersburg"},
                    "salary": {"from": 80000, "to": None, "currency": "RUR"},
                    "alternate_url": "http://example.com/va2",
                },
            ],
            "2": [
                {
                    "id": "201",
                    "name": "Vacancy B1",
                    "area": {"name": "Kazan"},
                    "salary": {"from": None, "to": 90000, "currency": "RUR"},
                    "alternate_url": "http://example.com/vb1",
                },
                {
                    "id": "202",
                    "name": "Vacancy B2",
                    "area": {"name": "Novosibirsk"},
                    "salary": None,  # Без зарплаты
                    "alternate_url": "http://example.com/vb2",
                },
                {
                    "id": "203",
                    "name": "Vacancy B3",
                    "area": {"name": "Moscow"},
                    "salary": {"from": 0, "to": 0, "currency": "RUR"},  # Зарплата 0-0
                    "alternate_url": "http://example.com/vb3",
                },
            ],
        }

    def _mock_response(self, json_data, status_code=200):
        """Helper function for creating a mock response."""
        mock_resp = MagicMock()
        mock_resp.status_code = status_code
        mock_resp.json.return_value = json_data
        mock_resp.raise_for_status.return_value = (
            None  # To avoid throwing an exception at 200
        )
        return mock_resp

    @patch("requests.get")
    def test_get_employers_default(self, mock_get):
        """Checks receipt of 10 popular employers."""
        mock_get.return_value = self._mock_response({"items": self.mock_employers_data})
        employers = self.parser.get_employers()
        self.assertEqual(len(employers), 2)
        self.assertEqual(employers[0]["name"], "Company A")
        mock_get.assert_called_once()
        self.assertIn("sort_by", mock_get.call_args.kwargs["params"])
        self.assertEqual(mock_get.call_args.kwargs["params"]["per_page"], 10)

    @patch("requests.get")
    def test_get_employers_by_name(self, mock_get):
        """Checks receipt of employers against a list of names."""
        mock_get.side_effect = [
            self._mock_response({"items": [self.mock_employers_data[0]]}),
            self._mock_response({"items": [self.mock_employers_data[1]]}),
        ]
        employers = self.parser.get_employers(employer_names=["Company A", "Company B"])
        self.assertEqual(len(employers), 2)
        self.assertEqual(employers[0]["name"], "Company A")
        self.assertEqual(employers[1]["name"], "Company B")
        self.assertEqual(mock_get.call_count, 2)

        self.assertEqual(
            mock_get.call_args_list[0].kwargs["params"]["text"], "Company A"
        )
        self.assertEqual(
            mock_get.call_args_list[1].kwargs["params"]["text"], "Company B"
        )

    @patch("requests.get")
    def test_get_employers_not_found(self, mock_get):
        """Checks for the case where the employer is not found."""
        mock_get.return_value = self._mock_response({"items": []})
        employers = self.parser.get_employers(employer_names=["NonExistent Company"])
        self.assertEqual(len(employers), 0)
        mock_get.assert_called_once()

    @patch("requests.get")
    def test_get_vacancies_by_employer(self, mock_get):
        """Checks for job openings for a specific employer."""
        mock_get.return_value = self._mock_response(
            {"items": self.mock_vacancies_data["1"]}
        )
        vacancies = self.parser.get_vacancies_by_employer("1")
        self.assertEqual(len(vacancies), 2)
        self.assertEqual(vacancies[0]["id"], "101")
        mock_get.assert_called_once()
        self.assertIn("employer_id", mock_get.call_args.kwargs["params"])
        self.assertEqual(mock_get.call_args.kwargs["params"]["employer_id"], "1")
        self.assertTrue(mock_get.call_args.kwargs["params"]["only_with_salary"])

    def test_filter_vacancy_full_salary(self):
        """Checks the filter for vacancies with full salary."""
        vacancy_data = self.mock_vacancies_data["1"][0]
        filtered = self.parser.filter_vacancy(vacancy_data)
        self.assertIsNotNone(filtered)
        self.assertEqual(filtered["salary_from"], 100000)
        self.assertEqual(filtered["salary_to"], 120000)

    def test_filter_vacancy_from_only(self):
        """Checks filtering of vacancies with 'salary from' only."""
        vacancy_data = self.mock_vacancies_data["1"][1]
        filtered = self.parser.filter_vacancy(vacancy_data)
        self.assertIsNotNone(filtered)
        self.assertEqual(filtered["salary_from"], 80000)
        self.assertEqual(filtered["salary_to"], 0)

    def test_filter_vacancy_to_only(self):
        """Checks job filtering only from 'salary up to'."""
        vacancy_data = self.mock_vacancies_data["2"][0]
        filtered = self.parser.filter_vacancy(vacancy_data)
        self.assertIsNotNone(filtered)
        self.assertEqual(filtered["salary_from"], 0)
        self.assertEqual(filtered["salary_to"], 90000)

    def test_filter_vacancy_no_salary_key(self):
        """Checks the filtering of a vacancy without the 'salary' key."""
        vacancy_data = {
            "id": "1",
            "name": "No Salary Vacancy",
            "area": {"name": "Moscow"},
            "alternate_url": "http://example.com",
        }
        filtered = self.parser.filter_vacancy(vacancy_data)
        self.assertIsNone(filtered)

    def test_filter_vacancy_null_salary(self):
        """Checks the filtering of a vacancy with salary=None."""
        vacancy_data = self.mock_vacancies_data["2"][1]
        filtered = self.parser.filter_vacancy(vacancy_data)
        self.assertIsNone(filtered)

    def test_filter_vacancy_zero_salary(self):
        """Checks the filtering of vacancies with salary_from=0 and salary_to=0."""
        vacancy_data = self.mock_vacancies_data["2"][2]
        filtered = self.parser.filter_vacancy(vacancy_data)
        self.assertIsNone(filtered)

    @patch("src.hh_api.HHParser.get_employers")
    @patch("src.hh_api.HHParser.get_vacancies_by_employer")
    def test_get_all_vacancies_for_employers(
        self, mock_get_vacancies, mock_get_employers
    ):
        """Checks the receipt of all vacancies for a list of employers."""
        mock_get_employers.return_value = self.mock_employers_data
        mock_get_vacancies.side_effect = [
            self.mock_vacancies_data["1"],  # Vacancies for Company A
            self.mock_vacancies_data["2"],  # Vacancies for Company B
        ]

        all_vacancies = self.parser.get_all_vacancies_for_employers(
            self.mock_employers_data
        )

        # We are expecting 2 vacancies from Comp A and 1 from Comp B (B2, B3 without salary, will be filtered)
        self.assertEqual(len(all_vacancies), 3)

        # Check that employer_id was added
        self.assertEqual(all_vacancies[0]["employer_id"], "1")
        self.assertEqual(all_vacancies[2]["employer_id"], "2")
        # We check that vacancies without a salary have been filtered out
        self.assertNotIn("202", [v["id"] for v in all_vacancies])
        self.assertNotIn("203", [v["id"] for v in all_vacancies])
