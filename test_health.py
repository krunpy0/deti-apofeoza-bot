import threading
import unittest
from http.client import HTTPConnection

from health import health_server


class HealthTests(unittest.TestCase):
    def test_health_endpoint(self):
        with health_server("127.0.0.1", 0) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            host, port = server.server_address
            connection = HTTPConnection(host, port, timeout=5)
            try:
                for method, path, status, body in (
                    ("GET", "/health", 200, b'{"status":"ok"}'),
                    ("HEAD", "/health?check=1", 200, b""),
                    ("POST", "/health", 405, b""),
                    ("GET", "/", 404, b""),
                ):
                    with self.subTest(method=method, path=path):
                        connection.request(method, path)
                        response = connection.getresponse()
                        self.assertEqual(response.status, status)
                        self.assertEqual(response.read(), body)
                        if status == 200:
                            self.assertEqual(response.getheader("Content-Type"), "application/json")
                            self.assertEqual(response.getheader("Cache-Control"), "no-store")
                        if status == 405:
                            self.assertEqual(response.getheader("Allow"), "GET, HEAD")
            finally:
                connection.close()
                server.shutdown()
                thread.join()
