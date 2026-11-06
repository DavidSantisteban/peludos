from fastapi import FastAPI
from app.routers import (
    auth,
    citas_veterinarias,
    carritos,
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
app.include_router(usuarios.router)
app.include_router(mascotas.router)
app.include_router(veterinarias.router)
app.include_router(profesionales.router)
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