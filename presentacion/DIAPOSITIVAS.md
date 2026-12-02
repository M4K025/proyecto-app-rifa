---
marp: true
theme: default
paginate: true
title: Rifa App — POO 4 capas · dinero real · recibo
backgroundColor: #FAF7FF
color: #3B3345
style: |
  h1 { color:#6D28D9 } h2 { color:#7C5CBF } strong { color:#6D28D9 } code { background:#EDE9FE }
---

<!-- SECCIÓN PORTADA -->
<!-- _class: lead -->
# 🎟️ Rifa App
**Rifa benéfica, hecha en serio, con POO de 4 capas.**

- Meta **$2.000.000 COP** · **40 boletos** 00–39 · **$50.000** c/u · premio en efectivo
- Python 3 · **sin instalar nada** · SQLite · API HTTP/JSON · web + CLI
- **Dinero real** · **recibo automático** · **ingresos** · **36 pruebas**
- `python rifa.py` → http://127.0.0.1:8000

---

<!-- SECCIÓN A — VISIÓN -->
<!-- _class: lead -->
# 🅰️ A · Visión
*¿Qué problema resuelve?*

---

## A · El problema
Las rifas se organizan con **papel, Excel, WhatsApp** y salen peleas:

- **se reserva dos veces** el mismo número
- **no se sabe quién pagó**, ni cuánto, ni por qué método
- recibos a mano · **sorteo sin rastro**

**Rifa App** lo ordena: **un número, una venta; todo queda registrado.**

---

## A · La rifa
- **40 boletos** `00–39` · **$50.000** c/u · premio **$2.000.000 en efectivo**
- **meta visible** con barra de progreso · números limitados → **nada se sobrevende**

## A · Qué es
- app **real** (no maqueta) + proyecto **POO 4 capas**
- **sin dependencias** · offline
- ⚠️ **pago simulado**: contabilidad precisa + recibo, **no mueve plata bancaria**

---

<!-- SECCIÓN B — ARQUITECTURA -->
<!-- _class: lead -->
# 🅱️ B · Arquitectura 4 capas
*FRONTEND → API → BACK → ORM*

---

## B · Las 4 capas
```
FRONTEND (web + CLI) → API (DTO + Api + HTTP + auth) → BACK (dominio + servicios) → ORM (SQLite)
```
- FRONTEND no toca BD · API no tiene SQL/reglas · BACK no sabe HTTP · ORM no tiene reglas
- **no se saltan capas** · como un restaurante: salón no cocina, cocina no cobra

---

## B · Dos ideas clave
- **`fabrica.py`** arma todo en un lugar · `RepositorioMemoria` drop-in del repo SQL
- **`transaccion()`**: `BEGIN IMMEDIATE / SAVEPOINT / COMMIT / ROLLBACK`
- **una compra, o todo o nada**

---

<!-- SECCIÓN C — DOMINIO -->
<!-- _class: lead -->
# 🅲 C · Dominio
*9 entidades · 8 enums · máquinas de estado*

---

## C · 9 entidades
`Usuario · Rifa · Boleto · Compra · Pago · Sorteo · MetaRecaudacion · Reporte · Comprobante`

- `dataclass`, **reglas puras**, sin SQL · `Compra.total_pagado` histórico · `Comprobante` = recibo

## C · 8 estados
`EstadoBoleto · EstadoPago · EstadoCompra · EstadoRifa · MetodoPago · RolUsuario · EstadoSorteo · TipoReporte`

---

## C · Máquina de estado (#05)
- **Boleto:** `DISPONIBLE→APARTADO→VENDIDO` · `APARTADO→DISPONIBLE` · cancelar `VENDIDO→DISPONIBLE`
- **Pago:** `PENDIENTE→APROBADO/RECHAZADO` · reembolso · **Compra:** `PENDIENTE→CONFIRMADA→ANULADA`
- **Rifa:** `ACTIVA→FINALIZADA/CANCELADA` · sorteo→`FINALIZADA`

**transición inválida = error** (no re-pagar, no recomprar `VENDIDO`, no re-sortear…)

---

<!-- SECCIÓN D — FLUJO DE COMPRA -->
<!-- _class: lead -->
# 🅳 D · Compra real
*reservar → pagar → recibo → cancelar*

---

## D · Comprar (camino feliz)
1. `POST /api/compras` o `POST /api/boletos/{id}/comprar`
2. **valida** (usuario, no duplicados, misma rifa, estado libre)
3. **reserva** `DISPONIBLE→APARTADO` + `Compra/Pago PENDIENTE`
4. **aprobar** `→VENDIDO` + **abona** rifa/meta + **emite recibo** → **commit atómico**

**Comprar UN boleto:** `POST /api/boletos/{id}/comprar {usuario_id,metodo}` → `{compra,pago,comprobante}`

---

## D · Pago + cancelar
- `auto_aprobar=false` → **PENDIENTE**; organizador **aprueba/rechaza**
- **cancelar** → `ANULADA`, **libera boletos**, **rechaza pago**, **descuenta** recaudación/meta, **anula recibo**
- **no doble venta concurrente**

---

<!-- SECCIÓN E — DINERO + RECIBO -->
<!-- _class: lead -->
# 💰 E · Dinero real + recibo

---

## E · Dinero real
- **`Decimal`**, COP entero, sin centavos, `formato_cop`
- **reconcilia:** `+$50.000` al comprar → `-$50.000` al cancelar; `rifa` + `meta`
- **persistido** + referencia + estado = auditoría · `total_pagado` histórico

---

## E · Recibo autogenerado
- se crea **solo**; `numero R-000001`, total, rifa, comprador, método, **código verificable**, `anulado`, snapshot
- **JSON · HTML imprimible→PDF · TXT** · `GET /api/comprobantes/...` · botón 🧾

---

## E · Administración de ingresos
`GET /api/ingresos` · `GET /api/ingresos.csv` · pestaña **💰**
- `recaudado`, meta, %, **bruto**, **reembolsado**, **pendiente**, pagos por estado, vendidos, recibos
- **por método** + tabla de pagos + **CSV contable** · **sin inventar datos**

---

<!-- SECCIÓN F — INTERFACES -->
<!-- _class: lead -->
# 🖥️ F · Interfaces

---

## F · Web (real, no mock)
- 🔢 Tablero · 🛒 Comprar · 📄 Mis compras + recibo · login
- organizador: 💳 Pagos · 💰 Ingresos · 📊 Reporte · 🎉 Sorteo · ➕ Crear rifa
- `fetch`, `textContent`, barra de meta, roles · **sin errores**

---

## F · CLI + API
- **CLI:** `python rifa.py --cli`, 1–10 + 0, errores sin romper
- **API:** ~20 endpoints REST JSON + Bearer + CORS + `/api/salud`; 400/401/403/404/409; **misma `Api`**

---

<!-- SECCIÓN G — PERSISTENCIA -->
<!-- _class: lead -->
# 🗄️ G · Persistencia

---

## G · SQLite, 10 tablas
`usuarios · rifas · boletos · compras · compra_boletos · pagos · sorteos · metas · reportes · comprobantes`

- **FK · UNIQUE(rifa_id,numero) + UNIQUE(correo) · CHECK · índices**
- **parámetros + whitelist** (sin inyección) · **atómico** · migración · WAL · `:memory:`

---

<!-- SECCIÓN H — SEGURIDAD -->
<!-- _class: lead -->
# 🔐 H · Seguridad

---

## H · Medidas
- **PBKDF2** + sal; `compare_digest`; nunca texto
- **token HMAC** firmado, expiración, stateless, `Bearer`
- **roles**; organizador en operaciones sensibles; **no admin por API pública**
- **validación + lista blanca**; **no inyección**; `textContent`; `.gitignore`
- `SECRETO_SESION` demo → **cambiar**; sin HTTPS/revocación/2FA por defecto

---

<!-- SECCIÓN I — CALIDAD -->
<!-- _class: lead -->
# ✅ I · Calidad

---

## I · 36 pruebas + entregable
- `unittest`: dominio, servicios, `SQLite↔memoria`, **no-doble-venta**, **cancelación reembolsa**, **sorteo único**, recibo, ingresos, `Decimal`, **API HTTP** (roles/errores/JSON/CSV)
- `python -B -m unittest discover -s tests -v`
- `pyproject`, `LICENSE`, `pip install -e .`, `python -m rifa_app`, `rifa.py/run.*`, ZIP, **`.md→.txt/.pptx/.html`**, 4 SVG

---

<!-- SECCIÓN J — DEMO -->
<!-- _class: lead -->
# ▶️ J · Demo

---

## J · Correr + flujo
```powershell
python rifa.py                                   # web :8000
python -B -m unittest discover -s tests -q       # 36 OK
```
**cuentas:** `organizador@rifa.test` / `cliente@rifa.test`, `rifa2026` · **no hace falta internet**

1. login cliente → **comprar-uno** (#05) → `APROBADO`
2. **🧾 recibo** → imprimir→PDF
3. login organizador → 💰 ingresos + **CSV** → 💳 pago → 🎉 **sorteo** → cancelar + reembolso

---

<!-- SECCIÓN K — ALCANCES Y LIMITACIONES -->
<!-- _class: lead -->
# ⚖️ K · Alcances y limitaciones

---

## K · Sí… y no
**Sí:** arquitectura real · negocio · transacciones · web+CLI+API · dinero real + reconciliación · recibo · ingresos+CSV · seguridad · 36 tests · sin dependencias.

**No (aún):**
- pago **simulado**, no pasarela bancaria
- correo/QR/PDF simulados · recibo HTML real
- SQLite single-host · sin HTTPS/revocación/2FA/auditoría · `SECRETO_SESION` demo
- sin móvil nativa · i18n · CI/contenedor · no 100% cobertura

---

## K · Roadmap
pasarela real + webhook idempotente · PDF binario + QR imagen + correo + notificar · ledger/auditoría · migraciones + pool + PostgreSQL + OpenAPI · HTTPS + revocación + 2FA + secretos + rate limit · CI/CD + contenedor + i18n + móvil + WCAG

---

<!-- _class: lead -->
# 🎉 Gracias
**Rifa App** — POO · 4 capas · dinero real · recibo automático.
`python rifa.py` · **repartan secciones** · `GUION.md`

---

<!-- SECCIÓN — REPARTO POR SECCIONES -->
<!-- _class: lead -->
# 🧩 Repartan secciones
*(independiente de cuántos sean)*

---

## A–K
| | | | |
|---|---|---|---|
| **A** Visión | **B** Arquitectura | **C** Dominio | **D** Compra |
| **E** Dinero+recibo | **F** Interfaces | **G** Persistencia | **H** Seguridad |
| **I** Calidad | **J** Demo | **K** Alcances+roadmap | **Guion** `GUION.md` |

1 persona → todo · 2 → (A,B,C,K)+(D,E,F,G,H,I,J) · 3+ → por tema · J y K siempre con quien exponga.
