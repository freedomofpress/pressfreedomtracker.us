from django import template
from django.template.loader import render_to_string


register = template.Library()


@register.simple_tag()
def icon(icon_name, width=16, height=16, class_=None, aria_hidden="true"):
    template_path = f"icons/{icon_name}.svg"
    context = {
        "width": width,
        "height": height,
        "class": class_ if class_ is not None else "",
        "aria_hidden": aria_hidden,
    }
    return render_to_string(template_path, context)
