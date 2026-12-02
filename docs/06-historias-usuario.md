# 06 — Historias de usuario

Redactadas a partir de las notas del cuaderno, con su estado actual.

1. Como usuario quiero **crear una rifa** con título, premio, precio, cantidad y objetivo. ✅
2. Como usuario quiero **registrar los datos del premio** (nombre, descripción y estado). ✅ (foto/video queda para una siguiente iteración)
3. Como usuario quiero **configurar boletos** (números 00–39, precio y fecha). ✅
4. Como participante quiero **registrarme y elegir un número**. ✅
5. Como participante quiero **ver mis datos de contacto y estado** (apartado/pagado/rechazado). ✅
6. Como participante quiero **visualizar los números disponibles**. ✅ (tablero con colores)
7. Como organizador quiero **ver lo recaudado vs la meta de $2.000.000**. ✅
8. Como organizador quiero **realizar el sorteo y publicar el ganador**. ✅
9. Como participante quiero **pagar y recibir comprobante**. ✅ (QR simulado)
10. Como participante quiero **cancelar mi compra y recuperar el boleto**. ✅

## Criterios del MVP

- [x] HU 1, 4, 5, 6 implementadas.
- [x] Pago **PENDIENTE → APROBADO/RECHAZADO** (antes solo se aprobaba automáticamente).
- [x] Persistencia en SQLite con transacciones (antes BD en memoria en el demo).
- [x] API HTTP real y frontend conectado (antes mock sin datos).
- [x] Roles y autenticación para operaciones de organizador.

## Pendiente para producción

- Envío real de correo y QR como imagen.
- Pasarela de pago externa (la actual es un `Pago` simulado).
- Carga de foto/video del premio y publicación del ganador por notificación.
- Despliegue con HTTPS y gestor de secretos para las credenciales demo.
