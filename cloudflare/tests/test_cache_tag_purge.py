from unittest.mock import Mock, patch

from django.test import TestCase, override_settings

from requests.exceptions import HTTPError, InvalidURL

from cloudflare.utils import (
    purge_all_from_cache,
    purge_tags_from_cache,
    purge_urls_from_cache,
)


WAGTAILFRONTENDCACHE_SETTINGS = {
    "cloudflare": {
        "BACKEND": "wagtail.contrib.frontend_cache.backends.CloudflareBackend",
        "EMAIL": "CLOUDFLARE_FAKE_EMAIL",
        "TOKEN": "CLOUDFLARE_FAKE_TOKEN",
        "ZONEID": "CLOUDFLARE_FAKE_ZONE",
    }
}


@override_settings(WAGTAILFRONTENDCACHE=WAGTAILFRONTENDCACHE_SETTINGS)
class TestCacheTags(TestCase):
    @patch("cloudflare.utils.requests.delete")
    def test_cache_tag_purge(self, requests_delete):
        """
        Should fire an appropriate looking HTTP request to Cloudflare's
        purge API endpoint
        """
        purge_tags_from_cache(["tag-1", "tag-2"])
        requests_delete.assert_called_with(
            "https://api.cloudflare.com/client/v4/zones/CLOUDFLARE_FAKE_ZONE/purge_cache",
            json={"tags": ["tag-1", "tag-2"]},
            headers={
                "X-Auth-Email": "CLOUDFLARE_FAKE_EMAIL",
                "Content-Type": "application/json",
                "X-Auth-Key": "CLOUDFLARE_FAKE_TOKEN",
            },
            timeout=5,
        )

    @patch("cloudflare.utils.requests.delete")
    def test_cache_purge_all(self, requests_delete):
        """
        Should fire an appropriate looking HTTP request to Cloudflare's
        purge API endpoint
        """
        purge_all_from_cache()
        requests_delete.assert_called_with(
            "https://api.cloudflare.com/client/v4/zones/CLOUDFLARE_FAKE_ZONE/purge_cache",
            json={"purge_everything": True},
            headers={
                "X-Auth-Email": "CLOUDFLARE_FAKE_EMAIL",
                "Content-Type": "application/json",
                "X-Auth-Key": "CLOUDFLARE_FAKE_TOKEN",
            },
            timeout=5,
        )


@override_settings(WAGTAILFRONTENDCACHE=WAGTAILFRONTENDCACHE_SETTINGS)
class TestCacheURLs(TestCase):
    @patch("cloudflare.utils.requests.delete")
    def test_cache_url_purge(self, requests_delete):
        """
        Should fire an appropriate looking HTTP request to Cloudflare's
        purge API endpoint
        """
        purge_urls_from_cache(
            ["http://example.com/path-1/", "http://example.com/path-2/"]
        )
        requests_delete.assert_called_with(
            "https://api.cloudflare.com/client/v4/zones/CLOUDFLARE_FAKE_ZONE/purge_cache",
            json={
                "files": ["http://example.com/path-1/", "http://example.com/path-2/"]
            },
            headers={
                "X-Auth-Email": "CLOUDFLARE_FAKE_EMAIL",
                "Content-Type": "application/json",
                "X-Auth-Key": "CLOUDFLARE_FAKE_TOKEN",
            },
            timeout=5,
        )


@override_settings(WAGTAILFRONTENDCACHE=WAGTAILFRONTENDCACHE_SETTINGS)
@patch("cloudflare.utils.requests.delete")
@patch("cloudflare.utils.logger")
class LoggingTestCase(TestCase):
    def test_log__success(self, logger_mock, delete_mock):
        """
        If Cloudflare's API response OK on purge, info should be logged
        """
        # Mock a successful JSON response
        delete_mock.return_value.json.return_value = {"success": True}
        purge_all_from_cache()
        logger_mock.info.assert_called_once_with(
            "Purged from CloudFlare with data: %s", '{"purge_everything": true}'
        )

    def test_log__http_ok__cf_error(self, logger_mock, delete_mock):
        """
        If Clouflare's API response returns a successful HTTP response, but
        without success in the json, an error should be logged
        """
        # Mock an error JSON response
        delete_mock.return_value.json.return_value = {
            "success": False,
            "errors": [{"message": "Cloudflare doesn't like you 😡"}],
        }
        purge_all_from_cache()
        logger_mock.error.assert_called_once_with(
            "Couldn't purge from Cloudflare with data: %s. Cloudflare errors '%s'",
            '{"purge_everything": true}',
            "Cloudflare doesn't like you 😡",
        )

    def test_log__http_error(self, logger_mock, delete_mock):
        # Mock an HTTP error response
        response_500 = Mock()
        response_500.status_code = 500
        delete_mock.return_value.json.side_effect = ValueError
        delete_mock.return_value.raise_for_status.side_effect = HTTPError(
            "something happened", response=response_500
        )

        purge_all_from_cache()
        logger_mock.error.assert_called_once_with(
            "Couldn't purge from Cloudflare with data: %s. HTTPError: %d %s",
            '{"purge_everything": true}',
            500,
            "something happened",
        )

    def test_log__invalid_url(self, logger_mock, delete_mock):
        # Mock a URL error response
        delete_mock.return_value.json.side_effect = ValueError
        delete_mock.return_value.raise_for_status.side_effect = InvalidURL(
            "something happened",
        )

        purge_all_from_cache()
        logger_mock.error.assert_called_once_with(
            "Couldn't purge from Cloudflare with data: %s. InvalidURL: %s",
            '{"purge_everything": true}',
            "something happened",
        )
