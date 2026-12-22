from django.core.management.base import BaseCommand
from django.db import transaction

from desk.models import Category, Person, Rule, Team
from desk.policy import LEVELS, MATRIX, MINUTES, VERSION, Role

ROUTES = {
    "Networks": "Network|Wi-Fi|VPN|Wired access|DNS|Firewall|Connectivity|Guest network",
    "Applications": "Email|Learning portal|Registration|Licensing|Library|Website|Video calls|Storage",
    "Service Desk": "Password|Laptop|Printing|Classroom|Account|Desktop|Phone|Other",
    "Security": "Security incident|Phishing|Malware|Data exposure|Lost device|Suspicious login",
}


def account(login, role, team=None):
    return Person.objects.get_or_create(
        email=login + "@campus.test",
        defaults={"name": login.replace("-", " ").title(), "role": role, "team": team},
    )[0]


class Command(BaseCommand):
    help = "Install versioned pilot policy and fictional identity allowlist."

    @transaction.atomic
    def handle(self, **options):
        for i, impact in enumerate(LEVELS):
            for j, urgency in enumerate(LEVELS):
                priority = MATRIX[i][j]
                response, resolution = MINUTES[priority]
                Rule.objects.get_or_create(
                    version=VERSION,
                    impact=impact,
                    urgency=urgency,
                    defaults={
                        "priority": priority,
                        "response": response,
                        "resolution": resolution,
                    },
                )
        for i, (name, items) in enumerate(ROUTES.items()):
            team, _ = Team.objects.get_or_create(
                name=name, defaults={"security": name == "Security"}
            )
            for label in items.split("|"):
                Category.objects.get_or_create(name=label, defaults={"team": team})
            for n in range(1, 6):
                account(f"tech-{5 * i + n}", Role.TECH, team)
            account(f"lead-{i + 1}", Role.LEAD, team)
            if team.security:
                account("security-manager", Role.MANAGER, team)
                account("security-approver", Role.APPROVER, team)
        account("manager", Role.MANAGER)
        account("approver", Role.APPROVER)
        account("student", Role.REQUESTER)
        account("staff", Role.REQUESTER)
