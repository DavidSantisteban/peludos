"""Semilla de datos de demostracion para PeludOS.

BORRA todos los datos de la base (TRUNCATE ... CASCADE, no toca el
estado de alembic) y carga un mundo limpio y presentable para
presentaciones, con el modelo de roles realista:

- El administrador solo infraestructura (usuarios, roles,
  veterinarias, fichas de gestores).
- Rocio, gestor de Vet Central: opera su clinica desde /gestor
  (agenda de toda la clinica, personal, catalogo, despacho).
- Ana y Elena, profesionales de Vet Central, y Diego de Rincon, con
  ficha y cuenta de login cada uno.
- Cliente demo con 2 mascotas, historial de salud, 4 pedidos en
  distintos estados del ciclo y citas para hoy y para los proximos
  dias (la agenda de Rocio y de Ana arranca con datos).

ACCION DESTRUCTIVA: pide --confirmar para ejecutar; sin la flag solo
imprime lo que haria.

Uso (dentro del contenedor de la API):

    docker compose exec -T -e PYTHONPATH=/app api python scripts/demo_seed.py --confirmar

Cuentas que quedan creadas (contrasenas de demostracion):

    admin.f1@peludos.com   / Admin1234    (administrador)
    gestor.f1@peludos.com  / GestorPass1  (gestor, Vet Central)
    vet.ana@peludos.com    / VetPass123   (profesional, Vet Central)
    vet.elena@peludos.com  / VetPass123   (profesional, Vet Central)
    vet.diego@peludos.com  / VetPass123   (profesional, Clinica Rincon)
    demo@peludos.com       / Cliente123   (cliente)
"""

import argparse
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.inspection import inspect as sa_inspect

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.carrito_compra import CarritoCompra
from app.models.cita_veterinaria import CitaVeterinaria
from app.models.detalle_carrito import DetalleCarrito
from app.models.gestor_veterinaria import GestorVeterinaria
from app.models.mascota import Mascota
from app.models.pedido import Pedido
from app.models.producto import Producto
from app.models.profesional import Profesional
from app.models.recordatorio import Recordatorio
from app.models.resena import Resena
from app.models.usuario import Usuario
from app.models.vacuna import Vacuna
from app.models.veterinaria import Veterinaria

VET1 = "Veterinaria Central"
VET2 = "Clínica Veterinaria Rincón"


def borrar_todo(db) -> None:
    """TRUNCATE de todas las tablas del modelo, respetando FKs.

    alembic_version se excluye para conservar el estado de migraciones.
    """
    inspector = sa_inspect(engine)
    tablas = [
        t
        for t in inspector.get_table_names()
        if t != "alembic_version" and t in Base.metadata.tables
    ]
    if not tablas:
        return
    lista = ", ".join(tablas)
    db.execute(text(f"TRUNCATE TABLE {lista} RESTART IDENTITY CASCADE"))
    db.commit()


def crear_usuario(db, correo: str, nombre: str, contrasena: str, rol: str = "cliente") -> Usuario:
    usuario = Usuario(
        nombre_completo=nombre,
        correo_electronico=correo,
        contrasena_hash=hash_password(contrasena),
    )
    usuario.rol = rol
    db.add(usuario)
    db.flush()
    return usuario


def crear_profesional(
    db, id_veterinaria: int, nombre: str, especialidad: str, registro: str,
    cuenta: Usuario | None = None,
) -> Profesional:
    ficha = Profesional(
        id_veterinaria=id_veterinaria,
        nombre_completo=nombre,
        especialidad=especialidad,
        numero_registro_profesional=registro,
        activo=True,
    )
    if cuenta is not None:
        ficha.id_usuario = cuenta.id_usuario
    db.add(ficha)
    db.flush()
    return ficha


def crear_producto(
    db, id_veterinaria: int, nombre: str, categoria: str, compra: str, venta: str,
    stock: int, descripcion: str = "", unidad: str = "unidad",
) -> Producto:
    producto = Producto(
        id_veterinaria=id_veterinaria,
        nombre_producto=nombre,
        descripcion=descripcion or None,
        categoria=categoria,
        precio_compra=Decimal(compra),
        precio_venta=Decimal(venta),
        stock=stock,
        unidad_medida=unidad,
        activo=True,
    )
    db.add(producto)
    db.flush()
    return producto


def crear_pedido(
    db,
    cliente: Usuario,
    veterinaria: Veterinaria,
    lineas: list[tuple[Producto, int]],
    estado: str,
    fecha: datetime,
) -> Pedido:
    """Pedido cerrado sobre un carrito comprado, con stock descontado."""
    total = Decimal("0.00")
    carrito = CarritoCompra(id_usuario=cliente.id_usuario, estado="comprado")
    db.add(carrito)
    db.flush()
    for producto, cantidad in lineas:
        subtotal = producto.precio_venta * cantidad
        db.add(
            DetalleCarrito(
                id_carrito=carrito.id_carrito,
                id_producto=producto.id_producto,
                cantidad=cantidad,
                precio_unitario=producto.precio_venta,
                subtotal=subtotal,
            )
        )
        producto.stock -= cantidad
        total += subtotal
    pedido = Pedido(
        id_usuario=cliente.id_usuario,
        id_veterinaria=veterinaria.id_veterinaria,
        id_carrito=carrito.id_carrito,
        total=total,
        metodo_pago="tarjeta",
        direccion_entrega="Av. Demo 1234, apto 502",
        notas=None,
        estado_pedido=estado,
        fecha_pedido=fecha,
        fecha_entrega=fecha + timedelta(days=1) if estado == "entregado" else None,
    )
    db.add(pedido)
    db.flush()
    return pedido


def main() -> None:
    parser = argparse.ArgumentParser(description="Carga datos de demostracion.")
    parser.add_argument(
        "--confirmar",
        action="store_true",
        help="Ejecuta de verdad. Sin esta flag solo muestra el plan (dry-run).",
    )
    args = parser.parse_args()

    if not args.confirmar:
        print("DRY-RUN: no se toco nada. Agrega --confirmar para borrar y cargar.")
        return

    db = SessionLocal()
    try:
        borrar_todo(db)

        # ---- cuentas ----
        crear_usuario(db, "admin.f1@peludos.com", "Admin Peludos", "Admin1234", "administrador")
        cuenta_ana = crear_usuario(db, "vet.ana@peludos.com", "Ana Veterinaria", "VetPass123", "profesional")
        cuenta_elena = crear_usuario(db, "vet.elena@peludos.com", "Elena Ruiz", "VetPass123", "profesional")
        cuenta_diego = crear_usuario(db, "vet.diego@peludos.com", "Diego Santoro", "VetPass123", "profesional")
        cliente = crear_usuario(db, "demo@peludos.com", "Cliente Demo", "Cliente123")
        cuenta_gestor = crear_usuario(db, "gestor.f1@peludos.com", "Rocio Encargada", "GestorPass1", "gestor")

        # ---- veterinarias ----
        vet1 = Veterinaria(
            nombre_comercial=VET1,
            direccion="Av. Italia 2381, Montevideo",
            telefono="+598 2700 1111",
            correo_electronico="hola@vetcentral.uy",
            horario_atencion="Lun a Sab 9:00-19:00",
            latitud="-34.8967",
            longitud="-56.1595",
            activo=True,
        )
        vet2 = Veterinaria(
            nombre_comercial=VET2,
            direccion="Bulevar Espana 1450, Montevideo",
            telefono="+598 2700 2222",
            correo_electronico="contacto@rincon.uy",
            horario_atencion="Lun a Vie 9:00-18:00",
            latitud="-34.8941",
            longitud="-56.1412",
            activo=True,
        )
        db.add_all([vet1, vet2])
        db.flush()

        # ---- gestor (encargado de la veterinaria) ----
        rocio = GestorVeterinaria(
            id_veterinaria=vet1.id_veterinaria,
            nombre_completo="Rocio Encargada",
            telefono="+598 2700 1112",
            correo_electronico="gestor.f1@peludos.com",
            activo=True,
        )
        rocio.id_usuario = cuenta_gestor.id_usuario
        db.add(rocio)
        db.flush()

        # ---- profesionales ----
        ana = crear_profesional(db, vet1.id_veterinaria, "Ana Veterinaria", "Medicina General", "MV-2026-111", cuenta_ana)
        elena = crear_profesional(db, vet1.id_veterinaria, "Elena Ruiz", "Cirugia", "MV-2026-222", cuenta_elena)
        diego = crear_profesional(db, vet2.id_veterinaria, "Diego Santoro", "Medicina Felina", "MV-2026-333", cuenta_diego)

        # ---- mascotas ----
        hoy = date.today()
        firulais = Mascota(
            id_usuario=cliente.id_usuario,
            nombre="Firulais",
            especie="perro",
            raza="Mestizo",
            sexo="macho",
            fecha_nacimiento=date(2021, 3, 15),
            peso_kg=Decimal("12.40"),
            color_mascota="Caramelo",
        )
        mishi = Mascota(
            id_usuario=cliente.id_usuario,
            nombre="Mishi",
            especie="gato",
            raza="Siamés",
            sexo="hembra",
            fecha_nacimiento=date(2022, 7, 20),
            peso_kg=Decimal("4.20"),
            color_mascota="Blanco",
        )
        db.add_all([firulais, mishi])
        db.flush()

        # ---- productos ----
        alimento_p = crear_producto(db, vet1.id_veterinaria, "Alimento premium para perros 3kg", "alimento", "18.00", "32.50", 15, "Bajo en grasa, carne como primer ingrediente.", "kg")
        crear_producto(db, vet1.id_veterinaria, "Comida humeda para gatos pack x12", "alimento", "6.20", "8.90", 40)
        collar = crear_producto(db, vet1.id_veterinaria, "Collar antipulgas", "accesorios", "7.00", "12.00", 22)
        antipara = crear_producto(db, vet1.id_veterinaria, "Antiparasitario oral", "medicacion", "9.50", "15.00", 18)
        crear_producto(db, vet1.id_veterinaria, "Juguete mordedor resistente", "juguete", "3.80", "6.50", 30)
        mordedor = crear_producto(db, vet1.id_veterinaria, "Pelota con dispensador de premios", "juguete", "8.00", "14.90", 12, "Se rellena con alimento seco.")
        crear_producto(db, vet2.id_veterinaria, "Alimento premium para gatos 1.5kg", "alimento", "12.00", "21.00", 12, "Receta especial para gatos esterilizados.", "kg")
        crear_producto(db, vet2.id_veterinaria, "Arenero aglomerante 10kg", "accesorios", "5.00", "9.90", 25)
        crear_producto(db, vet2.id_veterinaria, "Rascador con plataforma", "juguete", "22.00", "39.00", 6)

        # ---- pedidos ----
        # El ciclo de despacho en distintos puntos, para que el portal del
        # gestor y del profesional tengan trabajo: pendiente (confirmar),
        # confirmado (procesar), enviado (el cliente confirma recepcion)
        # y entregado (cerrado, con resena).
        hace8 = datetime.now() - timedelta(days=8)
        hace3 = datetime.now() - timedelta(days=3)
        hace2 = datetime.now() - timedelta(days=2)
        hace1 = datetime.now() - timedelta(days=1)
        pedido_entregado = crear_pedido(
            db, cliente, vet1,
            [(alimento_p, 1), (collar, 1)],
            estado="entregado", fecha=hace8,
        )
        pedido_enviado = crear_pedido(
            db, cliente, vet1,
            [(collar, 1)],
            estado="enviado", fecha=hace1,
        )
        pedido_pendiente = crear_pedido(
            db, cliente, vet1,
            [(antipara, 2)],
            estado="pendiente", fecha=hace2,
        )
        pedido_confirmado = crear_pedido(
            db, cliente, vet1,
            [(mordedor, 1)],
            estado="confirmado", fecha=hace3,
        )

        # ---- resena sobre el pedido entregado ----
        db.add(
            Resena(
                id_usuario=cliente.id_usuario,
                id_veterinaria=vet1.id_veterinaria,
                id_pedido=pedido_entregado.id_pedido,
                calificacion=5,
                comentario="Excelente atencion y envio rapidisimo. Firulais aprobo el alimento.",
            )
        )

        # ---- citas ----
        # Agenda de la clinica de Rocio con trabajo real: una cita de hoy
        # (la seccion 'Hoy' del portal arranca poblada) y citas de varios
        # profesionales para reasignar entre el equipo.
        ahora = datetime.now()
        cita_hoy = CitaVeterinaria(
            id_mascota=firulais.id_mascota,
            id_profesional=ana.id_profesional,
            id_veterinaria=vet1.id_veterinaria,
            fecha_cita=ahora + timedelta(hours=2),
            motivo="Control post-vacuna",
            estado="programada",
        )
        db.add(cita_hoy)
        db.add(
            CitaVeterinaria(
                id_mascota=firulais.id_mascota,
                id_profesional=ana.id_profesional,
                id_veterinaria=vet1.id_veterinaria,
                fecha_cita=ahora + timedelta(days=3),
                motivo="Chequeo general",
                estado="programada",
            )
        )
        db.add(
            CitaVeterinaria(
                id_mascota=mishi.id_mascota,
                id_profesional=ana.id_profesional,
                id_veterinaria=vet1.id_veterinaria,
                fecha_cita=ahora - timedelta(days=12),
                motivo="Vacunacion anual",
                estado="completada",
                notas="Aplicada sin reacciones.",
            )
        )
        db.add(
            CitaVeterinaria(
                id_mascota=firulais.id_mascota,
                id_profesional=elena.id_profesional,
                id_veterinaria=vet1.id_veterinaria,
                fecha_cita=ahora + timedelta(days=6),
                motivo="Evaluacion pre-quirurgica",
                estado="programada",
            )
        )
        db.add(
            CitaVeterinaria(
                id_mascota=mishi.id_mascota,
                id_profesional=diego.id_profesional,
                id_veterinaria=vet2.id_veterinaria,
                fecha_cita=ahora + timedelta(days=6),
                motivo="Control de peso y dieta",
                estado="programada",
            )
        )

        # ---- salud ----
        db.add(
            Recordatorio(
                id_mascota=firulais.id_mascota,
                titulo="Desparasitacion interna",
                descripcion="Dosis que quedo pendiente; se repite cada mes.",
                tipo="desparasitacion",
                fecha_programada=ahora - timedelta(days=2),
                frecuencia="mensual",
            )
        )
        db.add(
            Recordatorio(
                id_mascota=firulais.id_mascota,
                titulo="Vacunacion anual",
                descripcion="Refuerzo anual con la veterinaria.",
                tipo="vacuna",
                fecha_programada=ahora + timedelta(days=30),
                frecuencia="anual",
            )
        )
        db.add(
            Vacuna(
                id_mascota=mishi.id_mascota,
                nombre_vacuna="Triple felina",
                fecha_aplicacion=hoy - timedelta(days=12),
                fecha_proxima_dosis=hoy + timedelta(days=353),
                numero_dosis=1,
                veterinario_nombre="Ana Veterinaria",
            )
        )

        db.commit()
        print("Datos de demostracion cargados:")
        print(f"  - {VET1} y {VET2}")
        print("  - 1 gestor de veterinaria (Rocio, Vet Central; su portal /gestor)")
        print("  - 3 profesionales con cuenta de login")
        print(f"  - Cliente demo: {cliente.correo_electronico} (2 mascotas)")
        print("  - 9 productos, 4 pedidos: 1 pendiente (despachar en vivo), 1 confirmado (procesar en vivo), 1 enviado (confirmar recepcion como cliente), 1 entregado con resena")
        print("  - 5 citas: 1 de hoy y 1 proxima en Vet Central (agenda de Rocio y de Ana), 1 completada, 1 proxima en Rincon, 1 de hoy en la agenda de Ana")
        print("  - 2 recordatorios (1 vencido para ver el rojo, 1 proximo), 1 vacuna")
        print()
        print("Cuentas para la demo:")
        print("  admin.f1@peludos.com  / Admin1234")
        print("  gestor.f1@peludos.com / GestorPass1   (portal /gestor)")
        print("  vet.ana@peludos.com   / VetPass123")
        print("  vet.elena@peludos.com / VetPass123")
        print("  vet.diego@peludos.com / VetPass123")
        print("  demo@peludos.com      / Cliente123")
        print(f"\nPendiente para despachar en vivo (Rocio o Ana): pedido #{pedido_pendiente.id_pedido}")
        print(f"Confirmado, para procesar en vivo (Rocio o Ana): pedido #{pedido_confirmado.id_pedido}")
        print(f"Enviado, para confirmar recepcion como cliente: pedido #{pedido_enviado.id_pedido}")
        print(f"Cita de hoy para la agenda de la clinica: #{cita_hoy.id_cita}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
