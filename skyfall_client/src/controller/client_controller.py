from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from src.service.meteorite_analysis import (
    analyze_meteorites,
    create_meteorite_charts,
)
from src.service.meteorite_api_client import ApiRequestError, MeteoriteApiClient
from src.service.meteorite_csv import save_meteorites_csv


class ClientController:
    def __init__(
        self,
        api_client: MeteoriteApiClient,
        show_result: Callable[[dict], None],
        show_analysis: Callable[[dict, tuple], None] | None = None,
        show_status: Callable[[str], None] | None = None,
        schedule: Callable[[Callable], None] | None = None,
        show_home: Callable[[dict], None] | None = None,
    ):
        self._api_client = api_client
        self._show_result = show_result
        self._show_analysis = show_analysis
        self._show_status = show_status
        self._show_home = show_home or show_result
        self._schedule = schedule or (lambda callback: callback())
        self._executor = ThreadPoolExecutor(max_workers=2)
        self._closed = False

    def get_home(self):
        self._run(
            self._api_client.get_home,
            "Consultando la API…",
            on_success=self._show_home,
            on_error=self._show_home,
        )

    def list_meteorites(self, page, limit):
        try:
            page_number = int(page)
            page_limit = int(limit)
        except (TypeError, ValueError):
            self._show_result(
                {"error": "Página y límite deben ser números enteros."}
            )
            return
        if page_number < 1 or not 1 <= page_limit <= 1000:
            self._show_result(
                {"error": "Página debe ser positiva y el límite estar entre 1 y 1000."}
            )
            return

        self._run(
            lambda: self._api_client.list_meteorites(
                page=page_number,
                limit=page_limit,
            ),
            "Consultando meteoritos…",
        )

    def get_meteorite(self, meteorite_id):
        parsed_id = self._parse_id(meteorite_id)
        if parsed_id is None:
            return
        self._run(
            lambda: self._api_client.get_meteorite(parsed_id),
            "Consultando meteorito…",
        )

    def create_meteorite(self, form_values):
        payload = {
            key: form_values.get(key, "").strip()
            for key in ("name", "nametype", "recclass", "fall")
        }
        coordinate_values = {
            key: form_values.get(key, "").strip()
            for key in ("reclat", "reclong")
        }
        if not all(payload.values()):
            self._show_result(
                {"error": "Completa nombre, tipo, clase y caída."}
            )
            return
        if not all(coordinate_values.values()):
            self._show_result(
                {"error": "La latitud y la longitud son obligatorias."}
            )
            return

        for field in ("mass", "year", "reclat", "reclong"):
            value = form_values.get(field, "").strip()
            if value:
                try:
                    payload["mass (g)" if field == "mass" else field] = float(
                        value
                    )
                except ValueError:
                    self._show_result(
                        {"error": f"{field} debe ser un número."}
                    )
                    return

        self._run(
            lambda: self._api_client.create_meteorite(payload),
            "Creando meteorito…",
        )

    def delete_meteorite(self, meteorite_id):
        parsed_id = self._parse_id(meteorite_id)
        if parsed_id is None:
            return
        self._run(
            lambda: self._api_client.delete_meteorite(parsed_id),
            "Eliminando meteorito…",
        )

    def load_analysis(self):
        if self._show_analysis is None:
            self._show_result({"error": "La vista de análisis no está disponible."})
            return

        def create_analysis():
            records = self._api_client.get_all_meteorites()
            summary = analyze_meteorites(records)
            figures = create_meteorite_charts(summary)
            return summary, figures

        self._run(
            create_analysis,
            "Descargando y analizando el catálogo…",
            on_success=lambda result: self._show_analysis(*result),
        )

    def export_all_csv(self, destination: str | Path):
        def export():
            records = self._api_client.get_all_meteorites()
            save_meteorites_csv(records, destination)
            return str(destination)

        self._run(
            export,
            "Descargando el catálogo completo…",
            on_success=lambda path: self._set_status(f"CSV guardado: {path}"),
        )

    def shutdown(self):
        self._closed = True
        self._executor.shutdown(wait=False, cancel_futures=True)

    def _parse_id(self, value):
        try:
            meteorite_id = int(value.strip())
        except (AttributeError, TypeError, ValueError):
            self._show_result({"error": "Introduce un ID numérico válido."})
            return None
        if meteorite_id < 1:
            self._show_result({"error": "El ID debe ser mayor que cero."})
            return None
        return meteorite_id

    def _run(self, operation, status, on_success=None, on_error=None):
        self._set_status(status)
        future = self._executor.submit(operation)
        future.add_done_callback(
            lambda completed: self._complete(completed, on_success, on_error)
        )

    def _complete(self, future: Future, on_success, on_error):
        try:
            result = future.result()
        except (ApiRequestError, OSError, ValueError) as error:
            if self._closed:
                return
            response = {
                "error": getattr(error, "message", str(error)),
                "status_code": getattr(error, "status_code", None),
            }
            callback = on_error or self._show_result
            self._schedule(lambda: callback(response))
            self._set_status("La operación no se pudo completar.")
            return

        if self._closed:
            return
        self._set_status("Listo")
        if on_success is None:
            self._schedule(lambda: self._show_result(result))
        else:
            self._schedule(lambda: on_success(result))

    def _set_status(self, message):
        if not self._closed and self._show_status is not None:
            self._schedule(lambda: self._show_status(message))
