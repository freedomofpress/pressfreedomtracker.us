from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views import View

from cloudflare.utils import has_cloudflare_backend, purge_all_from_cache


PURGE_PERMISSION = "common.purge_cache"


class CachePurgeView(View):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm(PURGE_PERMISSION):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        return render(
            request,
            "cloudflare/cache_purge.html",
            {"has_cloudflare_settings": has_cloudflare_backend()},
        )

    def post(self, request, *args, **kwargs):
        if not has_cloudflare_backend():
            messages.error(request, "Cloudflare is not configured, nothing was purged.")
            return redirect(request.path)

        purge_all_from_cache()
        messages.success(request, "Requested a purge of the entire Cloudflare cache.")
        return redirect(request.path)
