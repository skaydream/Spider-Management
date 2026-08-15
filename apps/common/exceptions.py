from rest_framework.exceptions import ErrorDetail
from rest_framework.views import exception_handler as drf_exception_handler


def _plain(value):
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    if isinstance(value, ErrorDetail):
        return str(value)
    return value


def api_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    request = context["request"]
    code = "not_found" if response.status_code == 404 else "request_failed"
    message = "请求的资源不存在" if response.status_code == 404 else "请求处理失败"
    response.data = {
        "code": code,
        "message": message,
        "details": _plain(response.data),
        "request_id": request.request_id,
    }
    return response

