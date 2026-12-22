from django.urls import path

from desk import identity, views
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
