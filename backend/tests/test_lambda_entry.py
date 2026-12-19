"""The Lambda entry point must understand the event shape a Function URL sends."""

from app.main import handler


def test_function_url_event_reaches_the_api():
    event = {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": "/health",
        "rawQueryString": "",
        "headers": {"host": "abc.lambda-url.ap-southeast-2.on.aws"},
        "requestContext": {
            "http": {
                "method": "GET",
                "path": "/health",
                "protocol": "HTTP/1.1",
                "sourceIp": "1.2.3.4",
                "userAgent": "test",
            },
            "stage": "$default",
        },
        "isBase64Encoded": False,
    }
    response = handler(event, None)
    assert response["statusCode"] == 200 and response["body"] == '{"status":"ok"}'
