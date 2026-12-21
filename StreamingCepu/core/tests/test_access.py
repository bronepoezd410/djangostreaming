from unittest.mock import patch

import requests
from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from core.models import Film, WatchHistory


class AccessTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("viewer")
        self.other = User.objects.create_user("another")
        self.film = Film.objects.create(
            title="Demo", release_date="2020-01-01", duration=90,
            video=SimpleUploadedFile("demo.mp4", b"0123456789"),
        )
        self.url = f"/api/films/{self.film.pk}/video/"
        self.headers = {"HTTP_REFERER": settings.FRONTEND_ORIGIN + "/"}

    def test_catalog_roles(self):
        self.assertEqual(self.client.get("/api/films/").status_code, 200)
        for endpoint in ("/api/films/", "/api/genres/"):
            self.assertEqual(self.client.post(endpoint, {}).status_code, 401)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post("/api/genres/", {"name": "Drama"}).status_code, 403)
        self.owner.is_staff = True
        self.assertEqual(self.client.post("/api/genres/", {"name": "Drama"}).status_code, 201)

    def test_private_history(self):
        endpoint = "/api/watch-history/"
        self.assertEqual(self.client.get(endpoint).status_code, 401)
        self.client.force_authenticate(self.owner)
        response = self.client.post(endpoint, {"film": self.film.pk, "user": self.other.pk})
        self.assertEqual(response.status_code, 201)
        record = WatchHistory.objects.get()
        self.assertEqual(record.user, self.owner)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(endpoint).data, [])
        self.assertEqual(self.client.get(f"{endpoint}{record.pk}/").status_code, 404)

    def test_comment_author(self):
        self.client.force_authenticate(self.owner)
        r = self.client.post(f"/api/films/{self.film.pk}/comments/",
                             {"text": "Good", "user": self.other.pk})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["user"], self.owner.pk)

    def test_private_media_and_public_metadata(self):
        self.client.force_authenticate(self.owner)
        film = self.client.get("/api/films/").data[0]
        self.assertFalse({"video", "video_path_encrypted"} & film.keys())
        self.assertNotIn("?", film["video_url"])
        self.assertEqual(self.client.get(self.film.video.url).status_code, 404)

    def test_guest_range(self):
        head = self.client.head(self.url, **self.headers)
        self.assertEqual(head["X-Watermark-Text"], "fu")
        for spec, expected in (("2-4", b"234"), ("-2", b"89"), ("8-", b"89")):
            r = self.client.get(self.url, HTTP_RANGE="bytes=" + spec, **self.headers)
            self.assertEqual(r.status_code, 206)
            self.assertEqual(b"".join(r.streaming_content), expected)
        self.assertEqual(self.client.get(self.url, HTTP_RANGE="bytes=20-", **self.headers).status_code, 416)

    def test_user_playback(self):
        access = str(RefreshToken.for_user(self.owner).access_token)
        head = self.client.head(self.url, HTTP_AUTHORIZATION="Bearer " + access, **self.headers)
        self.assertEqual(head["X-Watermark-Text"], f"u{self.owner.pk}")
        self.assertTrue(head.cookies["playback"]["httponly"])
        r = self.client.get(self.url, **self.headers)
        self.assertEqual(r["X-Watermark-Text"], head["X-Watermark-Text"])
        self.assertEqual(b"".join(r.streaming_content), b"0123456789")

    def test_logout_revokes_refresh(self):
        data = {"refresh": str(RefreshToken.for_user(self.owner))}
        self.assertEqual(self.client.post("/api/token/logout/", data).status_code, 200)
        self.assertEqual(self.client.post("/api/token/refresh/", data).status_code, 401)

    @patch("requests.post", side_effect=requests.Timeout)
    def test_captcha_timeout(self, post):
        r = self.client.post("/api/token/", {"recaptcha_token": "demo"})
        self.assertEqual(r.status_code, 503)
        self.assertIn("timeout", post.call_args.kwargs)

    @patch("requests.post")
    def test_captcha_action(self, post):
        post.return_value.json.return_value = dict(success=True, score=0.9, action="register", hostname="localhost")
        self.assertEqual(self.client.post("/api/token/", {"recaptcha_token": "demo"}).status_code, 400)

    def test_avatar_validation(self):
        self.client.force_authenticate(self.owner)
        avatar = SimpleUploadedFile("fake.png", b"not an image")
        self.assertEqual(self.client.put("/api/profile/avatar/", {"avatar": avatar}).status_code, 400)

    @patch("requests.post")
    def test_browser_session(self, post):
        self.owner.set_password("test-password")
        self.owner.save()
        post.return_value.json.return_value = dict(success=True, score=0.9, action="login", hostname="localhost")
        opts = {"format": "json", "HTTP_ORIGIN": settings.FRONTEND_ORIGIN}
        payload = {"browser_session": True}
        login = self.client.post("/api/token/", dict(payload, username="viewer",
                                 password="test-password", recaptcha_token="demo"), **opts)
        self.assertEqual(login.status_code, 200)
        self.assertNotIn("refresh", login.data)
        cookie = login.cookies["stream_refresh"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Strict")
        self.assertEqual(self.client.post("/api/token/refresh/", payload, format="json").status_code, 403)
        renew = self.client.post("/api/token/refresh/", payload, **opts)
        self.assertEqual(renew.status_code, 200)
        self.assertNotIn("refresh", renew.data)
        self.assertNotEqual(renew.cookies["stream_refresh"].value, cookie.value)
        self.assertEqual(self.client.post("/api/token/logout/", payload, **opts).status_code, 200)
        self.assertEqual(self.client.post("/api/token/refresh/", payload, **opts).status_code, 401)

    def test_profile_update_does_not_change_role(self):
        self.client.force_authenticate(self.owner)
        res = self.client.put("/api/profile/", {"first_name": "Test", "is_staff": True})
        self.assertEqual(res.status_code, 200)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.first_name, "Test")
        self.assertFalse(self.owner.is_staff)

    def test_guest_requires_playback_cookie(self):
        self.assertEqual(self.client.get(self.url, **self.headers).status_code, 403)

    def test_default_avatar_is_shared(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.delete("/api/profile/avatar/").status_code, 200)
        self.assertEqual(self.client.delete("/api/profile/").status_code, 200)
        self.assertEqual(self.owner.profile.avatar.name, "avatars/default.png")

    def test_csp_reports(self):
        r = self.client.post("/csp-report/", b"invalid", content_type="application/csp-report")
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/csp-report/", b'{"csp-report":{"violated-directive":"img-src"}}',
                             content_type="application/csp-report")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Content-Security-Policy-Report-Only", r)

    def test_valid_avatar_upload_and_reset(self):
        from io import BytesIO
        from PIL import Image

        self.client.force_authenticate(self.owner)
        buf = BytesIO()
        Image.new("RGB", (4, 4), "blue").save(buf, "PNG")
        image = SimpleUploadedFile("avatar.png", buf.getvalue(), content_type="image/png")
        result = self.client.put("/api/profile/avatar/", {"avatar": image})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(self.client.get(result.data["avatar"]).status_code, 200)
        reset = self.client.delete("/api/profile/avatar/")
        self.assertEqual(reset.data["avatar"], "/media/avatars/default.png")

    def test_rating_belongs_to_route_film_and_current_user(self):
        from core.models import Rating

        self.client.force_authenticate(self.owner)
        endpoint = f"/films/{self.film.pk}/ratings/"
        response = self.client.post(endpoint, {"rating": "8.00", "comment": "Test"})
        self.assertEqual(response.status_code, 201)
        rating = Rating.objects.get()
        self.assertEqual((rating.user, rating.film), (self.owner, self.film))
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.put(f"{endpoint}{rating.pk}/", {"rating": "6.00"}).status_code, 403)

    def test_progress_sync(self):
        url = f"/api/watch-history/progress/{self.film.pk}/"
        self.assertEqual(self.client.get(url).status_code, 401)
        self.client.force_authenticate(self.owner)
        payload = dict(position=23, duration=60, revision=0)
        self.assertEqual(self.client.put(url, dict(payload, position=61)).status_code, 400)
        self.assertEqual(self.client.put(url, payload).data["revision"], 1)
        self.assertEqual(self.client.put(url, payload).status_code, 409)
        self.assertEqual(self.client.get(url).data["position"], 23)
        self.assertEqual(self.client.put(url, dict(payload, revision=1, position=60)).status_code, 200)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(url).data["position"], 0)
        self.assertEqual(WatchHistory.objects.count(), 1)

    def test_preferences_and_limits(self):
        from core.models import Genre
        self.film.genres.add(Genre.objects.create(name="Drama"))
        url = f"/films/{self.film.pk}/ratings/"
        self.client.force_authenticate(self.owner)
        for score, expected in [(0, 400), (11, 400), (10, 201), (5, 400)]:
            self.assertEqual(self.client.post(url, {"rating": score}).status_code, expected)
        prefs = "/api/watch-history/preferences/"
        self.assertEqual(self.client.get(prefs).data[0]["mean"], 10)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(prefs).data, [])

    def test_catalog_images_and_cors(self):
        r = self.client.options(self.url, HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
                                HTTP_ACCESS_CONTROL_REQUEST_METHOD="HEAD",
                                HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization")
        self.assertEqual(r["Access-Control-Allow-Origin"], settings.FRONTEND_ORIGIN)
        self.assertEqual(r["Access-Control-Allow-Credentials"], "true")
