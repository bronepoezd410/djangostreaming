from pathlib import Path
from tempfile import TemporaryDirectory

from django.conf import settings
from django.test import override_settings
from rest_framework.test import APITestCase

from core.models import Film


@override_settings(DEBUG=True, LOCAL_DEMO=True)
class LocalDemoTests(APITestCase):
    def test_registration_login_and_profile(self):
        credentials = dict(username="viewer5", password="Example-Strong!921", browser_session=True)
        headers = dict(format="json", HTTP_ORIGIN=settings.FRONTEND_ORIGIN)
        created = self.client.post("/api/register/", dict(
            credentials, email="viewer5@example.invalid", password2=credentials["password"]), **headers)
        self.assertEqual(created.status_code, 201)
        self.assertNotIn("refresh", created.data)
        logged = self.client.post("/api/token/", credentials, **headers)
        self.assertEqual(logged.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + logged.data["access"])
        self.assertEqual(self.client.get("/api/profile/").data["username"], "viewer5")

    def test_origin_and_non_browser_requests(self):
        for endpoint in ("/api/token/", "/api/register/"):
            self.assertEqual(self.client.post(endpoint, {"browser_session": True}, format="json",
                                              HTTP_ORIGIN="https://example.invalid").status_code, 403)
            self.assertEqual(self.client.post(endpoint, {}, format="json").status_code, 400)

    def test_demo_requires_debug(self):
        with override_settings(DEBUG=False):
            response = self.client.post("/api/token/", {"browser_session": True}, format="json",
                                        HTTP_ORIGIN=settings.FRONTEND_ORIGIN)
            self.assertIn("reCAPTCHA", str(response.data))

    def test_demo_fallback_preserves_real_video_and_access_checks(self):
        with TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            videos = Path(folder) / "films/videos"
            videos.mkdir(parents=True)
            (videos / "streamkipu-demo.mp4").write_bytes(b"demo")
            film = Film.objects.create(title="Test", duration=90, release_date="2010-01-01",
                                       video="films/videos/movie.mp4")
            url = f"/api/films/{film.pk}/video/"
            headers = dict(HTTP_REFERER=settings.FRONTEND_ORIGIN + "/")
            self.assertEqual(self.client.get(url, **headers).status_code, 403)
            with override_settings(LOCAL_DEMO=False):
                self.assertEqual(self.client.head(url, **headers).status_code, 404)
            self.assertIn("X-Watermark-Text", self.client.head(url, **headers))
            response = self.client.get(url, HTTP_RANGE="bytes=1-2", **headers)
            self.assertEqual(response.status_code, 206)
            self.assertEqual(b"".join(response.streaming_content), b"em")
            (videos / "movie.mp4").write_bytes(b"real")
            self.assertEqual(b"".join(self.client.get(url, **headers).streaming_content), b"real")
