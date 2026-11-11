from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import (
    auth,
    citas_veterinarias,
    carritos,
    gestores_veterinaria,
    medicamentos,
    mascotas,
    mensajes,
    profesionales,
    productos,
    pedidos,
    recordatorios,
    resenas,
    usuarios,
    vacunas,
    veterinarias,
)

app = FastAPI(
    title="PeludOS API",
    description="API para la plataforma de cuidado de mascotas",
    version="0.1.0",
)

app.include_router(auth.router)

# CORS: los origenes de BACKEND_CORS_ORIGINS (settings) pueden llamar a la API.
# allow_credentials porque el frontend envia Authorization: Bearer en cada
# request. allow_methods/headers en "*" es seguro cuando los origenes son
# una lista explicita.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(usuarios.router)
app.include_router(mascotas.router)
app.include_router(veterinarias.router)
app.include_router(profesionales.router)
app.include_router(gestores_veterinaria.router)
app.include_router(citas_veterinarias.router)
app.include_router(carritos.router)
app.include_router(medicamentos.router)
app.include_router(recordatorios.router)
app.include_router(vacunas.router)
app.include_router(productos.router)
app.include_router(pedidos.router)
app.include_router(resenas.router)
app.include_router(mensajes.router)

@app.get("/health", tags=["Salud"])
def health_check():
    """
    Endpoint simple para verificar que la API está corriendo
    y respondiendo correctamente.
    """
    return {"status": "ok", "app": "PeludOS API"}