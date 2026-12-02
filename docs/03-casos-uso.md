# 03 — Casos de uso

## Actores
- **Cliente**: se registra, aparta y compra boletos; cancela su compra.
- **Organizador / Admin**: crea rifas, aprueba pagos, consulta reportes, sortea y publica ganador.
- **PasarelaDePago**: actor secundario que valida el cobro (simulado: `Pago` PENDIENTE→APROBADO).

```mermaid
flowchart LR
  Cliente((Cliente))
  Org((Organizador))
  Pas((PasarelaDePago))

  UC0[Registrarse / iniciar sesión]
  UC1[Comprar Boleta]
  UC2[Seleccionar Rifa]
  UC3[Seleccionar Boleto]
  UC4[Realizar Pago]
  UC5[Generar Comprobante]
  UC6[Cancelar Compra]
  UC7[Crear Rifa]
  UC8[Generar Reporte]
  UC9[Realizar Sorteo]
  UC10[Apartar boleto]

  Cliente --> UC0
  Cliente --> UC1
  Cliente --> UC10
  UC1 -. <<include>> .-> UC2
  UC1 -. <<include>> .-> UC3
  UC1 -. <<include>> .-> UC4
  UC1 -. <<include>> .-> UC5
  UC6 -. <<extend>> .-> UC1
  Pas --> UC4
  Org --> UC0 & UC7 & UC8 & UC9 & UC4
```

## Estado de implementación

| CU | Endpoint | Estado |
|---|---|---|
| Registro / login | `POST /api/usuarios`, `POST /api/auth/login` | ✅ con hash PBKDF2 y token |
| Comprar boleta | `POST /api/compras` | ✅ atómico, con comprobante QR |
| Apartar | `POST /api/boletos/{id}/apartar` | ✅ expira en 30 min |
| Realizar pago | `POST /api/pagos/{id}/aprobar` | ✅ PENDIENTE → APROBADO |
| Cancelar compra | `POST /api/compras/{id}/cancelar` | ✅ reembolsa y libera boletos |
| Crear rifa | `POST /api/rifas` | ✅ rifa + meta + boletos |
| Generar reporte | `GET /api/reportes` | ✅ JSON + texto |
| Realizar sorteo | `POST /api/sorteos` | ✅ único por rifa, con semilla |

El XMI original solo traía *Comprar Boleta* + 4 includes + 1 extend; aquí se
completan los casos que estaban en las hojas pero faltaban en el modelo.
