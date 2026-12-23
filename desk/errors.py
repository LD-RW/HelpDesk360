from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class Conflict(APIException):
    status_code = 409
    default_detail = "Ticket changed or action unavailable. Refresh and try again."


def errors(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {"error": response.data}
    return response
