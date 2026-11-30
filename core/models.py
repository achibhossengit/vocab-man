from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("A superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("A superuser must have is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField("email address", unique=True)
    daily_word_limit = models.PositiveSmallIntegerField(
        default=10,
        help_text="Distinct words this account may send to the model per UTC day.",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email


class WordLan(models.TextChoices):
    EN = "en", "English"
    BN = "bn", "Bangla"
    AR = "ar", "Arabic"


def lan_codes():
    return tuple(
        f"{primary}-{secondary}"
        for primary in WordLan.values
        for secondary in WordLan.values
        if primary != secondary
    )


def _text_list(value, *, lower_ascii=False):
    if not isinstance(value, list):
        return []
    cleaned = []
    seen = set()
    for item in value:
        if not isinstance(item, str):
            continue
        text = " ".join(item.split())
        if lower_ascii and text.isascii():
            text = text.lower()
        key = text.casefold()
        if not text or key in seen:
            continue
        seen.add(key)
        cleaned.append(text)
    return cleaned


class WordProfile(models.Model):
    lan_code = models.CharField(max_length=16)
    word = models.CharField(max_length=255)
    meanings = models.JSONField(default=list)
    pos = models.JSONField(default=list)
    synonyms = models.JSONField(default=list)
    antonyms = models.JSONField(default=list)
    examples = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower("lan_code"),
                models.functions.Lower("word"),
                name="unique_word_profile_lan_code_word",
            ),
            models.CheckConstraint(
                condition=models.Q(lan_code__in=lan_codes()),
                name="word_profile_lan_code_known",
            ),
        ]
        indexes = [
            models.Index(fields=["lan_code", "word"], name="word_profile_lan_code_word"),
        ]

    def save(self, *args, **kwargs):
        self.lan_code = self.lan_code.strip().lower()
        self.word = " ".join(self.word.split())
        self.meanings = _text_list(self.meanings)
        self.pos = _text_list(self.pos, lower_ascii=True)
        self.synonyms = _text_list(self.synonyms)
        self.antonyms = _text_list(self.antonyms)
        self.examples = _text_list(self.examples)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.word} ({self.lan_code})"
