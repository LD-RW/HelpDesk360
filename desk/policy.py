from rest_framework.exceptions import PermissionDenied

from .models import Person, Ticket

Role = Person.Role
State = Ticket.State
LEVELS = ("High", "Medium", "Low")
VERSION = 1
MATRIX = (("P1", "P2", "P3"), ("P2", "P3", "P4"), ("P3", "P4", "P4"))
MINUTES = {"P1": (15, 120), "P2": (60, 480), "P3": (240, 1440), "P4": (480, 2880)}


def require(condition):
    if not condition:
        raise PermissionDenied()


def visible(user):
    rows = Ticket.objects.all()
    if not user.cleared:
        rows = rows.filter(team__security=False)
    if user.role == Role.REQUESTER:
        return rows.filter(requester=user)
    if user.support:
        return rows.filter(team=user.team)
    if user.role == Role.APPROVER:
        return rows.filter(approver=user)
    if user.role == Role.MANAGER:
        return rows
    return rows.none()
