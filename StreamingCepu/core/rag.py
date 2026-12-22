"""Django owns the source texts, links, access policy and context budget."""
import json

import requests
from rest_framework import serializers
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .knowledge import DATA, documents, guides_for
from .semantic import passage

CORPORA = ("films", "guides", "help")
ENDPOINT = "http://rag:8080/v1/retrieve"


class RetrievalUnavailable(Exception):
    pass


def corpus_rows(corpus):
    if corpus == "films":
        return list(documents())
    if corpus == "guides":
        return guides_for()
    if corpus == "help":
        return json.loads((DATA / "help.json").read_text(encoding="utf8"))
    raise ValueError("Invalid corpus")


def index_text(corpus, row):
    if corpus == "films":
        return passage(row)
    if corpus == "guides":
        return " ".join([row["title"], row["description"], *(i["title"] for i in row["items"])])
    return row["text"]


def retrieve_rows(corpus, rows, query, limit):
    public = {key: index_text(corpus, row)[:8192]
              for key, row in rows.items()}
    try:
        with requests.Session() as client:
            client.trust_env = False
            response = client.post(ENDPOINT, json=dict(corpus=corpus, documents=public,
                                   query=query, limit=limit), timeout=(1, 45 if not query else 25),
                                   allow_redirects=False)
            if response.status_code != 200:
                raise RetrievalUnavailable
            data = response.json()
        hits = data["hits"]
        if not (isinstance(hits, list) and len(hits) <= limit and
                all(isinstance(k, str) and k in rows for k in hits) and len(set(hits)) == len(hits)
                and data["indexed"] == len(rows) and type(data["updated"]) is int):
            raise RetrievalUnavailable
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        raise RetrievalUnavailable from exc

    return hits, data["updated"]


def context(corpus, query="", limit=5):
    rows = {r["id"]: r for r in corpus_rows(corpus)}
    hits, updated = retrieve_rows(corpus, rows, query, limit)
    sources = []
    remaining = 6000
    for key in hits:
        row = rows[key]
        text = row["text"][:min(1500, remaining)]
        if not text:
            break
        remaining -= len(text)
        urls = [item["url"] for item in row["items"]] if corpus == "guides" else [row["url"]]
        sources.append({"id": key, "text": text, "urls": urls})
    return {"corpus": corpus, "sources": sources, "indexed": len(rows), "updated": updated}


class ContextInput(serializers.Serializer):
    corpus = serializers.ChoiceField(choices=CORPORA)
    query = serializers.CharField(max_length=255, allow_blank=False)
    limit = serializers.IntegerField(min_value=1, max_value=10, default=5)


class ContextThrottle(UserRateThrottle):
    rate = "30/min"


class ContextView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    throttle_classes = [ContextThrottle]

    def post(self, request):
        form = ContextInput(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            result = context(**form.validated_data)
        except RetrievalUnavailable:
            return Response({"detail": "Поиск контекста временно недоступен."}, status=503)
        return Response(result, headers={"Cache-Control": "private, no-store"})
