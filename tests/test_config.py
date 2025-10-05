import unittest
import os
from src.config import config


class TestConfig(unittest.TestCase):
    """Tests for the config function from src.config."""

    # Specify a file name for the temporary configuration file.
    TEST_CONFIG_FILENAME = "test_database.ini"
    TEST_SECTION = "postgresql"
    NON_EXISTENT_SECTION = "non_existent"

    def setUp(self):
        """We create a temporary configuration file before each test."""
        with open(self.TEST_CONFIG_FILENAME, "w", encoding="utf-8") as f:
            f.write(
                f"""
[{self.TEST_SECTION}]
user=test_user
password=test_password
host=test_host
port=1234
"""
            )

    def tearDown(self):
        """We delete the temporary configuration file after each test."""
        if os.path.exists(self.TEST_CONFIG_FILENAME):
            os.remove(self.TEST_CONFIG_FILENAME)

    def test_config_reads_params_correctly(self):
        """Checks that the config function correctly reads parameters from the file."""
        params = config(filename=self.TEST_CONFIG_FILENAME, section=self.TEST_SECTION)
        expected_params = {
            "user": "test_user",
            "password": "test_password",
            "host": "test_host",
            "port": "1234",
        }
        self.assertEqual(params, expected_params)

    def test_config_raises_exception_for_missing_section(self):
        """Checks that the config function throws an exception for a non-existent section."""
        with self.assertRaisesRegex(
            Exception,
            f"Section {self.NON_EXISTENT_SECTION} is not found in the {self.TEST_CONFIG_FILENAME} file.",
        ):
            config(
                filename=self.TEST_CONFIG_FILENAME, section=self.NON_EXISTENT_SECTION
            )

    def test_config_raises_exception_for_missing_file(self):
        """Checks that the config function throws an exception for a missing file."""
        # Убедимся, что файла нет
        if os.path.exists("non_existent_file.ini"):
            os.remove("non_existent_file.ini")

        with self.assertRaisesRegex(
            Exception,
            "Section postgresql is not found in the non_existent_file.ini file.",
        ):
            config(filename="non_existent_file.ini")
