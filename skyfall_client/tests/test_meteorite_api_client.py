import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from src.service.meteorite_api_client import ApiRequestError, MeteoriteApiClient


class ApiHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _respond(self, status_code, body):
        encoded = json.dumps(body).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        self.server.last_path = self.path
        if self.path == "/":
            self._respond(
                200,
                {"status": 200, "data": {"registers_count": 45_716}},
            )
        elif self.path.startswith("/meteorites/404"):
            self._respond(404, {"detail": "Meteorite with ID 404 not found"})
        elif self.path.startswith("/meteorites/422"):
            self._respond(
                422,
                {"detail": [{"loc": ["body", "name"], "msg": "Field required"}]},
            )
        elif self.path.startswith("/meteorites/"):
            self._respond(200, {"status": 200, "data": {"id": 7, "name": "Test"}})
        else:
            self._respond(
                200,
                {
                    "status": 200,
                    "message": "ok",
                    "data": {"items": [{"name": "Test meteorite"}], "page": 2},
                },
            )

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        self.server.last_body = json.loads(self.rfile.read(length))
        self._respond(201, {"status": 201, "data": self.server.last_body})

    def do_DELETE(self):
        self.server.last_path = self.path
        self._respond(
            200,
            {"status": 200, "data": {"id": int(self.path.rsplit("/", 1)[-1])}},
        )


class MeteoriteApiClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), ApiHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.client = MeteoriteApiClient(self.base_url)

    def test_get_overview_returns_response_data(self):
        result = self.client.get_overview()

        self.assertEqual(result, {"registers_count": 45_716})
        self.assertEqual(self.server.last_path, "/")

    def test_list_meteorites_encodes_query_and_returns_data_items(self):
        result = self.client.list_meteorites(
            page=2,
            limit=5,
            search="Campo del Cielo & +",
            fall="Found",
            min_mass=12.5,
        )

        query = parse_qs(urlsplit(self.server.last_path).query)
        self.assertEqual(query["search"], ["Campo del Cielo & +"])
        self.assertEqual(query["page"], ["2"])
        self.assertEqual(query["limit"], ["5"])
        self.assertEqual(query["fall"], ["Found"])
        self.assertEqual(query["min_mass"], ["12.5"])
        self.assertEqual(result, {"items": [{"name": "Test meteorite"}], "page": 2})

    def test_create_meteorite_posts_alias_fields_as_json(self):
        payload = {
            "name": "Test",
            "mass (g)": 12.5,
            "GeoLocation": "(1, 2)",
        }

        result = self.client.create_meteorite(payload)

        self.assertEqual(self.server.last_body, payload)
        self.assertEqual(result, payload)

    def test_get_meteorite_returns_response_data(self):
        result = self.client.get_meteorite(7)

        self.assertEqual(result, {"id": 7, "name": "Test"})
        self.assertEqual(self.server.last_path, "/meteorites/7")

    def test_delete_meteorite_returns_response_data(self):
        result = self.client.delete_meteorite(9)

        self.assertEqual(result, {"id": 9})
        self.assertEqual(self.server.last_path, "/meteorites/9")

    def test_http_errors_include_server_detail_and_status_code(self):
        for meteorite_id, expected_status, expected_message in (
            (404, 404, "Meteorite with ID 404 not found"),
            (422, 422, "Field required"),
        ):
            with self.subTest(status=expected_status):
                with self.assertRaises(ApiRequestError) as raised:
                    self.client.get_meteorite(meteorite_id)

                self.assertEqual(raised.exception.status_code, expected_status)
                self.assertIn(expected_message, raised.exception.message)

    def test_connection_refusal_has_no_http_status(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), ApiHandler) as unused_server:
            unused_server.server_close()
            client = MeteoriteApiClient(
                f"http://127.0.0.1:{unused_server.server_port}", timeout=0.2
            )
            with self.assertRaises(ApiRequestError) as raised:
                client.get_overview()

        self.assertIsNone(raised.exception.status_code)
        self.assertTrue(raised.exception.message)


if __name__ == "__main__":
    unittest.main()
