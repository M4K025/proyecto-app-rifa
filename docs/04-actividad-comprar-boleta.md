# 04 — Actividad Comprar Boleta (flujo real)

```mermaid
flowchart TD
  A1[FRONTEND: seleccionar números y enviar POST /api/compras] --> A2[API: validar DTO y delegar]
  A2 --> A3[BACK: verificar usuario, duplicados y estado de cada boleto]
  A3 --> D1{¿Disponible o apartado por el mismo usuario?}
  D1 -- No --> E1[409 Conflicto / 400 Validación] --> F1((Fin))
  D1 -- Sí --> A4[Reservar boletos DISPONIBLE → APARTADO]
  A4 --> A5[Crear Compra PENDIENTE + Pago PENDIENTE]
  A5 --> D2{¿auto_aprobar?}
  D2 -- No --> A6[Dejar pago PENDIENTE para el organizador] --> F2((Fin))
  D2 -- Sí --> A7[Aprobar pago: APARTADO/PAGADO → VENDIDO]
  A7 --> A8[Abonar Rifa y MetaRecaudacion]
  A8 --> A9[Emitir Comprobante QR]
  A9 --> ORM[ORM: COMMIT atómico de todas las escrituras] --> F3((Fin))
```

Correspondencia con el código:

- Orquestación: `back/servicios/servicio_compra.py::comprar`.
- Transición de pago: `confirmar_pago` (PENDIENTE → APROBADO).
- Reversión: `cancelar` rechaza el pago, devuelve boletos a DISPONIBLE y
  descuenta `monto_recaudado` y `monto_actual` de la meta.
- Si cualquier paso falla, `Database.transaccion()` hace `ROLLBACK`: nunca
  queda un boleto apartado sin compra o un pago aprobado sin comprobante.
- El envío de correo está simulado (`Comprobante.enviar_por_correo`); en
  producción se sustituye por SMTP o un proveedor de correo.
