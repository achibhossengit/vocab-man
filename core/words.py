from django.db.models.functions import Lower

from .llm import LANGUAGE_NAMES
from .models import WordLan, WordProfile


def split_pair(pair):
    parts = str(pair or "").split("-", 1)
    if len(parts) == 2 and parts[0] in LANGUAGE_NAMES and parts[1] in LANGUAGE_NAMES and parts[0] != parts[1]:
        return parts[0], parts[1]
    return WordLan.EN, WordLan.BN


def _script(lan, char):
    if lan == WordLan.BN:
        return "\u0980" <= char <= "\u09ff"
    if lan == WordLan.AR:
        return "\u0600" <= char <= "\u06ff" or "\u0750" <= char <= "\u077f"
    if lan == WordLan.EN:
        return "A" <= char <= "Z" or "a" <= char <= "z"
    return False


def word_language(word, known, learn):
    scores = {known: 0, learn: 0}
    for char in word:
        if _script(known, char):
            scores[known] += 1
        if _script(learn, char):
            scores[learn] += 1
    if scores[learn] > scores[known]:
        return learn
    if scores[known]:
        return known
    if scores[learn]:
        return learn
    return known


def _clean(value):
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())


def suggest_words(term, lan="en"):
    term = _clean(term)
    if not term or lan not in LANGUAGE_NAMES:
        return []
    profiles = WordProfile.objects.filter(lan_code__endswith=f"-{lan}")
    exact = profiles.filter(word__iexact=term).values_list("word", flat=True).first()
    rows = (
        profiles.filter(word__istartswith=term)
        .exclude(word__iexact=term)
        .annotate(word_key=Lower("word"))
        .order_by("word_key")
        .values_list("word", "word_key")
    )
    words = [exact] if exact else []
    seen = {term.casefold()} if exact else set()
    for word, key in rows:
        if key in seen:
            continue
        seen.add(key)
        words.append(word)
        if len(words) == 5:
            break
    return [{"word": word, "bn": lan == WordLan.BN} for word in words]


def find_profiles(lan_code, word):
    word = _clean(word)
    if not word:
        return []
    return list(WordProfile.objects.filter(lan_code=lan_code, word__iexact=word).order_by("id"))


def card_from_profile(profile, options):
    primary, secondary = profile.lan_code.split("-", 1)
    meanings = profile.meanings or []
    return {
        "meaning": meanings[0] if meanings else "",
        "meaning_bn": primary == WordLan.BN,
        "pos": list(profile.pos or []),
        "pos_bn": secondary == "bn",
        "definition": "",
        "definition_bn": False,
        "synonyms": list(profile.synonyms or [])[: options["synonyms"]],
        "synonyms_bn": secondary == "bn",
        "antonyms": list(profile.antonyms or [])[: options["antonyms"]],
        "antonyms_bn": secondary == "bn",
        "examples": list(profile.examples or [])[: options["examples"]],
        "examples_bn": secondary == "bn",
    }


def lookup_word(word, options, generate=None):
    word = _clean(word)
    if not word:
        return None
    primary, secondary = split_pair(options.get("pair"))
    profile = (
        WordProfile.objects.filter(
            lan_code__in=(f"{primary}-{secondary}", f"{secondary}-{primary}"),
            word__iexact=word,
        )
        .order_by("id")
        .first()
    )
    if profile is None:
        return None
    return card_from_profile(profile, options)
