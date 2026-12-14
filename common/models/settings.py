from django.core.exceptions import ValidationError
from django.db import models

from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel
from wagtail.blocks import RichTextBlock
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Orderable, Page

from modelcluster.fields import ParentalKey
from modelcluster.models import ClusterableModel

from common.blocks import Heading2
from common.validators import validate_template

from .choices import FILTER_CHOICES


@register_setting(icon="search")
class SearchSettings(BaseSiteSetting):
    data_download_page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        help_text='Page linked to by the "Download the data" link at the bottom of the search filters. If a page is selected here, then the link will redirect to it with the search querystring intact. If this field is blank, the link will be a direct download of the CSV data requested.',
    )

    learn_more_page = models.ForeignKey(
        Page,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text='Page linked to by the "Learn More" link in the Download Dataset dropdown on the incident database page.',
    )

    search_page = models.ForeignKey(
        "incident.IncidentIndexPage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text='Incident index page to use for search and for "Recent incidents" feeds',
        verbose_name="Incident search page",
    )

    panels = [
        FieldPanel("search_page"),
        FieldPanel("data_download_page"),
        FieldPanel("learn_more_page"),
    ]

    class Meta:
        verbose_name = "Incident search"


@register_setting
class FooterSettings(BaseSiteSetting, ClusterableModel):
    body = RichTextField(blank=True, null=True)
    menu = models.ForeignKey(
        "menus.Menu",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    panels = [
        FieldPanel("body"),
        FieldPanel("menu"),
    ]

    class Meta:
        verbose_name = "Site Footer"


@register_setting
class SiteSettings(BaseSiteSetting):
    incident_sidebar_note = StreamField(
        [
            ("heading", Heading2()),
            ("rich_text", RichTextBlock()),
        ],
        default=None,
        blank=True,
        null=True,
        help_text="Note that appears in the sidebar of incident pages, incident index pages, and category pages.",
        use_json_field=True,
    )
    citation_contact_page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text='Page linked by the "Contact Us" link in the footer citation note.',
    )
    newsletter_subscription_page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text='Page linked by the "Sign up to the Newsletter" link in the monthly newsletter pages.',
    )
    donation_page = models.URLField(
        blank=True,
        help_text='Page linked by "Donate" button in newsletter and other pages',
    )
    banner_enabled = models.BooleanField(
        default=False,
        verbose_name="Show banner",
        help_text="Show a dismissible banner at the top of the site.",
    )
    banner_content = RichTextField(
        blank=True,
        null=True,
        help_text="Message shown in the banner.",
        validators=[validate_template],
        editor="num-incident-emphasis-features",
        verbose_name="Banner Content",
    )
    homepage_only = models.BooleanField(
        default=True,
        verbose_name="Homepage Only",
        help_text="Show banner <em>only</em> on homepage (if not set, will show sitewide)",
    )
    banner_dismissal_expiration = models.PositiveIntegerField(
        default=30,
        verbose_name="Dismissal expiration",
        help_text="Number of days after a visitor dismisses the banner before it is shown to them again.",
    )
    incident_footer = RichTextField(
        blank=True,
        null=True,
        default='<p>The <a href="https://pressfreedomtracker.us/">U.S. Press Freedom Tracker</a> catalogues press freedom violations in the United States. Email tips to tips@pressfreedomtracker.us.</p>',
        verbose_name="Incident Footer Call to Action",
    )
    externally_reported_heading = models.CharField(
        max_length=255,
        default="Externally reported",
        verbose_name="External reporting heading",
        help_text="Heading above the external reporting on incidents that rely on it.",
    )
    externally_reported_note = RichTextField(
        blank=True,
        default="<p>Incident coverage from other news sources.</p>",
        verbose_name="External reporting note",
        help_text="Shown above the external reporting on incidents that rely on it.",
    )

    panels = [
        FieldPanel("incident_sidebar_note"),
        FieldPanel("citation_contact_page"),
        FieldPanel("newsletter_subscription_page"),
        FieldPanel("donation_page"),
        FieldPanel("incident_footer"),
        MultiFieldPanel(
            [
                FieldPanel("externally_reported_heading"),
                FieldPanel("externally_reported_note"),
            ],
            "External reporting (incident stubs)",
        ),
        MultiFieldPanel(
            [
                FieldPanel("banner_enabled"),
                FieldPanel("banner_content"),
                FieldPanel("homepage_only"),
                FieldPanel("banner_dismissal_expiration"),
            ],
            "Alert Banner",
        ),
    ]

    class Meta:
        verbose_name = "Site Settings"
        permissions = [
            ("purge_cache", "Can purge the entire Cloudflare cache"),
        ]


@register_setting
class TaxonomySettings(BaseSiteSetting, ClusterableModel):
    panels = [
        InlinePanel(
            "categories",
            label="Incident Categories",
            help_text="The categories listed here will be used for navigation menus throughout the site.",
        ),
    ]

    class Meta:
        verbose_name = "Taxonomy"


@register_setting(icon="plus")
class SocialSharingSEOSettings(BaseSiteSetting):
    default_description = models.TextField(
        blank=True,
        null=True,
        help_text="Default text description for pages that don't have another "
        "logical field for text descirptions",
    )

    default_image = models.ForeignKey(
        "common.CustomImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Default image for pages that don't have another "
        "logical image for social sharing",
    )

    facebook_page_id = models.CharField(
        blank=True,
        null=True,
        max_length=255,
        help_text='Find on your Facebook page by navigating to "About" and '
        "scrolling to the bottom",
    )

    twitter = models.CharField(
        blank=True, null=True, max_length=255, help_text="Your Twitter username"
    )

    panels = [
        FieldPanel("default_description"),
        FieldPanel("default_image"),
        FieldPanel("facebook_page_id"),
        FieldPanel("twitter"),
    ]

    class Meta:
        verbose_name = "Social Sharing/SEO"


@register_setting
class IncidentFilterSettings(BaseSiteSetting, ClusterableModel):
    class Meta:
        verbose_name = "general incident filters"

    panels = [
        InlinePanel(
            "general_incident_filters",
            label="Filters",
            help_text='Selected filters will always be displayed, as part of the "General" filters section',
            min_num=1,
        ),
    ]


class GeneralIncidentFilter(Orderable):
    incident_filter_settings = ParentalKey(
        IncidentFilterSettings, related_name="general_incident_filters"
    )
    incident_filter = models.CharField(
        max_length=255, choices=FILTER_CHOICES, unique=True
    )

    def clean(self):
        from common.models.pages import CategoryIncidentFilter

        try:
            category_incident_filter = CategoryIncidentFilter.objects.get(
                incident_filter=self.incident_filter
            )
        except CategoryIncidentFilter.DoesNotExist:
            pass
        else:
            raise ValidationError(
                {
                    "incident_filter": f'"{self.get_incident_filter_display()}" is already in use by the "{category_incident_filter.category.title}" category',
                }
            )
