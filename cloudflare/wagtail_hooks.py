from django.contrib.auth.models import Permission
from django.urls import path

from wagtail import hooks
from wagtail.admin.menu import MenuItem

from cloudflare.views import PURGE_PERMISSION, CachePurgeView


class CachePurgeMenuItem(MenuItem):
    # Placed inside the "Tools" submenu in incident/wagtail_hooks.py
    def is_shown(self, request):
        return request.user.has_perm(PURGE_PERMISSION)


@hooks.register("register_admin_urls")
def register_cache_purge_url():
    return [
        path("cache_purge/", CachePurgeView.as_view(), name="cache_purge"),
    ]


@hooks.register("register_permissions")
def register_permissions():
    return Permission.objects.filter(
        content_type__app_label="common",
        codename="purge_cache",
    )
