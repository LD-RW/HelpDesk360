from django.urls import path

from desk import identity, knowledge, reporting, views
from desk.workflow import ACTIONS

urlpatterns = [
    path("auth/login", identity.login),
    path("auth/callback", identity.callback),
    path("auth/logout", identity.logout),
    path("api/me", views.me),
    path("api/categories", views.categories),
    path("api/tickets", views.tickets),
    path("api/queues/<int:team>", views.tickets),
    path("api/tickets/<int:pk>", views.detail),
    path("api/attachments/<int:pk>", views.attachment),
]
urlpatterns.append(path("api/inbox", views.inbox))
for action in ACTIONS:
    urlpatterns.append(
        path(f"api/tickets/<int:pk>/{action}", views.update, {"operation": action})
    )


def health(request):
    from django.db import connection
    from django.http import JsonResponse

    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM desk_ticket LIMIT 1")
    return JsonResponse({"status": "ok"})


urlpatterns.extend(
    [
        path("health", health),
        path("api/dashboard", reporting.dashboard),
        path("api/audit", reporting.audit),
        path("api/articles", knowledge.articles),
    ]
)
