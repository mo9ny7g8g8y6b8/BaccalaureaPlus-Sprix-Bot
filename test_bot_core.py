import unittest
from pathlib import Path
from bot_core import load_bank, search_bank, normalize

BASE = Path(__file__).parent
class BankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.bank = load_bank(BASE / 'bank_questions_answers.json')
    def test_count_and_schema(self):
        self.assertEqual(len(self.bank), 654)
        self.assertTrue(all(x['question'] and x['answer'] for x in self.bank))
    def test_known_exact_question(self):
        q = 'في رأيك، ما السبب الرئيسي الذي حال دون انتشار نظام المقايضة في المجتمع ككل؟'
        score, row = search_bank(q, self.bank, 1)[0]
        self.assertEqual(row['id'], 1)
        self.assertEqual(score, 1.0)
    def test_arabic_normalization(self):
        self.assertEqual(normalize('إِنَّ المالَ مُهِمٌّ'), normalize('ان المال مهم'))
    def test_known_entrepreneur_question(self):
        q = next(x['question'] for x in self.bank if x['id'] == 449)
        score, row = search_bank(q, self.bank, 1)[0]
        self.assertEqual(row['id'], 449)
        self.assertEqual(score, 1.0)

if __name__ == '__main__': unittest.main()
