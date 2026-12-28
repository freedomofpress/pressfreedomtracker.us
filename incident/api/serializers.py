from django.db import models

from wagtail.rich_text import expand_db_html

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from incident import choices
from incident.models import IncidentPage


class RichTextCharField(serializers.CharField):
    def to_representation(self, value):
        representation = super().to_representation(value)
        return expand_db_html(representation)


@extend_schema_field(OpenApiTypes.STR)
class SummaryField(serializers.RelatedField):
    def to_representation(self, value):
        return value.summary


class ChoiceField(serializers.ChoiceField):
    def to_representation(self, obj):
        if obj == "" and self.allow_blank:
            return obj
        return self._choices[obj]


class FlatStringRelatedField(serializers.ManyRelatedField):
    """Represents relations as a single string of comma separated string
    values.

    """

    def __init__(self, **kwargs):
        kwargs["read_only"] = True
        kwargs["child_relation"] = serializers.StringRelatedField()
        super().__init__(**kwargs)

    def to_representation(self, obj):
        strings = super().to_representation(obj)
        return ", ".join(strings)


class FlatSummaryField(serializers.ManyRelatedField):
    """Represents relations as a single string of comma separated string
    values.

    """

    def __init__(self, **kwargs):
        kwargs["read_only"] = True
        kwargs["child_relation"] = SummaryField(read_only=True)
        super().__init__(**kwargs)

    def to_representation(self, obj):
        strings = super().to_representation(obj)
        return ", ".join(strings)


class FlatListField(serializers.ListField):
    """Comma-separated string representation of a list field."""

    def to_representation(self, obj):
        obj = super().to_representation(obj)
        return ", ".join([str(element) for element in obj])


class EquipmentAmountSerializer(serializers.Serializer):
    quantity = serializers.IntegerField()
    equipment = serializers.StringRelatedField(read_only=True)


class ExternalReportSerializer(serializers.Serializer):
    title = serializers.CharField()
    url = serializers.SerializerMethodField()
    publication = serializers.CharField()
    preview_text = serializers.CharField()

    @extend_schema_field(OpenApiTypes.URI)
    def get_url(self, obj):
        return obj.get_full_url(self.context.get("request"))


class StateSerializer(serializers.Serializer):
    name = serializers.CharField()
    abbreviation = serializers.CharField()


class EquipmentSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class ItemSerializer(serializers.Serializer):
    """Serializer for incident-related items possessing only primary key and title fields."""

    id = serializers.IntegerField()
    title = serializers.CharField()


class MethodologyItemSerializer(serializers.Serializer):
    label = serializers.CharField()
    description = serializers.CharField()


class CategorySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()
    methodology = RichTextCharField()
    plural_name = serializers.CharField()
    slug = serializers.CharField()
    url = serializers.SerializerMethodField()
    methodology_items = MethodologyItemSerializer(many=True)

    @extend_schema_field(OpenApiTypes.URI)
    def get_url(self, obj):
        if self.context.get("request"):
            return obj.get_full_url(self.context["request"])
        else:
            return obj.get_full_url()


class VariableFieldSerializer(serializers.Serializer):
    """A serializer that takes a set of field names its context with
    the key `requested_fields` that controls what fields should be
    returned.

    """

    def __init__(self, *args, **kwargs):
        requested_fields = kwargs.get("context", {}).get("requested_fields", set())

        super().__init__(*args, **kwargs)

        if requested_fields:
            # Drop any fields that are not specified in
            # `requested_fields`.
            existing = set(self.fields)
            for field_name in existing - requested_fields:
                self.fields.pop(field_name)


class IncidentListSerializer(serializers.ListSerializer):
    def to_representation(self, data):
        return list(self.iter_representation(data))

    def iter_representation(self, data):
        # Return a generator version of to_representation that converts
        # incident "body" fields in bulk if the body field is being
        # serialized.
        incidents = data.all() if isinstance(data, models.manager.BaseManager) else data
        if "body" in self.child.fields:
            incidents = self.bulk_convert_bodies(incidents)
        for incident in incidents:
            yield self.child.to_representation(incident)

    def bulk_convert_bodies(self, incidents):
        # Convert incident "body" fields in bulk using the field's
        # bulk_to_python over the entire set of blocks. This ensures that
        # related and ChooserBlock lookups are performed together across
        # all incidents in the set.
        incidents = list(incidents)
        stream_block = IncidentPage._meta.get_field("body").stream_block
        values = stream_block.bulk_to_python([i.body.raw_data for i in incidents])
        for incident, value in zip(incidents, values, strict=True):
            incident.body = value
        return incidents


class BaseIncidentSerializer(VariableFieldSerializer):
    class Meta:
        list_serializer_class = IncidentListSerializer

    title = serializers.CharField()
    url = serializers.SerializerMethodField()
    first_published_at = serializers.DateTimeField()
    last_published_at = serializers.DateTimeField()
    latest_revision_created_at = serializers.DateTimeField()

    date = serializers.DateField()
    exact_date_unknown = serializers.BooleanField()
    externally_reported = serializers.BooleanField()
    city = serializers.CharField()
    longitude = serializers.FloatField()
    latitude = serializers.FloatField()
    body = serializers.SerializerMethodField()
    introduction = serializers.CharField()
    teaser = serializers.CharField()
    teaser_image = serializers.SerializerMethodField()
    primary_video = serializers.URLField()
    image_caption = serializers.CharField()
    arresting_authority = serializers.StringRelatedField()
    arrest_status = serializers.CharField(source="get_arrest_status_display")
    release_date = serializers.DateField()
    detention_date = serializers.DateField()
    unnecessary_use_of_force = serializers.BooleanField()
    case_number = serializers.CharField()
    case_type = serializers.CharField()

    status_of_seized_equipment = serializers.CharField(
        source="get_status_of_seized_equipment_display"
    )
    is_search_warrant_obtained = serializers.BooleanField()
    actor = serializers.CharField(source="get_actor_display")
    border_point = serializers.CharField()
    target_us_citizenship_status = serializers.CharField(
        source="get_target_us_citizenship_status_display"
    )
    denial_of_entry = serializers.BooleanField()
    stopped_previously = serializers.BooleanField()

    did_authorities_ask_for_device_access = serializers.CharField(
        source="get_did_authorities_ask_for_device_access_display"
    )
    did_authorities_ask_about_work = serializers.CharField(
        source="get_did_authorities_ask_about_work_display"
    )
    assailant = serializers.CharField(source="get_assailant_display")
    was_journalist_targeted = serializers.CharField(
        source="get_was_journalist_targeted_display"
    )

    charged_under_espionage_act = serializers.BooleanField()
    subpoena_type = serializers.CharField(source="get_subpoena_type_display")

    name_of_business = serializers.CharField()
    third_party_business = serializers.CharField(
        source="get_third_party_business_display"
    )
    legal_order_venue = serializers.CharField(source="get_legal_order_venue_display")
    status_of_prior_restraint = serializers.CharField(
        source="get_status_of_prior_restraint_display"
    )
    mistakenly_released_materials = serializers.BooleanField()

    @extend_schema_field(OpenApiTypes.URI)
    def get_url(self, obj):
        if self.context.get("request"):
            return obj.get_full_url(self.context["request"])
        else:
            return obj.get_full_url()

    @extend_schema_field(OpenApiTypes.STR)
    def get_body(self, obj):
        return str(obj.body)

    @extend_schema_field(OpenApiTypes.URI)
    def get_teaser_image(self, obj):
        teaser_image = obj.teaser_image
        if teaser_image:
            for rend in teaser_image.renditions.all():
                if rend.filter_spec == "fill-1330x880":
                    return rend.url
            return teaser_image.get_rendition("fill-1330x880").url


class IncidentSerializer(BaseIncidentSerializer):
    external_reports = ExternalReportSerializer(many=True)
    equipment_seized = EquipmentAmountSerializer(many=True, read_only=True)
    equipment_broken = EquipmentAmountSerializer(many=True, read_only=True)
    state = StateSerializer()

    updates = serializers.StringRelatedField(many=True)
    case_statuses = serializers.ListField(
        child=ChoiceField(choices.LegalCaseStatus.choices)
    )
    workers_whose_communications_were_obtained = serializers.StringRelatedField(
        many=True
    )
    target_nationality = serializers.StringRelatedField(many=True)
    targeted_institutions = serializers.StringRelatedField(many=True)
    tags = serializers.StringRelatedField(many=True)
    politicians_or_public_figures_involved = serializers.StringRelatedField(many=True)

    authors = SummaryField(many=True, read_only=True)
    categories = SummaryField(many=True, read_only=True)
    targeted_journalists = SummaryField(many=True, read_only=True)

    subpoena_statuses = serializers.ListField(
        child=ChoiceField(choices.SUBPOENA_STATUS)
    )
    type_of_denial = serializers.ListField(
        child=ChoiceField(choices.TypeOfDenial.choices),
    )

    charges = SummaryField(many=True, read_only=True)
    legal_orders = SummaryField(many=True, read_only=True)
    legal_order_target = serializers.CharField(source="get_legal_order_target_display")


class FlatIncidentSerializer(BaseIncidentSerializer):
    external_reports = FlatStringRelatedField()
    equipment_seized = FlatSummaryField()
    equipment_broken = FlatSummaryField()
    state = serializers.CharField(source="state.abbreviation", default="")

    updates = FlatStringRelatedField()
    case_statuses = FlatListField(child=ChoiceField(choices.LegalCaseStatus.choices))
    workers_whose_communications_were_obtained = FlatStringRelatedField()
    target_nationality = FlatStringRelatedField()
    targeted_institutions = FlatStringRelatedField()
    tags = FlatStringRelatedField()
    politicians_or_public_figures_involved = FlatStringRelatedField()

    authors = FlatSummaryField()
    categories = FlatSummaryField()
    targeted_journalists = FlatSummaryField()

    subpoena_statuses = FlatListField(child=ChoiceField(choices.SUBPOENA_STATUS))
    type_of_denial = FlatListField(child=ChoiceField(choices.TypeOfDenial.choices))

    charges = FlatSummaryField()
    legal_orders = FlatSummaryField()
    legal_order_target = serializers.CharField(source="get_legal_order_target_display")


class ExportIncidentSerializer(FlatIncidentSerializer):
    # These fields are overridden here for consistency with the export format.
    # They differ in export from what the API returns.
    slug = serializers.SerializerMethodField(method_name="get_url")
    case_type = serializers.CharField(source="get_case_type_display")
    state = serializers.StringRelatedField()
    first_published_at = serializers.CharField()
    last_published_at = serializers.CharField()
    latest_revision_created_at = serializers.CharField()
    case_statuses = serializers.CharField()
    subpoena_statuses = serializers.CharField()
    type_of_denial = serializers.CharField()

    # Set the ordering of export fields explicitly
    FIELD_ORDER = [
        "first_published_at",
        "last_published_at",
        "title",
        "slug",
        "latest_revision_created_at",
        "charges",
        "legal_orders",
        "updates",
        "categories",
        "external_reports",
        "equipment_seized",
        "equipment_broken",
        "targeted_journalists",
        "authors",
        "date",
        "exact_date_unknown",
        "city",
        "state",
        "latitude",
        "longitude",
        "externally_reported",
        "body",
        "introduction",
        "teaser",
        "teaser_image",
        "primary_video",
        "image_caption",
        "arrest_status",
        "arresting_authority",
        "release_date",
        "detention_date",
        "unnecessary_use_of_force",
        "case_number",
        "case_statuses",
        "case_type",
        "status_of_seized_equipment",
        "is_search_warrant_obtained",
        "actor",
        "border_point",
        "target_us_citizenship_status",
        "denial_of_entry",
        "stopped_previously",
        "did_authorities_ask_for_device_access",
        "did_authorities_ask_about_work",
        "assailant",
        "was_journalist_targeted",
        "charged_under_espionage_act",
        "subpoena_type",
        "subpoena_statuses",
        "name_of_business",
        "third_party_business",
        "legal_order_target",
        "legal_order_venue",
        "status_of_prior_restraint",
        "mistakenly_released_materials",
        "type_of_denial",
        "targeted_institutions",
        "tags",
        "target_nationality",
        "workers_whose_communications_were_obtained",
        "politicians_or_public_figures_involved",
    ]

    def get_fields(self):
        fields = super().get_fields()
        return {name: fields[name] for name in self.FIELD_ORDER}

    def to_representation(self, instance):
        # Export as the object representation ("None" for None, "True"/"False"
        # for bools
        return {
            name: str(value)
            for name, value in super().to_representation(instance).items()
        }


class CSVIncidentSerializer(VariableFieldSerializer):
    # Ordinary fields directly on IncidentPage/Page
    title = serializers.CharField()
    date = serializers.DateField()
    exact_date_unknown = serializers.BooleanField()
    externally_reported = serializers.BooleanField()
    city = serializers.CharField()
    longitude = serializers.FloatField()
    latitude = serializers.FloatField()
    introduction = serializers.CharField()
    teaser = serializers.CharField()
    primary_video = serializers.URLField()
    image_caption = serializers.CharField()
    release_date = serializers.DateField()
    detention_date = serializers.DateField()
    unnecessary_use_of_force = serializers.BooleanField()
    case_number = serializers.CharField()
    case_type = serializers.CharField()
    is_search_warrant_obtained = serializers.BooleanField()
    border_point = serializers.CharField()
    denial_of_entry = serializers.BooleanField()
    stopped_previously = serializers.BooleanField()
    charged_under_espionage_act = serializers.BooleanField()
    name_of_business = serializers.CharField()
    mistakenly_released_materials = serializers.BooleanField()

    # Choice fields -- data is on IncidentPage but choice text
    # requires an annotation
    status_of_seized_equipment = serializers.CharField(
        source="status_of_seized_equipment_display"
    )
    arrest_status = serializers.CharField(source="arrest_status_display")
    actor = serializers.CharField(source="actor_display")
    target_us_citizenship_status = serializers.CharField(
        source="target_us_citizenship_status_display",
    )
    did_authorities_ask_for_device_access = serializers.CharField(
        source="did_authorities_ask_for_device_access_display",
    )
    did_authorities_ask_about_work = serializers.CharField(
        source="did_authorities_ask_about_work_display",
    )
    assailant = serializers.CharField(source="assailant_display")
    was_journalist_targeted = serializers.CharField(
        source="was_journalist_targeted_display",
    )
    third_party_business = serializers.CharField(
        source="third_party_business_display",
    )
    status_of_prior_restraint = serializers.CharField(
        source="status_of_prior_restraint_display",
    )
    legal_order_venue = serializers.CharField(
        source="legal_order_venue_display",
    )

    # Computed fields requiring an annotation
    arresting_authority = serializers.CharField(source="arresting_authority_title")
    url = serializers.CharField()
    tags = serializers.CharField(source="tag_summary")
    categories = serializers.CharField(source="category_summary")
    state = serializers.CharField(source="state_abbreviation")
    external_reports = serializers.CharField(source="external_report_summary")
    equipment_broken = serializers.CharField(source="equipment_broken_summary")
    equipment_seized = serializers.CharField(source="equipment_seized_summary")
    status_of_charges = serializers.CharField(source="status_of_charges_summary")
