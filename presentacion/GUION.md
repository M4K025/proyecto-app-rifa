# Guion de presentación — Rifa App

No se sabe cuántas personas son. Por eso **todo está separado en secciones independientes**: repartan como quieran; una persona puede tomar varias, o varias personas una. Cada sección tiene **qué decir**, **qué mostrar**, **tiempo sugerido** y **preguntas probables**.

- Slides: `DIAPOSITIVAS.html` (offline, ←/→, espacio, Home/End, swipe, 🖨️; sección final con reparto) · `DIAPOSITIVAS.md` (Marp).
- Estructura real: `../README.md`, `../docs/`, `../esquemas/`, `../ENTREGA_Revision.html`, `ALCANCES_Y_LIMITACIONES.md`.

---

## Reglas de oro para quien exponga
1. **Honestidad:** lo implementado vs. lo pendiente. "Dinero real" = contabilidad precisa + recibo, **no** pasarela bancaria.
2. **Demo > palabras:** tener `python rifa.py` ya corriendo en http://127.0.0.1:8000.
3. **Conectar capas:** siempre di en qué capa vive cada cosa.
4. **Números reales:** 9 entidades · 8 enums · **8 servicios** · **10 tablas** · **36 pruebas** · ~20 endpoints · sin dependencias.

---

## Mapa de secciones (reparto libre)

| Sec. | Tema | Slides | Tiempo | Puede llevarlo |
|---|---|---|---|---|
| A | Visión y propósito | A1–A3 | 2–3 min | Cualquiera (mejor quien hable del negocio) |
| B | Arquitectura 4 capas | B1–B3 | 3–4 min | Quien entienda `fabrica.py` |
| C | Modelo de dominio | C1–C3 | 3 min | Quien estudie `back/dominio/` |
| D | Flujo de compra | D1–D3 | 3–4 min | Quien estudie `servicio_compra.py` |
| E | Dinero real + recibo | E1–E3 | 3–4 min | Quien estudie `servicio_finanzas.py`/`util/` |
| F | Interfaces | F1–F3 | 3 min | Quien haga el frontend/CLI |
| G | Persistencia | G1–G2 | 2–3 min | Quien estudie `orm/` |
| H | Seguridad | H | 2 min | Quien estudie `seguridad.py`/`usuario.py` |
| I | Calidad | I | 2 min | Quien corra `tests/` |
| J | Demo | J1 | 4–6 min (en vivo) | Quien controle el teclado |
| K | Alcances + limitaciones + roadmap | K1–K3 | 3 min | Quien lea `ALCANCES_Y_LIMITACIONES.md` |

**Ejemplos de reparto (no es obligatorio):**
- **1 persona:** todo, usando `DIAPOSITIVAS.html` y demo al final.
- **2:** A+B+C+K (uno) · D+E+F+G+H+I+J (otro).
- **3:** (1) visión+arquitectura+persistencia · (2) dominio+compra+dinero+recibo · (3) interfaces+seguridad+calidad+demo+alcances.
- **4+:** 1 persona por sección; mínimo 2 para K y J; uno dedicado a **Q&A**.

---

## Guion por sección

### Portada
> "Hola. Presentamos **Rifa App**: una aplicación real, no un mock, que organiza una **rifa benéfica** — **40 boletos de $50.000**, meta **$2.000.000 en efectivo** — con **arquitectura POO de 4 capas**. Administra **dinero real**, permite **comprar un boleto** y emite un **recibo autogenerado**. Python 3, **sin dependencias externas**, SQLite, **36 pruebas**. Corre con `python rifa.py`."

---

### 🅰️ A · Visión y propósito
**Decir:**
- El problema: papel/Excel/WhatsApp → boletos repetidos, recaudación no conciliada, recibos manuales, sorteo opaco.
- La rifa: 40 boletos 00–39, $50.000, meta $2M en efectivo; números limitados → no se sobrevende.
- Doble propósito: proyecto académico POO 4 capas **+** herramienta usable. Sin `pip install`, sin internet.
**Mostrar:** slide A; rifa demo al abrir la web.
**Preguntas:** "¿Por qué 4 capas?" → separar UI/contrato/regla/persistencia; testear reglas sin BD; cambiar SQLite sin tocar negocio. "¿Por qué sin dependencias?" → corre en cualquier PC; menos riesgo.

---

### 🅱️ B · Arquitectura de 4 capas
**Decir:**
- Flujo FRONTEND→API→BACK→ORM; dependencias solo hacia adentro; **no se saltan capas**.
- FRONTEND no toca BD; API no tiene SQL ni reglas; BACK puro; ORM no tiene reglas.
- `fabrica.py` (composition root) inyecta; **una** forma de crear app; `RepositorioMemoria` drop-in.
- **Transacción** `BEGIN IMMEDIATE/SAVEPOINT/COMMIT/ROLLBACK`; compra atómica.
**Mostrar:** diagrama B1; `src/rifa_app/`; `esquemas/E01`. `fabrica.construir_servicios`.
**Preguntas:** "¿Dónde está la línea API/BACK?" → validación en API, reglas en BACK. "¿Cómo prueban BACK sin BD?" → `crear_api_memoria`. "¿Atomicidad real?" → tests de no-doble-venta/rollback.

---

### 🅲 C · Modelo de dominio
**Decir:**
- 9 entidades dataclass; 8 enums; reglas puras; no SQL/HTTP.
- `Compra.total_pagado` histórico; `total` derivado; `Comprobante` = recibo persistente.
- Máquinas de estado (Boleto/Pago/Compra/Rifa) con validación de transición.
**Mostrar:** `docs/01`, `esquemas/E02`, `back/dominio/`.
**Preguntas:** "¿Cancelar compra está en dominio o servicio?" → `Compra.anular()` puro + `ServicioCompra.cancelar()` orquesta reembolso/ORM. "¿Pago separado de Compra?" → reintentos + pendiente→aprobado.

---

### 🅳 D · Flujo de compra
**Decir:**
- Carriles por capa; verifica usuario, sin duplicados, misma rifa, estado; reserva DISPONIBLE→APARTADO; Pago PENDIENTE; aprobar→VENDIDO+abona+recibo; COMMIT atómico.
- Reglas: no recomprar VENDIDO; no apartado por otro; no multi-rifa; no ids repetidos.
- Comprar UN boleto: `POST /api/boletos/{id}/comprar` / `comprar_un_boleto`.
- `auto_aprobar=false` → PENDIENTE + aprobar/rechazar organizador.
- Cancelar: ANULADA + libera + rechaza pago + **descuenta** + **anula recibo**.
**Mostrar:** `docs/04`, `esquemas/E04`, `servicio_compra.py`. En demo, comprar-uno + cancelar.
**Preguntas:** "¿Doble venta concurrente?" → transacción + estado + UNIQUE; `BEGIN IMMEDIATE`. "¿Qué pasa si falla a mitad?" → ROLLBACK, nada queda a medias.

---

### 💰 E · Dinero real + recibo autogenerado
**Decir:**
- **`Decimal`**, COP entero, sin centavos, `formato_cop`, redondeo; **reconciliación** rifa/meta + reverso; `total_pagado` histórico; pagos persistidos + referencia.
- **Recibo** se crea **solo** al aprobar; persistido; `numero R-######`, total, moneda, snapshot, código verificable, anulado; **JSON / HTML imprimible→PDF / TXT / lista**; botón 🧾.
- **`ServicioFinanzas`**: `GET /api/ingresos` + `.csv`; pestaña 💰; recaudado/objetivo/%/bruto/reembolsado/pendiente; pagos por estado; vendidos; **ingresos_por_metodo**; recibos. Sin inventar datos.
**Mostrar:** recibo HTML→print; pestaña Ingresos; descargar CSV.
**Preguntas:** "¿Dinero real = pasarela?" → **no**, contabilidad precisa + recibo; conectar pasarela sustituye `Pago`. "¿Cómo auditan?" → pagos persistidos + recibo + CSV + reversos.

---

### 🖥️ F · Interfaces
**Decir:**
- **Web SPA** real (no mock): `fetch`, `textContent`, estados, login token, roles, `TABS_ADMIN`, hero/meta, toasts, persistente; **todo verificado sin errores de consola**.
- Flujo de usuario paso a paso (F1b).
- **CLI** 1–10+0; **misma Api**.
- **API** ~20 endpoints; Bearer; CORS; errores; `/api/salud`; estáticos; `ENDPOINTS`.
**Mostrar:** pestañas; recibo; ingresos; CLI; `servidor.py::RUTAS`.
**Preguntas:** "¿Frontend llama BACK directo?" → no, solo API. "¿Cómo saben el rol en UI?" → `/api/auth/me`, ocultar pestañas; **igual se valida en servidor**.

---

### 🗄️ G · Persistencia
**Decir:**
- SQLite real, 10 tablas; WAL; `:memory:`; `rifa.db`; memoria alternativa; siembra `rifa.db`.
- FK · UNIQUE(rifa_id,numero) · UNIQUE(correo) · CHECK · índices · parámetros · whitelist · atómico · migración `ALTER TABLE`.
**Mostrar:** `orm/database.py::SCHEMA`, `orm/repositorios.py`.
**Preguntas:** "¿Cómo evitan duplicar número?" → UNIQUE + dominio + transacción. "¿Inyección SQL?" → no. "¿Migrar?" → `_migrar`, notar versión1→2 borrar `rifa.db`.

---

### 🔐 H · Seguridad
**Decir:**
- PBKDF2 + sal; no texto; tokens HMAC stateless + expiración + sobrevive reinicio; roles; validación; lista blanca; no inyección; `textContent`; `.gitignore`; `SECRETO_SESION` demo→cambiar.
**Mostrar:** `api/seguridad.py`, `back/dominio/usuario.py`.
**Preguntas:** "¿HTTPS?" → no incluido; tras proxy + `SECRETO_SESION`. "¿Sesiones en servidor?" → stateless; sin revocación por ahora.

---

### ✅ I · Calidad
**Decir:** 36 pruebas unittest (dominio/servicios/SQLite/API/finanzas/recibo/atomicidad/seguridad); sin pytest; `pyproject`, `LICENSE`, empaquetado; `rifa.py`; `python -m rifa_app`; docs.
**Mostrar:** `python -B -m unittest discover -s tests -v`.
**Preguntas:** "¿Qué no prueban?" → no 100% cobertura; no E2E móvil; no contra pasarela real.

---

### ▶️ J · Demo en vivo (guion mínimo)
1. `python rifa.py` (rifa demo + cuentas).
2. Tablero → ver 40; estados.
3. Login **cliente** → comprar un boleto (#05) → **pago APROBADO**.
4. **🧾 Recibo** → abrir HTML → **imprimir→PDF**; mostrar código `R-000001`.
5. Login **organizador** → 💰 **Ingresos** (recaudado 50.000; por método; pago) → **Descargar CSV**.
6. (opcional) comprar con **pago pendiente** → 💳 **aprobar/rechazar**.
7. **🎉 Sorteo** → ganador único; rifa FINALIZADA; no se puede re-sortear.
8. **Cancelar** compra → **reembolso** + boleto liberado + recibo **ANULADO**.
**Tener listo:** `tests` verde; `rifa.db` limpio; no depender de internet.

---

### ⚖️ K · Alcances y limitaciones + roadmap
**Decir:** sin inflar. Ver `ALCANCES_Y_LIMITACIONES.md`. Cuadro A/B/G/H/I/F. Limitaciones (pago simulado, correo/QR/PDF, SQLite, HTTPS, no móvil, no i18n, no CI...). Roadmap.
**Cierre:** "La arquitectura y la corrección están hechas; lo pendiente es de infraestructura y proveedores externos, no de reglas de negocio."

---

## Preguntas Q&A finales (preparar)
- **¿Es dinero real?** Contabilidad precisa `Decimal` + reconciliación + recibo verificable; **no** mueve fondos; pasarela es siguiente paso.
- **¿Cómo evitan vender dos veces?** Transacción + `estado` + `UNIQUE(rifa_id,numero)` + `BEGIN IMMEDIATE`.
- **¿Cancelar reembolsa?** Sí: ANULADA, libera, rechaza pago, descuenta rifa/meta, anula recibo.
- **¿Recibo es válido?** Persistido, numerado, verificable por código; HTML imprimible→PDF; se anula si se cancela.
- **¿Escalable?** SQLite single-host hoy; arquitectura permite cambiar ORM sin tocar BACK; roadmap PostgreSQL.
- **¿Seguridad?** PBKDF2, HMAC tokens, roles, validación, sin inyección; pendiente HTTPS/2FA; no es banco.
- **¿Por qué sin dependencias?** corre en cualquier PC; menos fragilidad; claridad didáctica.
- **¿Cuánto está probado?** 36 pruebas; qué falta (no externo).
- **¿Cómo se reparte el trabajo?** secciones A–K independientes (esta hoja).

---

## Anexo: comandos
```powershell
python rifa.py                 # web :8000 (rifa demo + cuentas)
python rifa.py --cli           # terminal
python rifa.py --puerto 8001
python -B -m unittest discover -s tests -v   # 36 OK
python -B ./src/main_demo.py
python -B scripts/empaquetar.py
```
Cuentas demo: `organizador@rifa.test` / `cliente@rifa.test`, clave `rifa2026`.
