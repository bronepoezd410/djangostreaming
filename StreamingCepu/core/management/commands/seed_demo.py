import csv
import sys
from datetime import timedelta
from pathlib import Path
from random import Random

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.models import Film, Comment, Rating, UserProfile


class Command(BaseCommand):
    help = "Seed a local demo from a private semicolon-separated account CSV on stdin."

    @transaction.atomic
    def handle(self, *args, **options):
        if not (settings.DEBUG and settings.LOCAL_DEMO):
            raise CommandError("Local demo mode required")
        rows = list(csv.reader(sys.stdin, delimiter=";"))[1:]
        rows = [row for row in rows if row]
        if len(rows) != 20:
            raise CommandError("Expected 20 accounts")
        now = timezone.now()
        users = []
        for i, (first, last, name, password, email) in enumerate(rows):
            if not name.startswith("demo_") or not email.endswith("@example.invalid") or len(password) < 16:
                raise CommandError("Invalid demo account")
            user = User.objects.filter(username=name).first()
            if user:
                if user.email != email or not user.check_password(password) or user.is_staff or user.is_superuser:
                    raise CommandError("Account conflict")
            else:
                user = User.objects.create_user(name, email, password, first_name=first, last_name=last,
                                                date_joined=now - timedelta(days=65 + i))
            UserProfile.objects.get_or_create(user=user)
            users.append(user)
        if len(set(users)) != 20:
            raise CommandError("Duplicate account")
        rng = Random(501)
        films = {film.title: film for film in Film.objects.only("id", "title")}
        lines = Path(__file__).with_name("demo_activity.txt").read_text(encoding="utf8").splitlines()
        for i, line in enumerate(lines):
            title, review, short, question = line.split("|")
            film = films[title]
            for j, text in enumerate((review, short)):
                user = users[(i + 9 * j) % len(users)]
                score = rng.choice([6, 7, 7, 8, 8, 9, 9, 10])
                item, created = Rating.objects.get_or_create(
                    user=user, film=film, defaults={"comment": text, "rating": score})
                if created:
                    Rating.objects.filter(pk=item.pk).update(
                        rated_at=now - timedelta(minutes=rng.randint(100, 75000)))
            item, created = Comment.objects.get_or_create(
                user=users[(i + 4) % len(users)], film=film, defaults={"text": question})
            if created:
                Comment.objects.filter(pk=item.pk).update(
                    created_at=now - timedelta(minutes=rng.randint(5, 40000)))
        self.stdout.write(f"Demo: {len(users)} users, {Rating.objects.filter(user__in=users).count()} reviews, "
                          f"{Comment.objects.filter(user__in=users).count()} comments")
