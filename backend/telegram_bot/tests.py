from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from crm.models import Client, Event, StaffRole
from telegram_bot.parser import parse_message, draft_to_datetimes
from telegram_bot.services import process_text


class ParserTests(SimpleTestCase):
    def test_example_a(self):
        text = """
Клиент: Иван Петров
Телефон: +79001234567
Дата: 05.12.2026
Гости: 80
Средний чек: 4500
Тип: Свадьба
"""
        draft = parse_message(text)
        self.assertEqual(draft.full_name, "Иван Петров")
        self.assertEqual(draft.phone, "+79001234567")
        self.assertEqual(draft.guests, 80)
        self.assertEqual(draft.avg_check, 4500)
        self.assertEqual(draft.title, "Свадьба")
        starts, ends = draft_to_datetimes(draft)
        self.assertEqual(starts.hour, 18)
        self.assertEqual(ends.hour, 23)

    def test_example_b_space_keys(self):
        text = """
имя Мария Сидорова
тел 89001112233
дата 20.12.2026
время 17:00
сумма 250000
событие Корпоратив
гости 40
"""
        draft = parse_message(text)
        self.assertEqual(draft.full_name, "Мария Сидорова")
        self.assertEqual(draft.banquet_total, 250000)
        self.assertEqual(draft.revenue_mode, "banquet_total")
        starts, ends = draft_to_datetimes(draft)
        self.assertEqual(starts.hour, 17)


class ProcessTextTests(TestCase):
    def setUp(self):
        for code, name in [
            ("waiter", "Официант"),
            ("cook", "Повар"),
        ]:
            StaffRole.objects.create(code=code, name_ru=name)

    def test_creates_booked_event(self):
        reply = process_text(
            """
Клиент: Иван Петров
Телефон: 89001234567
Дата: 05.12.2026
Гости: 80
Средний чек: 4500
Тип: Свадьба
"""
        )
        self.assertIn("Бронь #", reply)
        self.assertIn("Иван Петров", reply)
        client = Client.objects.get(phone="+79001234567")
        event = Event.objects.get(client=client)
        self.assertEqual(event.status, Event.Status.BOOKED)
        self.assertEqual(event.source, Event.Source.TELEGRAM)
        self.assertEqual(event.guests, 80)

    def test_parse_failure_russian(self):
        reply = process_text("привет")
        self.assertIn("Не понял", reply)
