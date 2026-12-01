import json


def pagination_status(result: dict) -> str:
    return (
        f"Página {result.get('page', '?')} de "
        f"{result.get('total_pages', '?')} · "
        f"{result.get('limit', '?')} por página · "
        f"{result.get('total', '?')} registros en total"
    )


def table_data_from_result(result) -> tuple[list[str], list[list[str]]]:
    if isinstance(result, dict) and "data" in result:
        result = result["data"]

    if isinstance(result, dict) and isinstance(result.get("items"), list):
        records = result["items"]
        columns = list(dict.fromkeys(
            field for record in records if isinstance(record, dict)
            for field in record
        ))
        return columns, [
            [_display_value(record.get(field)) for field in columns]
            for record in records
            if isinstance(record, dict)
        ]

    if isinstance(result, list):
        columns = list(dict.fromkeys(
            field for record in result if isinstance(record, dict)
            for field in record
        ))
        return columns, [
            [_display_value(record.get(field)) for field in columns]
            for record in result
            if isinstance(record, dict)
        ]

    if isinstance(result, dict) and (
        "id" in result or {"name", "recclass"}.issubset(result)
    ):
        columns = list(result)
        return columns, [[_display_value(result[field]) for field in columns]]

    if isinstance(result, dict):
        return ["Campo", "Valor"], [
            [str(key), _display_value(value)]
            for key, value in result.items()
        ]

    return ["Resultado"], [[_display_value(result)]]


def _display_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)
