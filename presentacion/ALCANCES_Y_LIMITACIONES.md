# Rifa App — Alcances y Limitaciones

Resumen honesto para la revisión. Complementa `../README.md`, `../docs/` y `../ENTREGA_Revision.html`.

---

## 1. ¿Qué ES este proyecto? (alcance real)

Una **aplicación real y funcional** (no un maqueta), en **Python 3 solo stdlib**, con arquitectura académica **POO de 4 capas**:

- **FRONTEND → API → BACK → ORM** (flechas = dependencias permitidas; prohibido saltarse capas).
- **FRONTEND:** SPA web responsive (`frontend/web/`) con `fetch()` a la API + **CLI**; no tocan BD ni reglas.
- **API:** fachada `Api`, **DTOs**, **servidor HTTP JSON** real (`http.server`), **CORS**, errores tipados, **tokens firmados** (`HMAC`), roles.
- **BACK:** **9 entidades + 8 enums** y **8 servicios** con **transacciones** y reglas de negocio puras (sin SQL/HTTP/UI).
- **ORM:** `Database` SQLite + **9 repositorios** genéricos (fila↔objeto) + `RepositorioMemoria` intercambiable.

### Dominio de negocio
- Rifa benéfica: **40 boletos** numerados **00–39** a **$50.000 COP**; meta **$2.000.000 en efectivo**.
- **Registro** de usuarios, **roles**, **login**, **apartar** (30 min), **comprar**, **cancelar con reembolso**.
- **Pago** persistido, **PENDIENTE→APROBADO/RECHAZADO**, reembolso por cancelación.
- **Dinero real preciso** (`Decimal`, COP, sin centavos), **reconciliación**, **desglose por método**.
- **Recibo autogenerado** persistente (número secuencial, snapshot, código de verificación, **HTML imprimible→PDF**, texto, JSON, anulación).
- **Administración de ingresos** para organizador: resumen, pagos, **CSV**, recibos.
- **Sorteo** único por rifa, entre boletos vendidos, **semilla** verificable, cierra la rifa.
- **Reporte** de recaudación; **CSV**; **migración** automática de esquema; semilla de demo.

### Persistencia real
SQLite (`rifa.db`): **10 tablas**, **FK**, **UNIQUE(rifa_id,numero)**, **CHECK**, **índices**, `foreign_keys=ON`, **WAL**, **`BEGIN IMMEDIATE`/SAVEPOINT**, **ROLLBACK** (atómico; sin compras a medias ni doble venta), **single-connection + RLock** para servidor multi-hilo.

---

## 2. Alcances por capa

| Capa | Cubre hoy | No cubre |
|---|---|---|
| FRONTEND | SPA web completa + CLI; login; admin organizador; recibo/ingresos; `textContent` (sin XSS) | App móvil nativa; i18n; accesibilidad avanzada (WCAG 2.1 AA pendiente) |
| API | REST JSON; 18+ endpoints; auth Bearer; CORS; errores 400/401/403/404/409; static; `salud` | Hosting público; HTTPS; rate limiting; OpenAPI/Swagger generado; versionado `/v1` |
| BACK | Reglas completas; transacciones; validación; eventos n/a | Notificaciones, cron, workers; saga distribuida; saga de pago externa |
| ORM | SQLite real; repos; migración ligera; memory fallback | ORM completo (SQLAlchemy); sharding; pool de conexiones; PostgreSQL/MySQL |
| Seguridad | PBKDF2; tokens HMAC; roles; validación; whitelist SQL; sin inyección; sin secretos en repo | HTTPS; 2FA; recuperación de clave; auditoría de accesos; gestión de secretos (vault); `SECRETO_SESION` fuerte en prod |
| Calidad | **36 pruebas**; compilación; `pyproject.toml`; `LICENSE`; `.gitignore`; empaquetado ZIP | cobertura 100%; mutation testing; lint/format en CI; tipado `mypy`; contenedores |
| Docs | README; guía; 6 docs Mermaid; 4 SVG; dossier HTML; esta presentación | sitio de documentación generado; changelog versionado |

---

## 3. Limitaciones conocidas (honestas)

### Funcionales
1. **Pago simulado interno**: no hay pasarela bancaria/PIX/PayPal real. "Dinero real" = **contabilidad precisa, reconciliada y persistente + recibo verificable**, no movimiento de fondos. Conectar una pasarela = sustituir creación/aprobación de `Pago` **sin tocar el resto** (compra/recibo/ingresos quedan igual).
2. **Correo simulado**: `Comprobante.enviar_por_correo` devuelve texto. No envía SMTP/WhatsApp. (Recibo descargable/imprimible real.)
3. **QR = código de verificación de texto**, no imagen QR escaneable. (Endpoint `recibo.html` imprime el código.)
4. **Recibo → PDF** vía `window.print()` del navegador; no se genera un `.pdf` binario en servidor.
5. **Sorteo pseudoaleatorio** (`SystemRandom`/`Random(seed)`); reproducible con semilla, **no certificado por un tercero** externo.
6. **Roles**: `ADMIN`/`ORGANIZADOR`/`VENDEDOR`/`CLIENTE`; hoy solo se distingue organizador vs resto en rutas; `VENDEDOR` no tiene flujo propio.
7. **Registro**: `POST /api/usuarios` no permite pedir rol organizador por API pública (semilla/admin manual) por seguridad.
8. **Sin foto/video** del premio; **sin publicación automática** del ganador; `CUENTAS`/`BOLETOS` existen como tipo pero el reporte se centra en `RECAUDACION`.

### Técnicas
9. **SQLite single-host**; no escala horizontal. Concurrencia segura en un proceso; no multi-proceso/cluster. `check_same_thread=False` + `RLock` mitiga hilos.
10. **Migración ligera** (`ALTER TABLE ADD COLUMN` para `comprobantes`); no sistema de migraciones versionado (Alembic). Una BD de la versión 1 puede requerir borrar `rifa.db`.
11. **Sesiones stateless** (HMAC) **sin revocación** ni persistencia en servidor; expiran por tiempo; cerrar sesión es cliente. `SECRETO_SESION` es **demo**, **cambiar en producción**.
12. **CORS `*`** por defecto; ajustar `ORIGENES_PERMITIDOS`.
13. **Sin HTTPS/TLS, rate limiting, CSRF** (API Bearer + JSON), **sin WAF**; apto para localhost/red de confianza, no internet público sin endurecimiento.
14. **Sin observabilidad** (logs/traces/métricas); `log_message` silenciado; errores 500 con `traceback` en servidor.
15. **Sin internacionalización**; UI en español; dinero **COP**.
16. **Sin contenedores/CI**; ejecución con `python rifa.py`; empaquetado `pyproject.toml` (setuptools) pero no imagen Docker.

### Académicas (por diseño)
17. **No es app móvil** (aunque la UI es responsive); la doc original habla de "app móvil" como concepto.
18. **No reemplaza contabilidad profesional**; el informe/CSV es de apoyo, no un `SII/DIAN`/tax-compliant ledger.
19. **No persiste sesiones de auditoría** completas (quién compró qué sí persiste; quién aprobó pago no se registra explícitamente más allá de `pago_id`).

---

## 4. Roadmap sugerido (pendiente, priorizado)

1. **Pasarela de pago real** (webhook confirma `Pago` → `confirmar_pago`; mantener idempotencia).
2. **Recibo PDF binario + QR imagen** + envío por correo real; notificación de ganador.
3. **Auditoría** (`movimientos`/`log` append-only) + quién aprobó; `Ledger`.
4. **Migraciones versionadas** + **pool** + soporte PostgreSQL.
5. **OpenAPI** + documentación interactiva; versionado `/api/v1`.
6. **HTTPS + revocación de tokens + 2FA + rate limiting + secretos en vault**.
7. **CI/CD** (tests + lint + contenedor + deploy).
8. **i18n**, **foto/video** del premio, **móvil**, **WCAG 2.1 AA**.
9. **VENDEDOR** flow; recuperación de contraseña; `mypy`/`ruff`.

---

## 5. Requisitos para usar

- **Python 3.10+** (probado 3.15); **sin dependencias externas**.
- Windows/macOS/Linux. `python rifa.py` (web) o `python rifa.py --cli`; `python -B -m unittest discover -s tests`.
- `SECRETO_SESION`, `USUARIOS_DEMO`, `PUERTO`, `RUTA_DB` configurables en `src/rifa_app/configuracion.py`.
