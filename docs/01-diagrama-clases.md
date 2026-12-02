# 01 — Diagrama de clases (dominio)

Unifica las hojas de cuaderno + `ComprarBoleta.xmi`. Nombres consistentes,
estados como `enum`, y separación de responsabilidades.

```mermaid
classDiagram
  class Usuario {
    -int id
    -str nombre
    -str correo
    -str telefono
    -str documento
    -RolUsuario rol
    -str contrasena_hash
    -bool activo
    +registrar(contrasena) void
    +verificar_contrasena() bool
    +actualizar(cambios) void
  }

  class Rifa {
    -int id
    -str titulo
    -str descripcion
    -float objetivo
    -float monto_recaudado
    -date fecha_inicio
    -date fecha_fin
    -EstadoRifa estado
    -str premio_nombre
    -bool premio_usado
    +crear() void
    +abonar(valor) void
    +reembolsar(valor) void
    +verificar_meta() bool
    +finalizar() void
  }

  class Boleto {
    -int id
    -int numero
    -float precio
    -int rifa_id
    -EstadoBoleto estado
    -datetime fecha_apartado
    -int comprador_id
    -int vendedor_id
    +reservar(comprador_id) void
    +marcar_pagado() void
    +marcar_vendido() void
    +liberar() void
  }

  class Compra {
    -int id
    -int usuario_id
    -list~Boleto~ boletos
    -MetodoPago metodo_pago
    -EstadoCompra estado
    -datetime fecha
    -float total_pagado
    +calcular_total() float
    +confirmar() void
    +anular() void
  }

  class Pago {
    -int id
    -int compra_id
    -float monto
    -str referencia
    -EstadoPago estado
    -datetime fecha
    +aprobar() void
    +rechazar() void
  }

  class Sorteo {
    -int id
    -int rifa_id
    -datetime fecha_sorteo
    -int ganador_boleto_id
    -EstadoSorteo estado
    -int semilla
    +realizar_sorteo(ids, seed) int
  }

  class MetaRecaudacion {
    -int id
    -int rifa_id
    -float monto_meta
    -float monto_actual
    +actualizar_monto(valor) void
    +porcentaje() float
    +cumple_meta() bool
  }

  class Reporte {
    -int id
    -int rifa_id
    -TipoReporte tipo
    -datetime fecha_generacion
    -str contenido
    +generar(resumen) void
    +resumen() dict
    +exportar() str
  }

  class Comprobante {
    -int id
    -int compra_id
    -str numero
    -str codigo_qr
    -float total
    -str moneda
    -str rifa_titulo
    -str emitido_a
    -str metodo_pago
    -datetime fecha_emision
    -bool anulado
    +enviar_por_correo(destino) str
    +boletos() list
  }

  Usuario "1" --> "0..*" Compra : realiza
  Compra "1" --> "1..*" Boleto : incluye
  Boleto "0..*" --> "1" Rifa : perteneceA
  Compra "1" --> "0..1" Comprobante : genera
  Compra "1" --> "1..*" Pago : tiene
  Rifa "1" --> "0..1" Sorteo : define
  Rifa "1" --> "0..1" MetaRecaudacion : controla
  Rifa "1" --> "0..*" Reporte : origina
```

## Enums (8)

- `RolUsuario`: ADMIN, ORGANIZADOR, VENDEDOR, CLIENTE
- `EstadoRifa`: ACTIVA, FINALIZADA, CANCELADA
- `EstadoBoleto`: DISPONIBLE, APARTADO, PAGADO, VENDIDO, RECHAZADO
- `EstadoCompra`: PENDIENTE, CONFIRMADA, ANULADA
- `MetodoPago`: EFECTIVO, TRANSFERENCIA, TARJETA, PSE
- `EstadoPago`: PENDIENTE, APROBADO, RECHAZADO
- `EstadoSorteo`: PENDIENTE, REALIZADO, ANULADO
- `TipoReporte`: CUENTAS, RECAUDACION, BOLETOS

## Decisiones de diseño

1. `Compra.total_pagado` se **persiste**: si cambia el precio del boleto, el
   histórico no se altera. `Compra.total` lo usa y calcula si aún no se cobró.
2. `Pago` separado de `Compra`: permite reintentos y el flujo
   PENDIENTE → APROBADO/RECHAZADO.
3. `Sorteo` y `MetaRecaudacion` separados de `Rifa` (responsabilidad única).
   `EstadoSorteo` es propio (antes se reutilizaba `EstadoRifa` incorrectamente).
4. `Comprobante` ≠ `Reporte`: el primero es del cliente (QR), el segundo es
   cierre administrativo en JSON.
5. `Usuario` guarda `contrasena_hash` (PBKDF2) y `activo`; nunca la clave en texto.
