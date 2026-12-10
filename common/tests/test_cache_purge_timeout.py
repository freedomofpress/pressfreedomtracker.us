"""
Diagnostics for issue #1503: which edits actually send a purge request
to Cloudflare, and for which exact URLs.

No Cloudflare account is needed: the Cloudflare backend is configured
with fake credentials and the HTTP calls it would make are intercepted
and recorded instead of sent.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings

from wagtail.contrib.frontend_cache import signal_handlers as wagtail_fc
from wagtail.models import Site
from wagtail.signals import page_published, page_unpublished

from incident.tests.factories import (
    IncidentIndexPageFactory,
    IncidentPageFactory,
)


FAKE_CLOUDFLARE = {
    "cloudflare": {
        "BACKEND": "wagtail.contrib.frontend_cache.backends.CloudflareBackend",
        "EMAIL": "fake@example.com",
        "TOKEN": "fake-token",
        "ZONEID": "fake-zone",
    },
}


def fake_response():
    response = MagicMock(status_code=200)
    response.json.return_value = {"success": True, "errors": []}
    return response


@override_settings(WAGTAILFRONTENDCACHE=FAKE_CLOUDFLARE)
class CloudflareTimeoutDiagnostics(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # wagtail.contrib.frontend_cache is only added to INSTALLED_APPS in
        # production settings, so connect its signal handlers by hand here,
        # exactly as its AppConfig.ready() does in production.
        wagtail_fc.register_signal_handlers()

    @classmethod
    def tearDownClass(cls):
        page_published.disconnect(wagtail_fc.page_published_signal_handler)
        page_unpublished.disconnect(wagtail_fc.page_unpublished_signal_handler)
        super().tearDownClass()

    def setUp(self):
        # Intercept what *would* be sent to Cloudflare. Nothing leaves the
        # machine. Wagtail's backend uses requests.post (URL purges); the
        # project's cloudflare/utils.py uses requests.delete (tags/URLs/all).
        self.post = patch(
            "wagtail.contrib.frontend_cache.backends.cloudflare.requests.post",
            return_value=fake_response(),
        ).start()
        self.delete = patch(
            "cloudflare.utils.requests.delete", return_value=fake_response()
        ).start()
        self.addCleanup(patch.stopall)

        site = Site.objects.get(is_default_site=True)
        self.site = site
        self.index = IncidentIndexPageFactory(parent=site.root_page, slug="incidents")
        self.incident = IncidentPageFactory(parent=self.index, slug="arrest")
        self.incident.save_revision().publish()
        self.reset()

    def reset(self):
        self.post.reset_mock()
        self.delete.reset_mock()

    # -- helpers ---------------------------------------------------------

    def purged_urls(self):
        urls = []
        for call in self.post.call_args_list + self.delete.call_args_list:
            urls += call.kwargs.get("json", {}).get("files", [])
        return urls

    def purged_tags(self):
        tags = []
        for call in self.delete.call_args_list:
            tags += call.kwargs.get("json", {}).get("tags", [])
        return tags

    def report(self, label):
        print(f"\n--- {label}")
        print(f"    Site root_url: {self.site.root_url}")
        print(f"    URLs purged:   {sorted(self.purged_urls()) or 'NONE'}")
        print(f"    Tags purged:   {self.purged_tags() or 'NONE'}")

    def test_timeout_in_project_purge_does_not_skip_page_purge(self):
        import requests

        receivers = [
            f"{r.__module__}.{r.__name__}"
            for r in page_published._live_receivers(type(self.incident))[0]
        ]
        print("\n--- page_published receivers for IncidentPage, in call order:")
        for r in receivers:
            print("    ", r)

        self.delete.side_effect = requests.exceptions.ReadTimeout("simulated")
        self.incident.title = "Edited during Cloudflare slowness"
        self.incident.save_revision().publish()

        self.incident.refresh_from_db()
        self.report("Publish while a Cloudflare tag purge times out")
        print(f"    Live title in DB: {self.incident.title!r}")

        # New content is live in the database...
        self.assertEqual(self.incident.title, "Edited during Cloudflare slowness")
        # ...and the incident's own URL is still sent to Cloudflare.
        self.assertIn(self.incident.get_full_url(), self.purged_urls())
