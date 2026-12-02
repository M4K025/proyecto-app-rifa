# 🎟️ Rifa App — POO de 4 capas (FRONTEND · API · BACK · ORM)

Aplicación **real y funcional** para una rifa benéfica: **40 boletos a $50.000 COP**,
meta de **$2.000.000 en efectivo**. No es un maqueta: la interfaz web consume una
API HTTP JSON, los datos se guardan en SQLite con transacciones, y el dominio
aplica reglas de negocio verificadas por **36 pruebas automáticas**.

**Dinero real + recibo autogenerado:** comprar un boleto crea pago, abona la
recaudación exacta (aritmética `Decimal`, COP) y emite un **recibo** con número
secuencial, snapshot, código de verificación, versión **HTML imprimible (→ PDF)**
y texto. El organizador administra **ingresos reales** (resumen, desglose por
método, pagos pendientes/aprobados/rechazados, reembolsos, **CSV** para
contabilidad) en la pestaña *Ingresos* / `GET /api/ingresos`.

> Arquitectura didáctica respetada: **FRONTEND solo llama API · API delega en BACK ·
> BACK no escribe SQL · ORM no tiene reglas de negocio.**

---

## 🚀 Inicio rápido (sin instalar nada)

Requiere **Python 3.10+** (probado en 3.15). Solo usa la librería estándar.

```powershell
# 1) Aplicación web + API HTTP (recomendado) — SIN configurar PYTHONPATH
python rifa.py                 # o doble clic en run.bat / run.ps1
# abre http://127.0.0.1:8000

# 2) CLI interactiva (misma Api que la web)
python rifa.py --cli

# 3) Demo en memoria (no crea archivos)
python ./src/main_demo.py

# 4) Pruebas automáticas
python -B -m unittest discover -s tests -v   # 36 pruebas
```

Si el puerto 8000 está ocupado: `python rifa.py --puerto 8001`.
La primera vez se crean automáticamente las cuentas demo **y una rifa de 40
boletos**, para que la interfaz abra lista para usar (sin pantalla vacía).

También se puede instalar como paquete:

```powershell
pip install -e .
rifa --servir          # o: rifa (CLI)
```

### Cuentas de demostración

| Correo | Clave | Rol | Permite |
|---|---|---|---|
| `organizador@rifa.test` | `rifa2026` | ORGANIZADOR | crear rifas, aprobar pagos, reporte, sorteo |
| `cliente@rifa.test` | `rifa2026` | CLIENTE | comprar, apartar, cancelar |

Se siembran automáticamente la primera vez. Cambiar las credenciales en
`src/rifa_app/configuracion.py` antes de usar en producción.

---

## 🧩 Estructura

```
rifa.py / run.bat / run.ps1        # lanzadores desde la raíz (sin PYTHONPATH)
src/
├── app.py                         # entry point clásico
├── main_demo.py / test_final.py   # demo y prueba de humo
├── __main__.py                    # python -m rifa_app (con PYTHONPATH=src)
└── rifa_app/
    ├── configuracion.py           # constantes de negocio y servidor
    ├── errores.py                 # errores → códigos HTTP
    ├── fabrica.py                 # composition root (inyección de dependencias)
    ├── back/
    │   ├── dominio/               # 9 entidades + 8 enumeraciones (reglas puras)
    │   └── servicios/             # 8 servicios (transacciones y reglas)
    ├── orm/
    │   ├── database.py            # SQLite: FK, UNIQUE, CHECK, índices, transacciones
    │   ├── base.py                # RepositorioMemoria + RepositorioSQL genérico
    │   └── repositorios.py        # 9 repositorios (fila ↔ objeto)
    ├── api/
    │   ├── contratos.py           # DTOs y catálogo de endpoints
    │   ├── controladores.py       # fachada Api (sin SQL ni repositorios)
    │   └── servidor.py            # HTTP JSON real (std http.server)
    └── frontend/
        ├── app_cli.py             # CLI: solo usa Api
        └── web/                   # SPA responsive (index.html, styles.css, app.js)
docs/                              # diagramas Mermaid y documentación
presentacion/                      # diapositivas + guion + alcances/limitaciones
esquemas/                          # 4 SVG para entregar/ imprimir
ENTREGA_Revision.html              # dossier imprimible (sincronizado)
tests/                             # 30 pruebas (unittest)
```

### Regla de dependencias

| Capa | Puede importar | No puede |
|---|---|---|
| FRONTEND (CLI/web) | API (DTOs + fetch) | BACK, ORM, SQL |
| API | BACK (servicios) | SQL, UI, reglas de negocio |
| BACK | dominio ↔ servicios, interfaces de ORM | HTTP, UI, SQL |
| ORM | dominio (para mapear) | servicios, UI, reglas |

---

## 🔌 API HTTP (real)

`Api` es la fachada que usa el frontend; `ServidorRifa` la expone por REST.
Respuestas JSON, errores tipados, CORS y autenticación Bearer.

| Método | Ruta | Descripción | Rol |
|---|---|---|---|
| GET | `/` | Aplicación web | — |
| GET | `/api/salud` | Health check | — |
| POST | `/api/usuarios` | Registrar usuario | — |
| POST | `/api/auth/login` | Login → token | — |
| GET | `/api/auth/me` | Usuario actual | — |
| GET | `/api/usuarios` | Lista de usuarios | — |
| GET | `/api/rifas` | Rifas activas | — |
| POST | `/api/rifas` | Crear rifa + meta + 40 boletos | ORGANIZADOR |
| GET | `/api/rifas/{id}/boletos` | Tablero (`?estado=DISPONIBLE`) | — |
| POST | `/api/boletos/{id}/apartar` | Apartar 30 min | — |
| POST | `/api/compras` | Comprar (`auto_aprobar=false` → pago pendiente) | — |
| POST | `/api/boletos/{id}/comprar` | **Comprar un boleto** + recibo autogenerado | — |
| GET | `/api/comprobantes` | Listar recibos | — |
| GET | `/api/comprobantes/{id}` | Recibo en JSON | — |
| GET | `/api/comprobantes/{id}/recibo.html` | **Recibo HTML imprimible → PDF** | — |
| GET | `/api/comprobantes/{id}/recibo.txt` | Recibo en texto | — |
| GET | `/api/compras` | Compras registradas | — |
| GET | `/api/ingresos` | **Administración de ingresos** + pagos | ORGANIZADOR |
| GET | `/api/ingresos.csv` | **Export CSV de ingresos** | ORGANIZADOR |
| POST | `/api/compras/{id}/cancelar` | Anular + reembolsar + liberar boletos | — |
| GET | `/api/pagos/pendientes` | Pagos pendientes | ORGANIZADOR |
| POST | `/api/pagos/{id}/aprobar` | Aprobar pago | ORGANIZADOR |
| POST | `/api/pagos/{id}/rechazar` | Rechazar y liberar boletos | ORGANIZADOR |
| POST | `/api/sorteos` | Sorteo único y verificable | ORGANIZADOR |
| GET | `/api/reportes?rifa={id}` | Reporte de recaudación | ORGANIZADOR |

Ejemplo:

```powershell
curl http://127.0.0.1:8000/api/salud
curl -X POST http://127.0.0.1:8000/api/auth/login `
  -H "Content-Type: application/json" `
  -d '{"correo":"organizador@rifa.test","contrasena":"rifa2026"}'
```

---

## ✅ Qué mejoró respecto a la versión anterior

1. **API real**: antes `Api` era una fachada local y los "endpoints" solo documentación.
   Ahora hay HTTP/JSON, CORS, errores 400/401/403/404/409 y tokens Bearer.
2. **Frontend conectado**: el antiguo `DEMO_interfaz.html` usaba un array JavaScript
   que se reiniciaba al recargar. La SPA actual lee y escribe datos reales vía `fetch`.
3. **Atomicidad**: `Database.transaccion()` usa `BEGIN IMMEDIATE`/SAVEPOINT. Una
   compra nunca queda a medias; la reserva es atómica y evita doble venta.
4. **Integridad**: FK, `UNIQUE(rifa_id, numero)`, `CHECK`, índices y whitelist de
   columnas en `buscar_por` (antes se interpolaban claves → inyección SQL).
5. **Pagos y cancelación coherentes**: flujo PENDIENTE→APROBADO/RECHAZADO;
   cancelar revierte recaudación, meta, pago y comprobante, y libera boletos.
6. **Límites de capa**: se eliminaron los accesos `api.rifa.rifas...` y
   `api.bol.repo...` del CLI y la API; reporte calcula sus propios datos.
7. **Menos boilerplate**: 9 repositorios comparten un CRUD genérico y mapeo por
   nombre de campo (antes constructores posicionales frágiles).
8. **Seguridad**: contraseñas con PBKDF2, roles, validación de entradas y escape
   por DOM (`textContent`) en el frontend.
9. **Pruebas y empaquetado**: 30 tests, `pyproject.toml`, `LICENSE`, `.gitignore`.

---

## 📦 Entregable académico

Los 4 SVG explican la arquitectura, clases, casos de uso y actividad; se abren en
cualquier navegador sin instalar nada:

- `esquemas/E01_arquitectura_4capas.svg`
- `esquemas/E02_clases_4capas.svg`
- `esquemas/E03_casos_uso_4capas.svg`
- `esquemas/E04_actividad_4capas.svg`
- `ENTREGA_Revision.html` — dossier imprimible actualizado
- `PRODUCTO_FINAL.zip` — copia del código fuente actual

Ver `docs/01`…`docs/06` para diagramas Mermaid, casos de uso e historias de usuario.
Ver `presentacion/` para **diapositivas** (`DIAPOSITIVAS.html` offline + Marp), **guion** (`GUION.md`) y **alcances/limitaciones**.

> Nota: el ZIP y `rifa.db` son artefactos derivados; `rifa.db` se ignora en Git.
> Si tiene una BD de la versión anterior, elimínela para aplicar el esquema nuevo.
