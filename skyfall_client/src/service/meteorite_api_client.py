import json

import requests


class ApiRequestError(Exception):
    def __init__(self, message: str, status_code: int | None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class MeteoriteApiClient:
    def __init__(
        self, base_url: str = "http://127.0.0.1:8000", timeout: float = 2.0
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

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

    def get_home(self) -> dict:
        return self._request("GET", "/", include_envelope=True)

    def get_meteorite(self, meteorite_id: int) -> dict:
        return self._request("GET", f"/meteorites/{meteorite_id}")

    def create_meteorite(self, payload: dict) -> dict:
        return self._request("POST", "/meteorites", payload=payload)

    def delete_meteorite(self, meteorite_id: int) -> dict:
        return self._request("DELETE", f"/meteorites/{meteorite_id}")

    def get_all_meteorites(self, limit: int = 1000) -> list[dict]:
        meteorites = []
        page = 1

        while True:
            result = self.list_meteorites(page=page, limit=limit)
            items = result.get("items")
            total_pages = result.get("total_pages")
            if (
                not isinstance(items, list)
                or not isinstance(total_pages, int)
                or total_pages < 0
            ):
                raise ApiRequestError(
                    "La API devolvió una paginación inesperada.", None
                )
            meteorites.extend(items)
            if page >= total_pages:
                return meteorites
            page += 1

    def _request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        payload: dict | None = None,
        include_envelope: bool = False,
    ) -> dict:
        url = f"{self.base_url}{path}"
        try:
            response = requests.request(
                method,
                url,
                params=params,
                json=payload,
                timeout=self.timeout,
            )
        except requests.RequestException as error:
            message = str(error)
            raise ApiRequestError(message, None) from error

        try:
            response_data = response.json()
        except requests.exceptions.JSONDecodeError as error:
            message = getattr(response, "text", "") or (
                "La API devolvió una respuesta inesperada."
            )
            raise ApiRequestError(message, response.status_code) from error

        if not response.ok:
            detail = (
                response_data.get(
                    "detail", response_data.get("message", response_data)
                )
                if isinstance(response_data, dict)
                else response_data
            )
            message = (
                detail
                if isinstance(detail, str)
                else json.dumps(detail, ensure_ascii=False)
            )
            raise ApiRequestError(message, response.status_code)

        if not isinstance(response_data, dict) or "data" not in response_data:
            raise ApiRequestError(
                "La API devolvió una respuesta inesperada.",
                response.status_code,
            )
        return response_data if include_envelope else response_data["data"]
