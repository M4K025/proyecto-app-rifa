# Guion


La idea no es **leer** las diapositivas; es **contarte la historia** con tus palabras. Esto es un guion de apoyo, no un teleprompter.

**No sabemos cuántas somos.** Por eso el guion va **por secciones** (A–K). Reparte como quieras: uno puede tomar varias, o varios una misma. Nada depende de un número exacto.

> Tips: **tú no eres el slide**, tú lo explicas. Una idea por slide. Mira a la gente, no al proyector. Si te quedas corto de tiempo, salta lo marcado con `[si hay tiempo]`. Si alguien pregunta, **pausa y responde**; luego vuelve.

---

## La historia en una frase (para empezar o terminar)
> "Organizar una rifa hoy es papel, Excel y WhatsApp, y termina en peleas por quién pagó qué. **Rifa App** lo pone en una app **real**, con reglas claras, **un solo número no se vende dos veces**, cada pago queda **conciliado** y cada boleto sale con su **recibo**. Además, como proyecto, está armada con **POO en 4 capas**, sin mágica y sin dependencias."

---

## Reglas de oro (para quien exponga)
1. **Honestidad:** separa claro lo que **sí** funciona de lo que **no**. Una limitación dicha con calma genera más confianza que callarla.
2. **Demo > diapositiva:** tener `python rifa.py` corriendo. Lo que se ve, se cree.
3. **Números reales:** **9 entidades · 8 enums · 8 servicios · 10 tablas · ~20 endpoints · 36 pruebas · sin dependencias.**
4. **Conecta capas:** siempre di **en qué capa** vive cada cosa.

---

## Mapa de secciones (reparto libre)

| Sec. | Tema | Tiempo | Sugerencia de quién |
|---|---|---|---|
| A | Visión y propósito | 2–3 min | quien hable del negocio |
| B | Arquitectura 4 capas | 3–4 min | quien entienda `fabrica.py` |
| C | Modelo de dominio | 3 min | quien estudie `back/dominio/` |
| D | Flujo de compra | 3–4 min | quien estudie `servicio_compra.py` |
| E | Dinero real + recibo + ingresos | 3–4 min | quien estudie `util/` y `servicio_finanzas.py` |
| F | Interfaces (web/CLI/API) | 3 min | quien haga el frontend/usa la API |
| G | Persistencia | 2–3 min | quien estudie `orm/` |
| H | Seguridad | 2 min | quien estudie `seguridad.py` |
| I | Calidad | 2 min | quien corra `tests/` |
| J | Demo en vivo | 4–6 min | quien controle el teclado |
| K | Alcances/Limitaciones + roadmap | 3 min | quien lea `ALCANCES_Y_LIMITACIONES.md` |

**Ejemplos, sin casarse con nada:**
- **1 persona:** todo + demo al final.
- **2:** uno → A, B, C, K · otro → D, E, F, G, H, I, J.
- **3:** (1) visión + arquitectura + persistencia · (2) dominio + compra + dinero + recibo · (3) interfaces + seguridad + calidad + demo + alcances.
- **4+:** una sección c/u; que dos personas tengan **J (demo)** y **K**; uno puede quedar para **Q&A**.

---

## 🟦 Portada (1 min)
> "¡Hola! Somos [nombres]. Vamos a presentar **Rifa App**. Es una app **de verdad** para organizar una rifa benéfica — **40 boletos de $50.000**, meta **$2.000.000 en efectivo** — con arquitectura **POO de 4 capas**. Administra **dinero real**, deja **comprar un boleto** y saca un **recibo automático**. Está hecha en Python, **sin instalar nada extra**, y corre con un solo comando. Y sí: trae **36 pruebas** que pasan."

Si te repartieron una sección, di: *"Yo me voy a encargar de [sección]."*

---

## 🅰️ Sección A — Visión y propósito
**Habla así:**
> "Empecemos por el porqué. ¿Alguna vez organizaron una rifa con una lista en papel? Pues… duele. La gente reserva el mismo número, luego no aparece el pago, el recibo es un papelito, el sorteo no deja rastro, y nadie sabe cuánto entró por transferencia vs. efectivo. Acá lo resolvemos."
- **La rifa:** 40 números (00–39), $50.000 cada uno, premio $2M en efectivo, meta visible en una barra. Números limitados → **nada se vende dos veces**.
- **Doble propósito:** es proyecto académico **POO 4 capas** **y** herramienta que alguien podría usar el sábado. No es "solo para mostrar la clase".
- **Sin dependencias:** `python rifa.py`, listo. Offline.
- **Honestidad:** **el pago es simulado**; lo que garantizamos es **contabilidad precisa + reconciliación + recibo verificable**, no mover plata de un banco. Si alguien pregunta, responde claro (lo retomamos en K).

**[si hay tiempo]** "Nosotros elegimos COP sin centavos, $50.000 por boleto y $2M; todo eso se cambia en un archivo de configuración."

---

## 🅱️ Sección B — Arquitectura de 4 capas
**Habla así:**
> "Piensen en un restaurante. El salón no cocina, la cocina no cobra, y nadie de insumos define el menú. Acá son 4 capas y **no se saltan**."
- **FRONTEND** (web + CLI) pide; no toca BD. **API** valida y delega; no tiene SQL ni reglas. **BACK** decide; puro, sin HTTP ni SQL. **ORM** guarda; sin reglas de negocio.
- **Ejemplo concreto:** tocas un boleto → `POST /api/compras` (API) → `ServicioCompra` (BACK) → `RepoCompras` (ORM) → `commit`. Cada capa solo conoce la de adentro.
- **`fabrica.py`:** se arma todo en un lugar; `RepositorioMemoria` es **drop-in** del repo SQL → app sin BD y tests fáciles.
- **Atomicidad:** `Database.transaccion()` `BEGIN IMMEDIATE / SAVEPOINT / COMMIT / ROLLBACK`. **Una compra, o todo o nada.** (Esto es clave para el "dinero real".)

**[si hay tiempo]** mencionar que `docs/02` y `esquemas/E01` tienen el diagrama.

---

## 🅲 Sección C — Modelo de dominio
**Habla así:**
> "El corazón es chiquito y claro: 9 entidades + 8 estados. Nada raro."
- **Entidades:** Usuario, Rifa, Boleto, Compra, Pago, Sorteo, MetaRecaudacion, Reporte, Comprobante. `dataclass`, **reglas puras**, sin SQL.
- **Enums:** `EstadoBoleto`, `EstadoPago`, `EstadoCompra`, `EstadoRifa`, `MetodoPago`, `RolUsuario`, `EstadoSorteo`, `TipoReporte`.
- **Máquina de estados con ejemplo #05:** `DISPONIBLE→APARTADO→VENDIDO`; si no paga, `APARTADO→DISPONIBLE` (30 min); cancelar, `VENDIDO→DISPONIBLE`. `Pago`: `PENDIENTE→APROBADO/RECHAZADO`, reembolso. **Transición inválida = error.**
- `Compra.total_pagado` guarda lo **cobrado**; el total no se recalcula si cambia un precio. `Comprobante` **= recibo persistente** con snapshot.

---

## 🅳 Sección D — Flujo de compra
**Habla así:**
> "Veamos qué pasa cuando alguien compra un boleto. Es simple de decir y estricto por dentro."
1. Llega `POST /api/compras` o `POST /api/boletos/{id}/comprar`.
2. **Se valida:** usuario existe; no ids repetidos; **misma rifa**; estado `DISPONIBLE` o `APARTADO` por **el mismo usuario**; no `VENDIDO`.
3. **Reserva** `DISPONIBLE→APARTADO`; crea **Compra PENDIENTE** + **Pago PENDIENTE**.
4. **Aprobar pago:** `APARTADO→VENDIDO`, **abona** rifa y meta, **emite recibo**. (Con `auto_aprobar=false`, queda **pendiente** para que el organizador lo apruebe/rechace.)
5. **COMMIT atómico.**
- **Comprar UN boleto** (lo pediste): `POST /api/boletos/{id}/comprar {usuario_id,metodo}` → `{compra, pago, comprobante}`.
- **Cancelar:** `ANULADA`, **libera boletos**, **rechaza pago**, **descuenta** recaudación/meta, **anula recibo**. **No doble venta concurrente.**

---

## 💰 Sección E — Dinero real + recibo autogenerado
**Habla así:**
> "Acá es donde deja de ser maqueta. El dinero se calcula con `Decimal`, no con float; se reconcilia; y cada venta sale con recibo."
- **Precisión:** COP entero, sin centavos, `formato_cop`, redondeo `HALF_UP`. `moneda=COP`. `total_pagado` histórico.
- **Reconciliación en vivo (ejemplo +$50.000 → cancelar):** `recaudado 0→50k→0`, `meta 0→50k→0`, `boleto→VENDIDO→DISPONIBLE`, `pago→APROBADO→RECHAZADO`, `recibo +1→ANULADO`. **Pagos persistidos** + referencia = auditoría.
- **Recibo (`Comprobante`):** se crea **solo**; `numero R-000001`, total, rifa, comprador, método, `pago_id`, **código verificable**, `anulado`, **snapshot**, fecha. **JSON / HTML imprimible→PDF / TXT / lista**. `recibo.html` tiene botón *imprimir→PDF*. Botón 🧾.
- **Administración de ingresos (`ServicioFinanzas`):** `GET /api/ingresos`, `GET /api/ingresos.csv`, pestaña 💰. `recaudado`, meta, %, **bruto**, **reembolsado**, **pendiente**, pagos por estado, vendidos, recibos, **por método**, tabla de pagos, **CSV contable**, recibos. **No inventa datos.**

---

## 🖥️ Sección F — Interfaces
**Habla así:**
> "Tres formas de usar la misma app, y todas pasan por la misma `Api`."
- **Web real** (no mock): SPA responsive, `fetch`, `textContent`, login, roles, barra de meta, toasts, error visible, persiste. Pestañas 🔢🛒📄 + organizador 💳💰📊🎉➕. **Flujo paso a paso** en slide. Verificada sin errores de consola.
- **CLI:** `python rifa.py --cli`, opciones 1–10 + 0, errores sin romper.
- **API:** ~20 endpoints REST JSON + Bearer + CORS + `/api/salud` + estáticos; 400/401/403/404/409. **Frontend no salta capas.**

**Ejemplos mínimos:** `curl .../api/salud`; `POST /api/auth/login`; `POST /api/boletos/1/comprar {usuario_id:2}`; `GET /api/comprobantes/1/recibo.html`; `GET /api/ingresos.csv` (con token).

---

## 🗄️ Sección G — Persistencia
**Habla así:**
> "No es un diccionario en memoria disfrazado. Es SQLite real con integridad."
- **10 tablas** (+ `compra_boletos` de unión). `rifa.db`, WAL, `:memory:`, semilla, ignorado en Git, memoria alternativa.
- **FK + `ON DELETE CASCADE` · UNIQUE(rifa_id,numero) + UNIQUE(correo) · CHECK · índices · parámetros · whitelist · sin inyección · atómico · migración `ALTER TABLE` · `RLock`.**
- `RepositorioSQL` genérico (9 repos); `RepositorioMemoria` intercambiable.

---

## 🔐 Sección H — Seguridad
**Habla así:**
> "No prometemos banco, pero tampoco dejamos la puerta abierta."
- **PBKDF2-HMAC-SHA256 + sal**, `compare_digest`, nunca texto, mínimo 6.
- **Token HMAC-SHA256** firmado, expiración, **stateless**, sobrevive reinicio, `Bearer`.
- **Roles**; organizador en pagos/crear/sorteo/ingresos; `/api/usuarios` no da rol admin; UI oculta admin pero **servidor igual valida**.
- **Validación** + lista blanca + `actualizar` conocido; **no inyección**; **`textContent`**; `.gitignore`. `SECRETO_SESION` **demo**. **Sin HTTPS/revocación/2FA por defecto** (roadmap). 

---

## ✅ Sección I — Calidad
**Habla así:**
> "Cuando decimos 'funciona', hay pruebas. 36."
- `unittest`, sin pytest. **Dominio · servicios · `SQLite↔memoria` · no-doble-venta · cancelación reembolsa · pago no 2 veces · sorteo único · recibo · ingresos · `Decimal` · `whitelist` · API HTTP real (roles/errores/JSON/CSV/recibo) · estáticos · CORS.**
- `python -B -m unittest discover -s tests -v`.
- `pyproject`, `LICENSE`, `.gitignore`, `pip install -e .`, `python -m rifa_app`, `rifa.py/run.bat/run.ps1`, `main_demo`, `test_final`, empaquetado ZIP, docs, 4 SVG, `.txt` + `.pptx` + `.html` derivados.

---

## ▶️ Sección J — Demo en vivo (guion mínimo, calmado)
```powershell
python rifa.py                                   # web :8000 (siembra rifa + cuentas)
python -B -m unittest discover -s tests -q       # 36 OK
```
Cuentas demo: `organizador@rifa.test` / `cliente@rifa.test`, clave `rifa2026`. **No hace falta internet.**
1. Abrir web → rifa demo, 40 boletos, meta.
2. Login **cliente** → **comprar un boleto** (#05, $50.000) → `APROBADO`.
3. **🧾 Recibo** `R-000001` → **imprimir→PDF**; mostrar código + snapshot.
4. Login **organizador** → 💰 **Ingresos** (50.000, por método, pago) → **CSV**.
5. *(opcional)* **pago pendiente** → 💳 **aprobar/rechazar**.
6. **🎉 Sorteo** → ganador único; `FINALIZADA`; no re-sortear.
7. **Cancelar** → `ANULADA` + **reembolso** + boleto libre + recibo `ANULADO`.
**Tener listo:** tests verde, `rifa.db` limpio, navegador, paciencia. 😊

---

## ⚖️ Sección K — Alcances, limitaciones y roadmap (sé sincero)
**Habla así:**
> "Vamos a ser honestos, que es lo que más valoramos."
**Sí:** arquitectura real · negocio completo · persistencia + transacciones · web + CLI + API · **dinero real + reconciliación** · **recibo** · **ingresos + CSV** · seguridad · 36 tests · sin dependencias · docs.
**No (todavía):**
- **Pago simulado**, no pasarela bancaria. **Correo/QR/PDF simulados** (recibo HTML real; QR=código; PDF vía navegador; sin SMTP).
- **SQLite single-host**, migración ligera, sin PostgreSQL/pool, sin migraciones versionadas.
- **Sin HTTPS, revocación, 2FA, rate limiting, auditoría de accesos**; `SECRETO_SESION` demo; CORS `*`. **No es banco.**
- Sin **móvil nativa**, **i18n**, **CI/CD/contenedor**; cobertura no 100%; `VENDEDOR` sin flujo; sin foto/video del premio.
**Roadmap:** pasarela real + webhook idempotente · PDF binario + QR imagen + correo + notificar · ledger/auditoría · migraciones + pool + PostgreSQL + OpenAPI · HTTPS + revocación + 2FA + secretos + rate limit · CI/CD + contenedor + i18n + móvil + WCAG.
*Detalle en `ALCANCES_Y_LIMITACIONES.md`.*

---

## Cierre (1 min)
> "Resumiendo: **una rifa real**, **4 capas limpias**, **dinero reconciliado**, **recibo automático**, **ingresos administrables**, **seguro**, **probado**, **sin dependencias**. Y lo que falta está dicho claro. **¿Preguntas?**"
Luego abrir Q&A. Tener a mano `README`, `docs`, `esquemas`, `ALCANCES_Y_LIMITACIONES.md`.

---

## Q&A probable (con respuesta natural, no formal)
- **"¿Es dinero real?"** — Contabilidad `Decimal`, reconciliada, persistida + recibo verificable. **No mueve fondos bancarios**; la pasarela es un siguiente paso que se conecta **sin tocar el resto**.
- **"¿Cómo evitan vender dos veces?"** — Transacción + `estado` + `UNIQUE(rifa_id,numero)` + `BEGIN IMMEDIATE`.
- **"¿Cancelar reembolsa?"** — Sí: `ANULADA`, libera, rechaza pago, descuenta recaudación/meta, anula recibo.
- **"¿El recibo es válido?"** — Persistido, numerado, verificable por código; HTML→PDF; se anula si cancelas.
- **"¿Escala?"** — SQLite single-host hoy; arquitectura permite cambiar ORM sin tocar BACK; roadmap PostgreSQL.
- **"¿Seguro?"** — PBKDF2 + HMAC + roles + validación + no inyección; pendiente HTTPS/2FA; no es banco. Token demo → cambiar.
- **"¿Sin dependencias?"** — App **sí**; `python-pptx` es **opcional** solo para regenerar el `.pptx`, no para correr.
- **"¿Qué no prueban?"** — No 100% cobertura, no externo real.
- **"¿Cómo reparto?"** — Secciones A–K (esta hoja).

---

## Versión corta (si hay poco tiempo, ~5 min, puede 1 persona)
Portada → **A** (1 frase) → **B** (diagrama + atomicidad) → **C** (ejemplo #05) → **D** + **E** (comprar-uno + recibo + cancelar + ingresos) → **I** (36 tests) → **J** (demo 3 pasos) → **K** (1 limitación + roadmap) → preguntas.

---

## Anexo · Comandos
```powershell
python rifa.py                                  # web :8000
python rifa.py --cli                            # terminal
python rifa.py --puerto 8001
python -B -m unittest discover -s tests -v      # 36 OK
python -B ./src/main_demo.py
python -m pip install -e .[pptx]
python scripts/regenerar_presentacion.py        # .txt + .pptx + .html + ZIP
python scripts/md_a_txt.py presentacion docs README.md
```
Cuentas demo: `organizador@rifa.test` / `cliente@rifa.test`, clave `rifa2026`.
