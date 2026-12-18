from dataclasses import dataclass
from urllib.parse import quote

from django import template


register = template.Library()


@dataclass(frozen=True)
class ShareOption:
    key: str
    label: str
    icon: str
    aria_label: str
    analytics_action: str | None = None
    kind: str = "link"
    icon_only_when_pinned: bool = False

    @property
    def js_only(self):
        return self.kind != "link"


SHARE_OPTIONS = (
    ShareOption(
        key="copy",
        label="Copy link",
        icon="content-copy",
        aria_label="Copy link to clipboard",
        analytics_action="Share: Copy URL",
        kind="copy",
    ),
    ShareOption(
        key="email",
        label="Email",
        icon="email",
        aria_label="Share via email",
        analytics_action="Share: Email",
    ),
    ShareOption(
        key="bluesky",
        label="Bluesky",
        icon="bluesky",
        aria_label="Share on Bluesky",
        analytics_action="Share: Bluesky",
        icon_only_when_pinned=True,
    ),
    ShareOption(
        key="twitter",
        label="X/Twitter",
        icon="twitter-x",
        aria_label="Share on X/Twitter",
        analytics_action="Share: X/Twitter",
    ),
    ShareOption(
        key="whatsapp",
        label="WhatsApp",
        icon="whatsapp",
        aria_label="Share on WhatsApp",
        analytics_action="Share: WhatsApp",
    ),
    ShareOption(
        key="telegram",
        label="Telegram",
        icon="telegram",
        aria_label="Share on Telegram",
        analytics_action="Share: Telegram",
    ),
    ShareOption(
        key="reddit",
        label="Reddit",
        icon="reddit",
        aria_label="Share on Reddit",
        analytics_action="Share: Reddit",
    ),
    ShareOption(
        key="mastodon",
        label="Mastodon",
        icon="mastodon",
        aria_label="Share on Mastodon",
        analytics_action="Share: Mastodon",
        kind="mastodon",
    ),
    ShareOption(
        key="linkedin",
        label="LinkedIn",
        icon="linkedin",
        aria_label="Share on LinkedIn",
        analytics_action="Share: LinkedIn",
    ),
    ShareOption(
        key="facebook",
        label="Facebook",
        icon="facebook",
        aria_label="Share on Facebook",
        analytics_action="Share: Facebook",
    ),
    ShareOption(
        key="print",
        label="Print",
        icon="print",
        aria_label="Print this page",
        analytics_action="Share: Print",
        kind="print",
    ),
    ShareOption(
        key="native",
        label="More options",
        icon="share",
        aria_label="More sharing options",
        kind="native",
    ),
)

SHARE_OPTIONS_BY_KEY = {option.key: option for option in SHARE_OPTIONS}


def _parse_option_keys(keys):
    parsed = [key.strip() for key in keys.split(",") if key.strip()]
    unknown = set(parsed) - SHARE_OPTIONS_BY_KEY.keys()
    if unknown:
        raise ValueError(f"Unknown share option keys: {', '.join(sorted(unknown))}")
    return parsed


@register.simple_tag
def share_options(pinned="", exclude=""):
    """Split the share options into pinned buttons and dropdown menu items."""

    pinned_keys = _parse_option_keys(pinned)
    excluded_keys = _parse_option_keys(exclude)

    return {
        "pinned": [SHARE_OPTIONS_BY_KEY[key] for key in pinned_keys],
        "menu": [
            option
            for option in SHARE_OPTIONS
            if option.key not in pinned_keys and option.key not in excluded_keys
        ],
    }


@register.simple_tag
def share_intent(platform, title, url):
    """Generate platform-specific share intent text or URL."""

    if platform == "email":
        subject = f"U.S. Press Freedom Tracker: {title}"
        body = f"{url}\n\nShared from the U.S. Press Freedom Tracker\nhttps://pressfreedomtracker.us"
        return f"mailto:?subject={quote(subject)}&body={quote(body)}"

    elif platform == "bluesky":
        # TODO: Move the "Follow .." text after the title and use newlines for separation once
        # upstream issue https://github.com/bluesky-social/social-app/issues/6465 is resolved.

        intent_text = f"{title} {url} ➡️ Follow @pressfreedomtracker.us for more."
        return f"https://bsky.app/intent/compose?text={quote(intent_text)}"

    elif platform == "twitter":
        intent_text = f"{title}\n\n➡️ Follow @uspresstracker for more.\n\n"
        return f"https://x.com/intent/post?url={quote(url)}&text={quote(intent_text)}"

    elif platform == "whatsapp":
        intent_text = f"{title} {url}"
        return f"https://wa.me/?text={quote(intent_text)}"

    elif platform == "telegram":
        return f"https://t.me/share/url?url={quote(url)}&text={quote(title)}"

    elif platform == "reddit":
        intent_text = f"{title} • U.S. Press Freedom Tracker"
        return f"https://reddit.com/submit?url={quote(url)}&title={quote(intent_text)}"

    elif platform == "mastodon":
        intent_text = f"{title}\n\n{url}"
        return quote(intent_text)

    elif platform == "linkedin":
        # /share-offsite only accepts a url.
        return f"https://www.linkedin.com/sharing/share-offsite/?url={quote(url)}"

    elif platform == "facebook":
        # /sharer.php only accepts a url.
        return f"https://www.facebook.com/sharer/sharer.php?u={quote(url)}"

    return ""
