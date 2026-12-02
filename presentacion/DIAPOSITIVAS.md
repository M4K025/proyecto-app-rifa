---
marp: true
theme: default
paginate: true
title: Rifa App — POO 4 capas
backgroundColor: #FAF7FF
color: #3B3345
style: |
  h1 { color:#6D28D9 } h2 { color:#7C5CBF }
  strong { color:#6D28D9 } code { background:#EDE9FE }
---

# 🎟️ Rifa App
**POO · 4 capas · dinero real · recibo autogenerado**

- Meta **$2.000.000 COP** · **40 boletos $50.000** · premio en efectivo
- Python 3 · **solo stdlib** · SQLite · API HTTP + web + CLI
- `python rifa.py` → http://127.0.0.1:8000 · **36 pruebas ✓**

> Versión **imprimible offline**: `DIAPOSITIVAS.html`. Marp-compatible.

---

<!-- SECCIÓN A — VISIÓN -->
<!-- _class: lead -->
# 🅰️ Sección A — Visión y propósito
*¿Qué problema resuelve y para qué sirve?*

---

## A1 · El problema
- Organizar una rifa suele vivir en **papel, Excel, WhatsApp**: boletos repetidos, recaudación no conciliada, recibos manuales, sorteo opaco.
- Falta **control de ingresos reales** y un **comprobante confiable**.

## A2 · La rifa
- **40 boletos** 00–39 · **$50.000** c/u · meta **$2.000.000 en efectivo**.
- Premio claro; números limitados → **no se puede sobrevender**.

---

## A3 · Qué es el software
- **Aplicación real**, no maqueta: persistencia, transacciones, autenticación, roles, reportes, recibos.
- **Doble propósito**: (1) proyecto académico de **POO en 4 capas**; (2) **herramienta usable** para administrar la rifa.
- **Sin dependencias externas** → corre en cualquier PC con Python 3.10+, sin `pip install`, sin internet.

---

<!-- SECCIÓN B — ARQUITECTURA -->
<!-- _class: lead -->
# 🅱️ Sección B — Arquitectura de 4 capas

---

## B1 · FRONTEND → API → BACK → ORM
```
 FRONTEND (web SPA + CLI)
   │  HTTP/JSON (fetch) o llamada directa en CLI
   ▼
 API (contratos DTO + fachada Api + servidor HTTP + seguridad)
   │  delega
   ▼
 BACK (dominio puro + 8 servicios con transacciones)
   │  persiste
   ▼
 ORM (SQLite: Database + 9 repositorios + memoria)
   ▼
 rifa.db (10 tablas · FK · UNIQUE · CHECK · índices)
```

---

## B2 · Regla de dependencias
| Capa | Puede | No puede |
|---|---|---|
| **FRONTEND** | API | BACK, ORM, SQL |
| **API** | BACK | SQL, UI, reglas |
| **BACK** | dominio↔servicios, ORM | HTTP, UI, SQL |
| **ORM** | dominio | servicios, UI, reglas |

**No se saltan capas.** (Antes había `api.rifa...`; se eliminó.)

---

## B3 · Composition root + atomicidad
- `fabrica.py`: construye repos → inyecta en servicios → arma `Api`. **Una sola** forma de crear la app.
- `Database.transaccion()`: **BEGIN IMMEDIATE / SAVEPOINT / COMMIT / ROLLBACK**.
- Una compra = muchas escrituras, **o todas o ninguna**. No queda boleto apartado sin compra.
- `RepositorioMemoria` es **drop-in** del repo SQL (misma interfaz).

---

<!-- SECCIÓN C — DOMINIO -->
<!-- _class: lead -->
# 🅲 Sección C — Modelo de dominio

---

## C1 · 9 entidades (dataclasses)
`Usuario · Rifa · Boleto · Compra · Pago · Sorteo · MetaRecaudacion · Reporte · Comprobante`
- **Reglas puras**: validan transiciones; **sin SQL/HTTP**.
- `Compra.total_pagado` histórico; `total` derivado.
- `Comprobante` = recibo persistente con snapshot.

## C2 · 8 enums
`RolUsuario · EstadoRifa · EstadoBoleto · EstadoCompra · MetodoPago · EstadoPago · EstadoSorteo · TipoReporte`

---

## C3 · Máquinas de estado
- **Boleto:** `DISPONIBLE → APARTADO → (PAGADO) → VENDIDO` · `APARTADO→DISPONIBLE` · cancelar `VENDIDO→DISPONIBLE` · `RECHAZADO`.
- **Pago:** `PENDIENTE → APROBADO / RECHAZADO` · `APROBADO→RECHAZADO` (reembolso).
- **Compra:** `PENDIENTE → CONFIRMADA → ANULADA`.
- **Rifa:** `ACTIVA → FINALIZADA / CANCELADA`; sorteo marca `FINALIZADA`.
- **Método:** `EFECTIVO · TRANSFERENCIA · TARJETA · PSE`.

---

<!-- SECCIÓN D — FLUJO DE COMPRA -->
<!-- _class: lead -->
# 🅳 Sección D — Flujo de compra real

---

## D1 · Comprar boleta (carriles por capa)
```
FRONTEND → POST /api/compras   (o /api/boletos/{id}/comprar)
API      → valida DTO → delega
BACK     → verifica usuario, sin duplicados, misma rifa, estado,
           reserva DISPONIBLE→APARTADO
BACK     → Compra PENDIENTE + Pago PENDIENTE
BACK     → aprobar: APARTADO→VENDIDO + abona rifa/meta + emite recibo
ORM      → COMMIT atómico
```
Reglas: no `VENDIDO` recomprado · no apartado por otro · no multi-rifa · no ids repetidos.

---

## D2 · Comprar UN boleto + recibo
`POST /api/boletos/{id}/comprar` `{usuario_id, metodo}` → `ServicioCompra.comprar_un_boleto`
→ `{ compra, pago, comprobante }` (recibo **autogenerado**).

## D3 · Pago pendiente→aprobado + cancelación
- `auto_aprobar=false` → `Pago PENDIENTE`; organizador **`/api/pagos/{id}/aprobar`** o **rechazar** (libera boletos).
- `POST /api/compras/{id}/cancelar` → **ANULADA**, libera boletos, **rechaza pago**, **descuenta** recaudación/meta, **anula recibo**.

---

<!-- SECCIÓN E — DINERO REAL + RECIBOS -->
<!-- _class: lead -->
# 💰 Sección E — Dinero real + recibo autogenerado

---

## E1 · Dinero real preciso
- **`Decimal`** (no float binario); COP **entero** (sin centavos); redondeo `HALF_UP`; `formato_cop` `$1.234.567`.
- **Reconciliación**: `rifa.monto_recaudado` + `meta.monto_actual` abonan al aprobar, revierten al cancelar; `total_pagado` histórico; `moneda=COP`.
- Pagos persistidos + referencia única + estado → **pista de auditoría**.

---

## E2 · Recibo autogenerado (`Comprobante`)
Se crea **solo**, al aprobar el pago. Persistido. Campos:
`numero R-000001` · `total` · `moneda` · `rifa_titulo` · `emitido_a` · `metodo_pago` · `pago_id` · `codigo_qr` verificable · `anulado` · snapshot `boletos_json` · `fecha_emision`.

**Formatos (sin librerías):**
- `GET /api/comprobantes/{id}` JSON
- `GET /api/comprobantes/{id}/recibo.html` **HTML imprimible → PDF**
- `GET /api/comprobantes/{id}/recibo.txt`
- `GET /api/comprobantes` lista

---

## E3 · Administración de ingresos (`ServicioFinanzas`)
`GET /api/ingresos` + `GET /api/ingresos.csv` (organizador); pestaña **💰 Ingresos**.
- `recaudado`, `objetivo`, `porcentaje`, `ingresado_bruto`, `reembolsado`, `pendiente_por_cobrar`.
- `pagos_aprobados / pendientes / rechazados`, `boletos_vendidos`, `recibos_*`, **`ingresos_por_metodo`**, `moneda`.
- tabla de **todos los pagos** + **CSV** contable. **Sin inventar datos.**

---

<!-- SECCIÓN F — INTERFACES -->
<!-- _class: lead -->
# 🖥️ Sección F — Interfaces

---

## F1 · Web SPA (real, no mock)
**Cómo funciona:** SPA estática servida por la API; todo `fetch()`; `textContent`; persiste en SQLite. Todo conectado y verificado.
**Pantallas:** barra superior (marca, estado API, login, chip rol); hero + **barra de meta**; aviso de error persistente; toasts.

| Pestaña | Quién |
|---|---|
| 🔢 Tablero (00–39, estados, detalle, apartar, agregar) | todos |
| 🛒 Comprar (selección, total, método, pago auto/pendiente) | todos |
| 📄 Mis compras (cancelar + **🧾 Recibo**) | todos |
| 💳 Pagos · 💰 Ingresos · 📊 Reporte · 🎉 Sorteo · ➕ Crear rifa | organizador |

---

## F1b · Comprar desde la web (uso real)
1. (opcional) **Iniciar sesión** → token firmado (persiste recarga/reinicio).
2. 🔢 **Tablero** → tocar boleto DISPONIBLE → **Agregar a compra** (o **Apartar** 30 min).
3. 🛒 **Comprar** → usuario + método + pago automático o pendiente → **Confirmar compra**.
4. 📄 **Mis compras** → **🧾 Recibo** (HTML imprimible→PDF) · **Cancelar** (reembolso).
5. Organizador: 💳 aprobar/rechazar · 💰 ingresos/CSV · 🎉 sorteo · ➕ crear rifa.

---

## F2 · CLI
`python rifa.py --cli`. Opciones `1–10 + 0`.
1 Crear rifa · 2 Ver rifas · 3 Tablero · 4 Registrarse · 5 Apartar · 6 Comprar · 7 Sorteo · 8 Reporte · 9 Pagos pendientes · 10 Cancelar · 0 Salir. Errores sin romper el menú. **Misma `Api`.**

## F3 · API HTTP
**~20 endpoints** REST JSON + Bearer + CORS + estáticos + `/api/salud`. Errores 400/401/403/404/409. Catálogo vivo `api/contratos.py::ENDPOINTS`.

---

<!-- SECCIÓN G — PERSISTENCIA -->
<!-- _class: lead -->
# 🗄️ Sección G — Persistencia real

---

## G1 · SQLite 10 tablas
`usuarios · rifas · boletos · compras · compra_boletos · pagos · sorteos · metas · reportes · comprobantes`.
`rifa.db` local · WAL · `:memory:` para tests · `rifa.db` ignorado en Git · `RepositorioMemoria` alternativo.

## G2 · Integridad + transacciones
- **FK** `ON DELETE CASCADE` donde aplica · `PRAGMA foreign_keys=ON`.
- **UNIQUE(rifa_id,numero)** + `UNIQUE(correo)` + join PK · **CHECK** (objetivo>0, precio>0, numero≥0, recaudado≥0, monto>0, meta>0).
- **Índices** · consultas **parametrizadas** · **whitelist de columnas**.
- **Atómico** `BEGIN IMMEDIATE`/SAVEPOINT · **migración** `ALTER TABLE ADD COLUMN`.

---

<!-- SECCIÓN H — SEGURIDAD -->
<!-- _class: lead -->
# 🔐 Sección H — Seguridad

---

## H · Medidas
- **Contraseña** PBKDF2-HMAC-SHA256 + sal; `hmac.compare_digest`; nunca en texto.
- **Token** firmado HMAC-SHA256; expiración; **stateless** (sobrevive reinicio); sin estado en servidor; `Bearer`.
- **Roles**: `ADMIN/ORGANIZADOR/VENDEDOR/CLIENTE`; organizador en pagos/crear/sorteo/ingresos/reporte.
- **Validación**: email, rangos, enums, JSON, campos desconocidos, `actualizar` con lista blanca.
- **No inyección SQL**: parámetros + whitelist de columnas.
- **Frontend seguro**: `textContent`/DOM; sin `innerHTML` con datos.
- `.gitignore` excluye `.db`, `.env`, secretos, `__pycache__`. `SECRETO_SESION` demo → **cambiar en prod**.

---

<!-- SECCIÓN I — CALIDAD -->
<!-- _class: lead -->
# ✅ Sección I — Calidad y empaquetado

---

## I · Pruebas + entregable
- **36 pruebas** `unittest` (sin pytest): **dominio**, **servicios**, **SQLite↔memoria**, **API HTTP real**, **finanzas/recibos**, **atomicidad**, **no-doble-venta**, **cancelación reembolsa**, **sorteo único**, **seguridad**, **filtros whitelist**.
- `python -B -m unittest discover -s tests -v` → **OK**.
- **`pyproject.toml`** (setuptools, `pip install -e .`, script `rifa`), `LICENSE`, `.gitignore`, `python -m rifa_app`, `__main__`.
- **Lanzadores**: `rifa.py`, `run.bat`, `run.ps1`. **Demo**: `main_demo.py`, `test_final.py`. **Empaquetado**: `scripts/empaquetar.py` → `PRODUCTO_FINAL.zip`.
- **Docs**: `README`, `docs/01–06`, **4 SVG**, `ENTREGA_Revision.html`, esta presentación.

---

<!-- SECCIÓN J — DEMO -->
<!-- _class: lead -->
# ▶️ Sección J — Demo en vivo

---

## J1 · Cómo correr + qué mostrar
```powershell
python rifa.py                                   # web :8000 (crea rifa demo + cuentas)
python rifa.py --cli                             # terminal
python -B -m unittest discover -s tests -q       # 36 OK
```
**Cuentas demo:** `organizador@rifa.test` / `cliente@rifa.test`, clave `rifa2026`.
**Flujo sugerido:** rifa demo → tablero → login cliente → comprar un boleto → **🧾 recibo HTML→PDF** → login organizador → 💰 **ingresos** + **CSV** → 💳 pago pendiente→aprobar → 🎉 **sorteo** → cancelar + reembolso.

---

<!-- SECCIÓN K — ALCANCES Y LIMITACIONES -->
<!-- _class: lead -->
# ⚖️ Sección K — Alcances y limitaciones

---

## K1 · Alcances
Arquitectura real · negocio completo · persistencia + integridad + transacciones · web + CLI + API · **dinero real preciso + reconciliación** · **recibo autogenerado** · **administración de ingresos + CSV** · seguridad · 36 pruebas · docs · sin dependencias.

## K2 · Limitaciones (honestas)
Ver `ALCANCES_Y_LIMITACIONES.md`. Resumen:
- **Pago simulado** (no pasarela bancaria real); **correo/QR/PDF** simulados; QR = código.
- **SQLite single-host**; migración ligera; sin PostgreSQL/pool.
- **HTTPS, rate limiting, revocación, 2FA, auditoría de accesos** no incluidos; `SECRETO_SESION` demo; CORS `*`.
- Sin app móvil nativa; sin i18n; UI español; COP.
- Sin CI/CD/contenedor; sin cobertura 100%.

---

## K3 · Roadmap
Pasarela de pago real (webhook idempotente) · recibo PDF binario + QR imagen + correo real + notificar ganador · **ledger/auditoría** append-only · migraciones versionadas + pool + PostgreSQL · OpenAPI + `/api/v1` · HTTPS + revocación + 2FA + secretos en vault + rate limiting · CI/CD + contenedor · i18n + móvil + WCAG · foto/video del premio · `mypy`/`ruff`.

---

<!-- _class: lead -->
# 🎉 Gracias
**Rifa App** — POO · 4 capas · dinero real · recibo autogenerado.
`python rifa.py`

---

<!-- SECCIÓN — REPARTO POR SECCIONES (independiente de cuántos sean) -->
<!-- _class: lead -->
# 🧩 Secciones para repartir
*(independiente del número de personas; 1 persona = varias secciones)*

---

## Secciones disponibles
- **A · Visión** → problema, rifa, qué es.
- **B · Arquitectura** → 4 capas, dependencias, composition root, transacción.
- **C · Dominio** → 9 entidades, 8 enums, máquinas de estado.
- **D · Flujo de compra** → carriles, comprar-uno, pago, cancelación.
- **E · Dinero + recibo** → `Decimal`, reconciliación, recibo autogenerado, ingresos+CSV.
- **F · Interfaces** → web, CLI, API.
- **G · Persistencia** → 10 tablas, integridad, migración.
- **H · Seguridad** → hashing, tokens, roles, validación, no inyección.
- **I · Calidad** → 36 tests, empaquetado, docs.
- **J · Demo** → correr + flujo.
- **K · Alcances/Limitaciones + roadmap.**

Guion por sección: `GUION.md`.
