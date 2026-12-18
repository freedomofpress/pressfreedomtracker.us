from dataclasses import replace
from unittest.mock import patch

from django.template.loader import render_to_string
from django.test import TestCase

from common.templatetags.share_tags import (
    SHARE_OPTIONS_BY_KEY,
    share_intent,
    share_options,
)


class ShareOptionsTestCase(TestCase):
    def keys(self, options):
        return [option.key for option in options]

    def test_pinned_options_are_moved_out_of_the_menu_in_the_given_order(self):
        options = share_options(pinned="bluesky, copy")

        self.assertEqual(self.keys(options["pinned"]), ["bluesky", "copy"])
        self.assertNotIn("bluesky", self.keys(options["menu"]))
        self.assertNotIn("copy", self.keys(options["menu"]))

    def test_excluded_options_are_left_out_of_the_menu(self):
        options = share_options(exclude="print")

        self.assertNotIn("print", self.keys(options["menu"]))

    def test_unknown_keys_raise(self):
        with self.assertRaisesMessage(ValueError, "blusky"):
            share_options(pinned="copy,blusky")


class ShareIntentTestCase(TestCase):
    def test_facebook_shares_the_url(self):
        self.assertEqual(
            share_intent("facebook", "Title", "https://pressfreedomtracker.us/x/"),
            "https://www.facebook.com/sharer/sharer.php?u=https%3A//pressfreedomtracker.us/x/",
        )

    def test_email_credits_the_tracker(self):
        self.assertEqual(
            share_intent("email", "Title", "https://pressfreedomtracker.us/x/"),
            "mailto:?subject=U.S.%20Press%20Freedom%20Tracker%3A%20Title"
            "&body=https%3A//pressfreedomtracker.us/x/%0A%0AShared%20from%20the%20U.S.%20Press%20Freedom%20Tracker%0Ahttps%3A//pressfreedomtracker.us",
        )

    def test_unknown_platform_returns_empty_string(self):
        self.assertEqual(
            share_intent("myspace", "Title", "https://pressfreedomtracker.us/x/"), ""
        )


class ShareDropdownTemplateTestCase(TestCase):
    def render(self, **context):
        return render_to_string(
            "common/_share_dropdown.html",
            {
                "share_title": "Title",
                "share_url": "https://pressfreedomtracker.us/x/",
                "unique_name": "test",
                **context,
            },
        )

    def test_share_intents_are_not_html_escaped(self):
        html = self.render(share_title="Q&A")

        self.assertIn("text=Q%26A", html)

    def test_pinned_option_renders_once_before_the_toggle(self):
        html = self.render(pinned="bluesky")

        self.assertEqual(html.count('aria-label="Share on Bluesky"'), 1)
        self.assertLess(
            html.index('aria-label="Share on Bluesky"'),
            html.index("share-button-toggle"),
        )

    def test_icon_only_link_hides_its_label_when_pinned(self):
        html = self.render(pinned="bluesky")
        pinned = html.split("share-button-toggle", 1)[0]

        self.assertIn("share-button--icon-only", pinned)
        self.assertIn('<span class="text sr-only">Bluesky</span>', pinned)

    def test_icon_only_button_hides_its_label_when_pinned(self):
        icon_only_copy = replace(
            SHARE_OPTIONS_BY_KEY["copy"], icon_only_when_pinned=True
        )
        with patch.dict(SHARE_OPTIONS_BY_KEY, {"copy": icon_only_copy}):
            html = self.render(pinned="copy")

        self.assertIn("share-button--icon-only js-share-copy", html)
        self.assertIn('<span class="text sr-only">Copy link</span>', html)

    def test_icon_only_option_keeps_its_label_in_the_menu(self):
        html = self.render()

        self.assertIn('<span class="text">Bluesky</span>', html)
        self.assertNotIn("share-button--icon-only", html)
        self.assertNotIn("text sr-only", html)

    def test_options_are_wrapped_in_an_analytics_tracker(self):
        html = self.render()

        self.assertIn(
            '<analytics-event-tracker category="Social Share" action="Share: Bluesky" '
            'name="https://pressfreedomtracker.us/x/" value="1">',
            html,
        )
