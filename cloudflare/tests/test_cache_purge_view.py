from unittest.mock import patch

from django.contrib.auth.models import Group, Permission, User
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from cloudflare.tests.test_cache_tag_purge import WAGTAILFRONTENDCACHE_SETTINGS
from cloudflare.utils import has_cloudflare_backend
from cloudflare.wagtail_hooks import CachePurgeMenuItem, register_permissions
from incident.wagtail_hooks import register_tools_menu_item


class CachePurgeTestMixin:
    @classmethod
    def setUpTestData(cls):
        access_admin = Permission.objects.get(
            content_type__app_label="wagtailadmin", codename="access_admin"
        )
        purge_cache = Permission.objects.get(
            content_type__app_label="common", codename="purge_cache"
        )

        purgers = Group.objects.create(name="Cache purgers")
        purgers.permissions.add(access_admin, purge_cache)
        editors = Group.objects.create(name="Non purgers")
        editors.permissions.add(access_admin)

        cls.user_with_perm = User.objects.create_user("user_with_perm", password="pass")
        cls.user_with_perm.groups.add(purgers)
        cls.user_without_perm = User.objects.create_user(
            "user_without_perm", password="pass"
        )
        cls.user_without_perm.groups.add(editors)


class CachePurgeViewTest(CachePurgeTestMixin, TestCase):
    def setUp(self):
        self.url = reverse("cache_purge")
        self.admin_root_url = reverse("wagtailadmin_home")

    @override_settings(WAGTAILFRONTENDCACHE=WAGTAILFRONTENDCACHE_SETTINGS)
    def test_get_with_permission_shows_purge_button(self):
        self.client.force_login(self.user_with_perm)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Purge entire cache")

    @override_settings(WAGTAILFRONTENDCACHE={})
    def test_get_without_cloudflare_settings_hides_purge_button(self):
        self.client.force_login(self.user_with_perm)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Purge entire cache")
        self.assertContains(response, "Cloudflare is not configured")

    @override_settings(WAGTAILFRONTENDCACHE=WAGTAILFRONTENDCACHE_SETTINGS)
    @patch("cloudflare.views.purge_all_from_cache")
    def test_post_with_permission_purges_cache(self, purge_all_from_cache):
        self.client.force_login(self.user_with_perm)
        response = self.client.post(self.url, follow=True)
        purge_all_from_cache.assert_called_once_with()
        self.assertRedirects(response, self.url)
        self.assertContains(
            response, "Requested a purge of the entire Cloudflare cache."
        )

    @override_settings(WAGTAILFRONTENDCACHE={})
    @patch("cloudflare.views.purge_all_from_cache")
    def test_post_without_cloudflare_settings_does_not_purge(
        self, purge_all_from_cache
    ):
        self.client.force_login(self.user_with_perm)
        response = self.client.post(self.url, follow=True)
        purge_all_from_cache.assert_not_called()
        self.assertRedirects(response, self.url)
        self.assertContains(
            response, "Cloudflare is not configured, nothing was purged."
        )

    def test_get_without_permission_redirects_to_admin_root(self):
        self.client.force_login(self.user_without_perm)
        response = self.client.get(self.url)
        self.assertRedirects(response, self.admin_root_url)

    @patch("cloudflare.views.purge_all_from_cache")
    def test_post_without_permission_redirects_to_admin_root(
        self, purge_all_from_cache
    ):
        self.client.force_login(self.user_without_perm)
        response = self.client.post(self.url)
        self.assertRedirects(response, self.admin_root_url)
        purge_all_from_cache.assert_not_called()


class CachePurgeMenuItemTest(CachePurgeTestMixin, TestCase):
    def setUp(self):
        tools = register_tools_menu_item()
        self.menu_item = next(
            item
            for item in tools.menu.registered_menu_items
            if item.label == "Cache purge"
        )
        self.request = RequestFactory().get("/admin/")

    def test_tools_submenu_contains_cache_purge_item(self):
        self.assertIsInstance(self.menu_item, CachePurgeMenuItem)
        self.assertEqual(self.menu_item.label, "Cache purge")
        self.assertEqual(self.menu_item.url, reverse("cache_purge"))

    def test_menu_item_shown_for_user_with_permission(self):
        self.request.user = self.user_with_perm
        self.assertTrue(self.menu_item.is_shown(self.request))

    def test_menu_item_hidden_for_user_without_permission(self):
        self.request.user = self.user_without_perm
        self.assertFalse(self.menu_item.is_shown(self.request))


class CachePurgeRegisterPermissionsTest(TestCase):
    def test_register_permissions_returns_purge_cache(self):
        codenames = list(register_permissions().values_list("codename", flat=True))
        self.assertEqual(codenames, ["purge_cache"])


class HasCloudflareBackendTest(TestCase):
    @override_settings(WAGTAILFRONTENDCACHE=WAGTAILFRONTENDCACHE_SETTINGS)
    def test_true_when_cloudflare_backend_configured(self):
        self.assertTrue(has_cloudflare_backend())

    @override_settings(WAGTAILFRONTENDCACHE={})
    def test_false_when_no_backends_configured(self):
        self.assertFalse(has_cloudflare_backend())

    @override_settings(
        WAGTAILFRONTENDCACHE={
            "varnish": {
                "BACKEND": "wagtail.contrib.frontend_cache.backends.HTTPBackend",
                "LOCATION": "http://localhost:8000",
            }
        }
    )
    def test_false_when_only_non_cloudflare_backends_configured(self):
        self.assertFalse(has_cloudflare_backend())
