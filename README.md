# SkyFall

SkyFall contiene una API para consultar y gestionar meteoritos y un cliente de
escritorio Tkinter. El cliente no importa código de la API: se comunica con ella
mediante peticiones HTTP a `http://127.0.0.1:8000`.

## Requisitos

- Windows
- Python 3.13
- Git

## Descargar el proyecto

Clona el repositorio y entra en su carpeta:

```powershell
git clone https://github.com/Eriquito00/SkyFall.git
Set-Location SkyFall
```

## Arrancar la API

Abre una terminal PowerShell en la carpeta raíz del proyecto:

```powershell
Set-Location skyfall_api
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install "fastapi[standard]>=0.165.0" "numpy>=2.4.6" "pandas>=3.1.1"
.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload
```

Deja esta terminal abierta. La API estará disponible en
`http://127.0.0.1:8000` y su documentación en `http://127.0.0.1:8000/docs`.

## Arrancar el cliente

Abre una segunda terminal PowerShell en la carpeta raíz del proyecto:

```powershell
Set-Location skyfall_client
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

El cliente consulta `GET /` al abrirse. Para usarlo, mantén la API en marcha.

## Uso básico

- En Inicio se muestra la información de la API.
- En las pestañas de meteoritos se pueden listar, buscar, crear y eliminar registros.
- En Análisis se pueden consultar los gráficos y descargar cada uno en PNG.
- En Análisis también se puede descargar el catálogo completo como CSV.
