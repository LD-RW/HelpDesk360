from django.db.models import Q
from rest_framework import serializers as s
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Article
from .policy import require
from .views import page


class Publication(s.ModelSerializer):
    body = s.CharField(max_length=12000)

    class Meta:
        model = Article
        fields = ("id", "title", "body")


@api_view(["GET", "POST"])
def articles(request):
    if request.method == "POST":
        require(request.user.support)
        form = Publication(data=request.data)
        form.is_valid(raise_exception=True)
        form.save(author=request.user)
        return Response(form.data, status=201)
    query = request.GET.get("q", "").strip()[:140]
    rows = (
        Article.objects.filter(Q(title__icontains=query) | Q(body__icontains=query))
        .select_related("author")
        .order_by("-id")
    )
    return page(
        request,
        rows,
        lambda item: {**Publication(item).data, "author": item.author.name},
    )
