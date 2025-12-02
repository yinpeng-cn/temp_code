from starlette.types import ASGIApp, Scope, Receive, Send

class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        async def send_wrapper(message):
            if message.get("type") == "http.response.start":
                path = scope.get("path", "")
                if path.startswith(("/docs", "/redoc", "/openapi.json")):
                   extra = [
                       (b"content-security-policy",
                       b"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"),
                   ]
                else:
                   extra = [
                      (b"content-security-policy", b"default-src 'self'"),
                      ]
                   
                extra += [
                    (b"content-security-policy", b"default-src 'self'"),
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"strict-origin-when-cross-origin"),
                    (b"x-xss-protection", b"0"),
                    (b"strict-transport-security", b"max-age=31536000; includeSubDomains"),
                ]
                message["headers"] = message.get("headers", []) + extra
            await send(message)
        await self.app(scope, receive, send_wrapper)
