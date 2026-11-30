import django.db.models.functions.text
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0002_wordprofile_wordrelation"),
    ]

    operations = [
        migrations.DeleteModel(name="WordRelation"),
        migrations.DeleteModel(name="WordProfile"),
        migrations.CreateModel(
            name="WordProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("lan_code", models.CharField(max_length=16)),
                ("word", models.CharField(max_length=255)),
                ("meanings", models.JSONField(default=list)),
                ("pos", models.JSONField(default=list)),
                ("synonyms", models.JSONField(default=list)),
                ("antonyms", models.JSONField(default=list)),
                ("examples", models.JSONField(default=list)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["lan_code", "word"], name="word_profile_lan_code_word"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        django.db.models.functions.text.Lower("lan_code"),
                        django.db.models.functions.text.Lower("word"),
                        name="unique_word_profile_lan_code_word",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            lan_code__in=[
                                "en-bn",
                                "en-ar",
                                "bn-en",
                                "bn-ar",
                                "ar-en",
                                "ar-bn",
                            ]
                        ),
                        name="word_profile_lan_code_known",
                    ),
                ],
            },
        ),
    ]
