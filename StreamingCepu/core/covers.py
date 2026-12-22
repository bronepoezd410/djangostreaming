"""Original vector artwork for catalog entries without a supplied poster."""
import math
import random
import textwrap
from html import escape

from django.http import Http404, HttpResponse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_safe

from .knowledge import ENTRIES

PALETTES = [
    ("101734", "e75532", "ffc275"), ("102d30", "058b87", "f9d487"),
    ("191b36", "6856ba", "ffac99"), ("261526", "ac2140", "ffd593"),
    ("071c36", "236eba", "a6f1ed"), ("301d1c", "be6131", "f6d79d"),
]


def artwork(qid, item):
    rng = random.Random(qid)
    dark, mid, light = rng.choice(PALETTES)
    x, y = rng.randint(140, 340), rng.randint(180, 285)
    space = set(item["tags"]) & {"космос", "наука", "искусственный интеллект", "киберпанк"}
    city = set(item["tags"]) & {"Москва", "мафия", "Париж", "расследование", "Берлин", "джаз"}
    scene = "orbit" if space else "city" if city else rng.choice(["city", "mountain", "sea", "forest"])
    if set(item["tags"]) & {"океан", "море", "пираты", "остров", "цунами"}:
        scene = "sea"
    elif set(item["tags"]) & {"джунгли", "лес", "духи", "феи"}:
        scene = "forest"
    elif set(item["tags"]) & {"горы", "Шотландия", "драконы", "альпинизм"}:
        scene = "mountain"
    elif set(item["tags"]) & {"Готэм", "Нью-Йорк", "шпионаж", "Лондон", "супергерои"}:
        scene = "city"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="720" viewBox="0 0 480 720">',
             f'<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#{dark}"/>'
             f'<stop offset="1" stop-color="#{mid}"/></linearGradient></defs>',
             f'<rect width="480" height="720" fill="#{dark}"/>',
             '<rect width="480" height="470" fill="url(#sky)"/>',
             f'<g fill="#{light}">']
    for _ in range(65):
        parts.append(f'<circle cx="{rng.randrange(480)}" cy="{rng.randrange(360)}" r="{rng.choice([0.6,1,1.5])}"/>')
    parts.append(f'<circle cx="{x}" cy="{y}" r="{rng.randint(85,139)}"/></g>')
    if scene == "orbit":
        for radius in (170, 205, 235):
            parts.append(f'<ellipse cx="{x}" cy="{y}" rx="{radius}" ry="{radius//4}" '
                         f'transform="rotate(-32 {x} {y})" stroke="white" fill="none"/>')
        parts.append(f'<circle cx="{x-38}" cy="{y-42}" r="75" fill="#{dark}"/>')
    for layer in range(3):
        points = []
        for i in range(0, 501, 20):
            b = 320 + layer * 52
            if scene == "city":
                h = b - rng.randrange(15, 150)
                points.extend([(i, h), (i+20, h)])
            elif scene == "forest":
                points.extend([(i, b), (i+10, b-rng.randrange(20, 140))])
            elif scene == "mountain":
                points.append((i, b + int(55*math.sin(i/68+layer)) - rng.randrange(35)))
            else:
                points.append((i, b + int(12*math.sin(i/67+layer))))
        line = " ".join(f"{a},{b}" for a, b in points)
        parts.append(f'<polygon points="0,490 {line} 500,490" fill="#{dark}" opacity="{[0.4,0.65,1][layer]}"/>')
    if scene == "sea":
        for i in range(26):
            w = rng.randrange(12, 100)
            parts.append(f'<rect x="{x-w//2}" y="{333+i*5}" width="{w}" height="2" fill="#{light}"/>')
    parts.append(f'<g font-family="Arial,sans-serif" fill="#{light}" font-size="16" letter-spacing="4">'
                 f'<text x="32" y="46">STREAMKIPU</text><text x="384" y="46">{item["year"]}</text></g>')
    lines = textwrap.wrap(item["title"].upper(), width=17, break_long_words=False)
    size = min(54, 390 / max(map(len, lines)) / .8, 166 / len(lines))
    for i, line in enumerate(lines):
        parts.append(f'<text x="30" y="{522+i*size*1.1}" font-family="Arial,sans-serif" font-weight="900" '
                     f'font-size="{size}" fill="#fff">{escape(line)}</text>')
    parts.append(f'<path d="M32 679H448" stroke="#{light}" stroke-width="4"/></svg>')
    return "".join(parts)


@require_safe
@cache_control(public=True, max_age=86400)
def cover(request, qid):
    if qid not in ENTRIES:
        raise Http404
    return HttpResponse(artwork(qid, ENTRIES[qid]), content_type="image/svg+xml")
