# 05 — Pantallas y navegación

Los bocetos del cuaderno quedan ordenados y **implementados** en
`src/rifa_app/frontend/web/`: la SPA consume la API, no usa datos de ejemplo.

```mermaid
flowchart TB
  LOGIN[Login: organizador / cliente] --> TABLERO[Tablero 00–39: disponible / apartado / vendido]
  TABLERO --> DETALLE[Detalle de boleto: apartar o agregar a compra]
  DETALLE --> COMPRA[Comprar: usuario, método, pago automático o pendiente]
  COMPRA --> MIS[Mis compras: ver y cancelar con reembolso]
  LOGIN --> PAGOS[Organizador: pagos pendientes → aprobar/rechazar]
  LOGIN --> REPORTE[Reporte: recaudado vs $2.000.000]
  LOGIN --> SORTEO[Sorteo único con semilla auditable]
  LOGIN --> CREAR[Crear rifa: título, premio, precio, cantidad, objetivo]
```

## Pantallas implementadas

1. **Inicio / cabecera**: título de la rifa, premio y barra de progreso de la meta.
2. **Tablero**: grilla de **40 números (00–39)** con colores por `EstadoBoleto`.
3. **Detalle de boleto**: estado, precio, comprador; acciones *Apartar* (30 min) y
   *Agregar a compra*.
4. **Comprar**: selección, total dinámico, método de pago y opción de dejar el
   pago PENDIENTE para aprobación posterior.
5. **Mis compras**: compras con detalle y botón *Cancelar* (revierte montos y libera boletos).
6. **Pagos** (organizador): lista de pendientes con *Aprobar* / *Rechazar*.
7. **Reporte** (organizador): tarjetas de recaudación y JSON del resumen.
8. **Sorteo** (organizador): ganador entre boletos vendidos; una sola vez por rifa.
9. **Crear rifa** (organizador): crea rifa + meta + boletos en una transacción.

> Antes el mock HTML usaba un arreglo JavaScript que se reiniciaba al recargar.
> Hoy cada pantalla hace `fetch()` a la API y refleja el estado persistido en SQLite.
