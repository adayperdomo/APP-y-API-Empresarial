# main.py
# Punto de entrada de la aplicación.
# Licorería & Tabaco Aday - Sistema de gestión de pedidos

from fastapi import FastAPI
from api import router
from db import init_db, seed_data

# Se crea la aplicación FastAPI
app = FastAPI(
    title="Licorería & Tabaco Aday - API",
    description="Sistema de gestión de productos y pedidos para Licorería & Tabaco Aday",
    version="1.0.0"
)

# Este evento se ejecuta UNA SOLA VEZ cuando arranca la API
@app.on_event("startup")
def startup():
    # Crear las tablas de la base de datos si no existen
    init_db()
    # Insertar datos de ejemplo (solo si la BD está vacía)
    seed_data()

# Se registran todas las rutas (endpoints) definidas en api.py
app.include_router(router)

# Para ejecutar:
# uvicorn main:app --reload