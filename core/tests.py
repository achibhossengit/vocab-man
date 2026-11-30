from django.db import IntegrityError, transaction
from django.test import TestCase

from core.models import WordProfile


class WordProfileTests(TestCase):
    def test_one_row_per_language_pair_and_word(self):
        WordProfile.objects.create(
            lan_code="bn-en",
            word="Happy",
            meanings=[" সুখী ", "সুখী", "আনন্দিত"],
            pos=["Adjective", "noun"],
            synonyms=["joyful"],
            antonyms=["sad"],
            examples=["I feel happy about the result."],
        )
        profile = WordProfile.objects.get()
        self.assertEqual(profile.lan_code, "bn-en")
        self.assertEqual(profile.word, "Happy")
        self.assertEqual(profile.meanings, ["সুখী", "আনন্দিত"])
        self.assertEqual(profile.pos, ["adjective", "noun"])

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                WordProfile.objects.create(lan_code="BN-EN", word="happy")

        other = WordProfile.objects.create(lan_code="bn-ar", word="happy")
        self.assertEqual(other.word, "happy")
