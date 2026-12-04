# Misión

_Razón de ser de PeludOS. Referencia para decidir si una feature o cambio encaja en el producto._

## Qué construimos

PeludOS es una plataforma web multi-clínica de cuidado de mascotas que conecta a dueños de mascotas con veterinarias y su equipo profesional para agendar citas, llevar control de salud y comprar en el marketplace de cada clínica.

Piezas principales del producto:

1. **Agenda veterinaria y chat por cita:** agendamiento con asignación de profesional, control de estados clínicos, reprogramación/reasignación desde recepción y mensajería directa entre cliente y profesional.
2. **Ficha de salud y recordatorios:** historial de mascotas, vacunas, medicamentos y recordatorios periódicos con línea de tiempo unificada.
3. **Marketplace por veterinaria:** catálogo publicado por cada clínica, carrito de compras, checkout transaccional con descuento de stock, despacho hasta envío y confirmación de recepción + reseña por el cliente.
4. **Portales por rol:** separación estricta entre infraestructura (`administrador`), operación de clínica (`gestor`), consultorio (`profesional`) y dueño de mascota (`cliente`).

## Para quién

- **Cliente:** dueño de mascotas que gestiona sus animales, agenda citas con un profesional específico, recibe/cumple recordatorios y compra productos en las veterinarias registradas.
- **Profesional:** veterinario o especialista que atiende sus citas asignadas, chatea con el cliente de la cita y despacha pedidos de su clínica.
- **Gestor:** encargado o recepción de una veterinaria que administra la agenda completa del equipo, el personal, las cuentas profesionales, el catálogo y los pedidos de su clínica.
- **Administrador:** operador de la plataforma que gestiona usuarios, roles base, veterinarias, gestores y supervisión de pedidos en solo lectura.

## Principios

- **Aislamiento por clínica:** toda operación clínica o de tienda nace y muere dentro del `id_veterinaria` de quien la ejecuta; ningún gestor o profesional puede tocar datos de otra clínica.
- **Integridad en el servidor:** reglas de negocio, máquinas de estado, stock, precios y permisos se validan en FastAPI y PostgreSQL, nunca solo en Angular.
- **Cierre de ciclo en el cliente:** la veterinaria despacha hasta `enviado`; solo el cliente que recibe el pedido confirma `entregado` y puede reseñarlo.
- **Simplicidad y código mínimo:** resolver cada problema con la solución más directa del stack existente, con tests verificables en el mismo commit.

## Qué NO es

- No es una pasarela de pagos con cobro bancario real ni facturación electrónica fiscal.
- No es un carrito multi-clínica en un mismo pedido: cada pedido pertenece a una única veterinaria.
- No es un ERP contable ni un sistema de historia clínica legal certificada para hospitales veterinarios.
- El rol `administrador` no opera clínicas (no gestiona personal, catálogo, agendas ni estados de pedidos).
