from django.test import SimpleTestCase

from crm.services.phone import normalize_phone


class PhoneNormalizeTests(SimpleTestCase):
    def test_eight_to_plus7(self):
        self.assertEqual(normalize_phone("89001234567"), "+79001234567")

    def test_plus7(self):
        self.assertEqual(normalize_phone("+7 (900) 123-45-67"), "+79001234567")

    def test_ten_digits(self):
        self.assertEqual(normalize_phone("9001234567"), "+79001234567")
