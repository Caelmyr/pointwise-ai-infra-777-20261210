from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from axisreceipt.codec import Conflict, Invalid, Missing, decode, obj, stable
from axisreceipt.workbench import PAGES

READ = {
    "/healthz",
    "/routes",
    "/status",
    "/module",
    "/queue",
    "/export",
    "/verify",
    "/compare",
    *(f"/reports/{page}" for page in PAGES),
}
WRITE = {"/ingest", "/evaluate", "/publish"}


def route(desk, method, address, request=None):
    url = urlsplit(address)
    params = parse_qsl(url.query, keep_blank_values=True, max_num_fields=8)
    query = dict(params)
    if len(query) != len(params):
        raise Invalid("duplicate query field")
    path = url.path
    if method == "POST" and path in WRITE:
        obj(query)
        if path == "/ingest":
            obj(request, ("events",))
            if not isinstance(request["events"], list):
                raise Invalid("events must be an array")
            return desk.ingest(request["events"])
        return getattr(desk, path[1:])(request)
    if method != "GET" or path not in READ:
        raise Missing(f"unknown route {path}")
    if path in ("/healthz", "/routes", "/status"):
        obj(query)
        if path == "/healthz":
            return {"service": "ready"}
        if path == "/routes":
            return {"GET": sorted(READ), "POST": sorted(WRITE)}
        return desk.status()
    if path == "/compare":
        obj(query, ("before", "after"))
        return desk.compare(**query)
    name = query.pop("name", None)
    if path == "/module":
        obj(query, ("item",))
        return desk.module(query["item"], name)
    if path == "/queue":
        for key in ("limit", "after"):
            if key in query:
                query[key] = int(query[key])
        return desk.queue(name, query)
    obj(query)
    if path.startswith("/reports/"):
        return desk.report(path.rsplit("/", 1)[1], name)
    return getattr(desk, path[1:])(name)


def serve(desk, host, port):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, status, payload):
            data = (stable(payload) + "\n").encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def call(self):
            try:
                body = None
                if self.command == "POST":
                    size = int(self.headers.get("Content-Length", "0"))
                    if size > 6 * 1024 * 1024:
                        self.reply(413, {"error": "input exceeds 6 MiB"})
                        return
                    if size < 1:
                        raise Invalid("missing request body")
                    body = decode(self.rfile.read(size))
                payload = route(desk, self.command, self.path, body)
            except Missing as error:
                self.reply(404, {"error": str(error)})
            except Conflict as error:
                self.reply(409, {"error": str(error)})
            except ValueError as error:
                self.reply(400, {"error": str(error)})
            else:
                self.reply(200, payload)

        do_GET = call
        do_POST = call

    return ThreadingHTTPServer((host, port), Handler)
