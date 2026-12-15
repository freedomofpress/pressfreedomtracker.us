from urllib.parse import urljoin

from django.core.exceptions import ValidationError
from django.db import models
from django.template.defaultfilters import filesizeformat

from wagtail import blocks
from wagtail.admin.panels import (
    FieldPanel,
    InlinePanel,
)
from wagtail.documents import get_document_model_string
from wagtail.fields import StreamField
from wagtail.images.blocks import ImageChooserBlock
from wagtail.models import Orderable

from modelcluster.fields import ParentalKey
from modelcluster.models import ClusterableModel
from wagtailautocomplete.edit_handlers import AutocompletePanel

from common.blocks import (
    AlignedCaptionedEmbedBlock,
    BlueskyEmbedBlock,
    InstagramEmbedBlock,
    RichTextBlockQuoteBlock,
    RichTextTemplateBlock,
    TweetEmbedBlock,
)
from common.utils import format_date
from incident import choices
from statistics.blocks import StatisticsBlock


class IncidentCharge(ClusterableModel):
    incident_page = ParentalKey("incident.IncidentPage", related_name="charges")
    charge = ParentalKey("incident.Charge", related_name="incidents")
    date = models.DateField()
    status = models.CharField(
        choices=choices.STATUS_OF_CHARGES,
        max_length=1000,
    )
    notes = models.TextField(default="", blank=True)

    panels = [
        AutocompletePanel("charge"),
        FieldPanel("date"),
        FieldPanel("status"),
        FieldPanel("notes"),
        InlinePanel("updates", label="Updates"),
    ]

    def entries_display(self):
        entries = [(self.date, self.get_status_display())] + [
            (update.date, update.get_status_display()) for update in self.updates.all()
        ]

        return [
            (format_date(date), status)
            for date, status in sorted(entries, key=lambda item: item[0])
        ]

    @property
    def summary(self):
        # Read updates through .all() so a prefetch can serve them
        if update := max(self.updates.all(), key=lambda u: u.date, default=None):
            status = update.get_status_display()
            date = update.date
        else:
            status = self.get_status_display()
            date = self.date

        return f"{self.charge.title} ({status} as of {date})"


class ChargeUpdate(models.Model):
    incident_charge = ParentalKey(
        IncidentCharge,
        related_name="updates",
        on_delete=models.CASCADE,
    )
    date = models.DateField()
    status = models.CharField(
        choices=choices.STATUS_OF_CHARGES,
        max_length=1000,
    )
    notes = models.TextField(default="", blank=True)
    panels = [
        FieldPanel("date"),
        FieldPanel("status"),
        FieldPanel("notes"),
    ]


class LegalOrder(ClusterableModel):
    class Meta:
        ordering = ["pk"]

    incident_page = ParentalKey(
        "incident.IncidentPage",
        related_name="legal_orders",
    )

    order_type = models.CharField(
        max_length=1000, choices=choices.LegalOrderType.choices
    )

    information_requested = models.CharField(
        blank=True,
        max_length=1000,
        choices=choices.InformationRequested.choices,
    )

    status = models.CharField(max_length=1000, choices=choices.LegalOrderStatus.choices)
    date = models.DateField()

    panels = [
        FieldPanel("order_type"),
        FieldPanel("information_requested"),
        FieldPanel("status"),
        FieldPanel("date"),
        InlinePanel("updates", label="Updates"),
    ]

    def entries_display(self):
        update_entries = [
            (
                format_date(update.date) if update.date else "Unknown date",
                update.get_status_display(),
            )
            for update in self.updates.all()
        ]
        entries = [(format_date(self.date), self.get_status_display())] + update_entries
        return entries

    @property
    def summary(self):
        """Summary of a legal order, used in the CSV export feature."""
        date_text_template = " as of {date}"
        # Read updates through .all() so a prefetch can serve them
        if update := next(reversed(list(self.updates.all())), None):
            status = update.get_status_display()
            date_text = (
                date_text_template.format(date=update.date) if update.date else ""
            )
        else:
            status = self.get_status_display()
            date_text = date_text_template.format(date=self.date)
        info = self.get_information_requested_display()
        order_type = self.get_order_type_display().capitalize()

        parts = [order_type]
        if self.information_requested:
            parts.append(f"for {info}")
        parts.append(f"({status}{date_text})")
        return " ".join(parts)


class LegalOrderUpdate(Orderable):
    legal_order = ParentalKey(
        LegalOrder,
        related_name="updates",
        on_delete=models.CASCADE,
    )
    date = models.DateField(blank=True, null=True)
    status = models.CharField(
        max_length=1000,
        choices=choices.LegalOrderStatus.choices,
    )

    panels = [FieldPanel("date"), FieldPanel("status")]


class IncidentPageUpdates(models.Model):
    page = ParentalKey("incident.IncidentPage", related_name="updates")
    title = models.CharField(max_length=255)
    date = models.DateTimeField()
    body = StreamField(
        [
            ("rich_text", RichTextTemplateBlock(icon="doc-full", label="Rich Text")),
            ("image", ImageChooserBlock()),
            ("raw_html", blocks.RawHTMLBlock()),
            ("tweet", TweetEmbedBlock(group="Social Media")),
            ("instagram", InstagramEmbedBlock(group="Social Media")),
            ("bluesky", BlueskyEmbedBlock(group="Social Media")),
            ("blockquote", RichTextBlockQuoteBlock()),
            ("video", AlignedCaptionedEmbedBlock()),
            ("statistics", StatisticsBlock()),
        ],
        use_json_field=True,
    )

    panels = [
        FieldPanel("title"),
        FieldPanel("date"),
        FieldPanel("body"),
    ]

    def __str__(self):
        return f"({self.date}) {self.title}"

    class Meta:
        indexes = [
            models.Index(fields=["page", "-date"]),
        ]


class IncidentCategorization(Orderable):
    incident_page = ParentalKey("incident.IncidentPage", related_name="categories")
    category = models.ForeignKey(
        "common.CategoryPage", on_delete=models.CASCADE, related_name="incidents"
    )

    @property
    def summary(self):
        return self.category.title

    def __str__(self):
        return f'"{self.incident_page}" in category "{self.category}"'


class ExternalReport(Orderable):
    page = ParentalKey("incident.IncidentPage", related_name="external_reports")
    title = models.CharField(max_length=255)
    publication = models.CharField(
        max_length=255,
        blank=True,
    )
    url = models.URLField(max_length=1024, blank=True, verbose_name="URL")
    document = models.ForeignKey(
        get_document_model_string(),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    image = models.ForeignKey(
        "common.CustomImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Automatically populated by the URL's OpenGraph image on first save if blank.",
    )
    preview_text = models.TextField(
        blank=True,
        help_text="A short excerpt or summary shown under the title.",
    )

    panels = [
        FieldPanel("title"),
        FieldPanel("publication"),
        FieldPanel("preview_text"),
        FieldPanel("url"),
        FieldPanel("document"),
        FieldPanel("image"),
    ]

    def clean(self):
        super().clean()
        if self.url and self.document_id:
            raise ValidationError("Use either a URL or a document, not both.")
        if not self.url and not self.document_id:
            raise ValidationError("Add a URL or a document.")

    @property
    def href(self):
        if self.document:
            return self.document.url
        return self.url

    @property
    def file_details(self):
        if not self.document:
            return ""
        size = filesizeformat(self.document.get_file_size())
        return f"{self.document.file_extension.upper()} ({size})"

    def get_full_url(self, request=None):
        if self.document:
            return urljoin(self.page.get_full_url(request), self.document.url)
        return self.url

    def __str__(self):
        value = self.title
        if full_url := self.get_full_url():
            value += f" ({full_url})"
        if self.publication:
            value += f" via {self.publication}"
        return value


class EquipmentSeized(Orderable):
    incident = ParentalKey(
        "incident.IncidentPage",
        related_name="equipment_seized",
    )
    equipment = ParentalKey(
        "incident.Equipment",
        verbose_name="Equipment",
    )
    quantity = models.PositiveSmallIntegerField(default=1)
    _autocomplete_model = "incident.Equipment"

    panels = [
        AutocompletePanel("equipment", target_model="incident.Equipment"),
        FieldPanel("quantity"),
    ]

    class Meta(Orderable.Meta):
        verbose_name = "Equipment searched or seized"

    @property
    def summary(self):
        return f"{self.equipment}: count of {self.quantity}"


class EquipmentBroken(Orderable):
    incident = ParentalKey(
        "incident.IncidentPage",
        related_name="equipment_broken",
    )
    equipment = ParentalKey(
        "incident.Equipment",
        verbose_name="Equipment",
    )
    quantity = models.PositiveSmallIntegerField(default=1)
    _autocomplete_model = "incident.Equipment"

    panels = [
        AutocompletePanel("equipment", target_model="incident.Equipment"),
        FieldPanel("quantity"),
    ]

    class Meta(Orderable.Meta):
        verbose_name = "Equipment broken"

    @property
    def summary(self):
        return f"{self.equipment}: count of {self.quantity}"
