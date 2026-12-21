"""Consistent JSON error envelope for CallerIQ REST API responses."""

from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        message = str(detail["detail"])
        errors = {k: v for k, v in detail.items() if k != "detail"}
    else:
        message = "Request could not be processed."
        errors = detail

    response.data = {
        "error": {
            "status_code": response.status_code,
            "message": message,
            "details": errors,
        }
    }
    return response
