"""Extractive site help. Only reviewed local articles can become answers."""
import re

from rest_framework import serializers
from rest_framework.response import Response

from .rag import ContextView, RetrievalUnavailable, corpus_rows, retrieve_rows

# Distinctive Russian word stems, including common paraphrases of the UI labels.
TOPICS = {
    "search": "найт поиск ищу сюжет описан названи смысл",
    "genre": "жанр",
    "time": "коротк огранич минут часов",
    "play": "плеер воспроизв включ запуст загружа играет открывается",
    "demo": "ролик демо одинаков минуту тестов",
    "rating": "оцен балл звезд рейтинг отзыв",
    "comments": "коммент обсужд",
    "resume": "продолж устройств телефон ноутбук компьютер остановил",
    "restart": "сначала начал заново сбросил",
    "history": "истор убрать удал очист стерет",
    "profile": "данны профил имен имя почт фамил",
    "avatar": "аватар фот картин изображ",
    "sync": "позици прогресс сохран обнов синхрон",
    "guides": "похож аналог",
    "why": "вместе тематич подборк",
    "mood": "настроен атмосфер",
    "runtime": "длител хронометраж",
    "reset": "фильтр сброс вернут",
    "empty": "результат пуст находит найден",
    "guest": "гост",
    "repeat": "повтор повторно",
    "history-rating": "истор оценк",
    "private": "видит виден доступ чуж приват мою",
    "personal": "персонал рекомендац вкус предпочтен подбор",
    "unseen": "скры исключ просмотренн смотрел видел",
    "login": "войти вход зарегистр регистраци",
    "logout": "выйти выход разлогин",
}


class Question(serializers.Serializer):
    query = serializers.CharField(max_length=255)


def answer(query):
    articles = {r["id"]: r for r in corpus_rows("help")}
    words = re.findall("[а-яa-z0-9]+", query.casefold().replace("ё", "е"))
    def mentions(*prefixes):
        return any(word.startswith(prefixes) for word in words)

    clearing = mentions("очист", "стер", "удал", "убра") and mentions("просмотренн", "истор")
    unsupported = (mentions("удал", "закры", "заблокир") and mentions("аккаунт", "профиль")
                   and not mentions("аватар", "фото", "истор", "отзыв"))
    if unsupported or mentions("скача", "оплат", "подписк", "парол"):
        return {"answer": None, "related": [], "fallback": False}
    fallback = False
    try:
        hits, _ = retrieve_rows("help", articles, query, 10)
    except RetrievalUnavailable:
        fallback, hits = True, []

    def score(key):
        title = articles[key]["text"].splitlines()[0]
        if query.casefold() == title.casefold():
            return 100
        stems = TOPICS.get(key, "").split()
        matches = sum(any(word.startswith(stem) for word in words) for stem in stems)
        if key == "history-rating" and matches < 2:
            return 0
        if key == "history" and clearing and not mentions("оцен", "отзыв"):
            return 10
        if key == "profile" and mentions("мои", "где") and mentions("отзыв"):
            return 10
        if key == "history" and not mentions("истор"):
            return 0
        if not matches:
            return 0
        semantic = 1 / (1 + hits.index(key)) if key in hits else 0
        return matches + 1.25 * semantic

    ranked = sorted(((score(key), key) for key in articles), reverse=True)
    relevant = [key for value, key in ranked if value]
    result = {"answer": None, "related": [], "fallback": fallback}
    if relevant:
        key = relevant[0]
        row = articles[key]
        title, text = row["text"].split("\n", 1)
        result["answer"] = {"id": key, "title": title, "text": text, "url": row["url"]}
        result["related"] = [articles[k]["text"].splitlines()[0]
                             for k in dict.fromkeys(relevant[1:] + hits) if k != key][:3]
    return result


class SiteAssistant(ContextView):
    def post(self, request):
        form = Question(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(answer(form.validated_data["query"]),
                        headers={"Cache-Control": "private, no-store"})
