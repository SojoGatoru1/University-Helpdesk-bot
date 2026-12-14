import unittest

from helpdesk_bot.engine import DEFAULT_CSV, UNKNOWN_REPLY, HelpdeskBot, is_greeting


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = HelpdeskBot(DEFAULT_CSV)

    def test_loads_all_rows(self):
        self.assertEqual(len(self.bot.rows), 24)

    def test_cgpa_question(self):
        _, _, row = self.bot.answer("How is CGPA calculated?")
        self.assertEqual(row["question"], "How is CGPA calculated?")

    def test_synonym_gpa(self):
        _, _, row = self.bot.answer("how do I compute my gpa")
        self.assertEqual(row["category"], "CGPA")

    def test_payment_deadline(self):
        _, _, row = self.bot.answer("What is the last date of monthly payment?")
        self.assertEqual(row["category"], "Fees")

    def test_unknown_question(self):
        answer, _, row = self.bot.answer("Who won the football match yesterday?")
        self.assertIsNone(row)
        self.assertEqual(answer, UNKNOWN_REPLY)

    def test_greeting(self):
        self.assertTrue(is_greeting("Hello!"))
        self.assertTrue(is_greeting("good morning"))
        self.assertFalse(is_greeting("hello what is the fee"))
        answer, _, row = self.bot.answer("hi")
        self.assertEqual(answer, "Hello! How may I help you?")
        self.assertIsNone(row)

    def test_empty_input(self):
        answer, _, _ = self.bot.answer("???")
        self.assertEqual(answer, "Please type a question.")


if __name__ == "__main__":
    unittest.main()
