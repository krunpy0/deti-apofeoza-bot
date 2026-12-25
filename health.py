from wsgiref.simple_server import WSGIRequestHandler, make_server


def health(environ, start_response):
    if environ["PATH_INFO"] != "/health":
        start_response("404 Not Found", [])
        return []
    method = environ["REQUEST_METHOD"]
    if method not in ("GET", "HEAD"):
        start_response("405 Method Not Allowed", [("Allow", "GET, HEAD")])
        return []
    start_response("200 OK", [
        ("Content-Type", "application/json"),
        ("Cache-Control", "no-store"),
    ])
    return [] if method == "HEAD" else [b'{"status":"ok"}']


class QuietRequestHandler(WSGIRequestHandler):
    def log_request(self, code="-", size="-"):
        pass


def health_server(host, port):
    return make_server(host, port, health, handler_class=QuietRequestHandler)
