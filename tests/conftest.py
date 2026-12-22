from datetime import UTC, datetime

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from desk.models import Category, Person


@pytest.fixture
def people(db):
    call_command("seed")
    return {u.email.split("@")[0]: u for u in Person.objects.select_related("team")}


@pytest.fixture
def payload(people):
    return {
        "category": Category.objects.get(name="Network").id,
        "title": "Lecture hall offline",
        "description": "All laptops lost Wi-Fi.",
        "impact": "High",
        "urgency": "Medium",
    }


@pytest.fixture
def now():
    return datetime(2026, 11, 2, 6, tzinfo=UTC)


@pytest.fixture
def client_as(people):
    def client(login):
        c = APIClient()
        c.force_authenticate(people[login])
        return c

    return client
