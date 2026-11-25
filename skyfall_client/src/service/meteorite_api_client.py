import json
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class ApiRequestError(Exception):
    def __init__(self, message: str, status_code: int | None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class MeteoriteApiClient:
    def __init__(
        self, base_url: str = "http://localhost:8000", timeout: float = 5.0
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get_overview(self) -> dict:
        return self._request("GET", "/")

    def list_meteorites(
        self,
        page: int,
        limit: int,
        search: str | None = None,
        fall: str | None = None,
        min_mass: float | None = None,
    ) -> dict:
        params = {
            key: value
            for key, value in (
                ("page", page),
                ("limit", limit),
                ("search", search),
                ("fall", fall),
                ("min_mass", min_mass),
            )
            if value is not None
        }
        return self._request("GET", "/meteorites", params=params)

    def get_meteorite(self, meteorite_id: int) -> dict:
        return self._request("GET", f"/meteorites/{meteorite_id}")

    def create_meteorite(self, payload: dict) -> dict:
        return self._request("POST", "/meteorites", payload=payload)

    def delete_meteorite(self, meteorite_id: int) -> dict:
        return self._request("DELETE", f"/meteorites/{meteorite_id}")

    def _request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        payload: dict | None = None,
    ) -> dict:
        url = f"{self.base_url}{path}"
        if params:
            url = f"{url}?{urlencode(params)}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        request = Request(url, data=data, headers=headers, method=method)

        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read()
        except HTTPError as error:
            body = error.read()
            try:
                response_data = json.loads(body)
                detail = response_data.get(
                    "detail", response_data.get("message", response_data)
                )
                message = (
                    detail
                    if isinstance(detail, str)
                    else json.dumps(detail, ensure_ascii=False)
                )
            except (json.JSONDecodeError, AttributeError):
                message = body.decode("utf-8", errors="replace") or str(error)
            raise ApiRequestError(message, error.code) from error
        except (URLError, TimeoutError, socket.timeout, OSError) as error:
            message = str(getattr(error, "reason", None) or error)
            raise ApiRequestError(message, None) from error

        return json.loads(body)["data"]
