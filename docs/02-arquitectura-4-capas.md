# 02 — Arquitectura 4 capas: FRONTEND · API · BACK · ORM

```mermaid
flowchart TB
  WEB["🟠 FRONTEND web<br/>SPA real (fetch JSON)<br/>frontend/web/"]
  CLI["🟠 FRONTEND CLI<br/>app_cli.py<br/>frontend/"]
  API["🌸 API<br/>DTOs + fachada + HTTP JSON<br/>api/servidor.py"]
  BACK["💜 BACK<br/>8 servicios + 9 entidades<br/>back/"]
  ORM["🔵 ORM<br/>repositorios + Database<br/>orm/"]
  DB[("SQLite<br/>FK · UNIQUE · CHECK<br/>transacciones")]

  WEB --> API
  CLI --> API
  API --> BACK
  BACK --> ORM
  ORM --> DB

  style WEB fill:#FFF7ED,stroke:#FB923C,stroke-width:2px
  style CLI fill:#FFF7ED,stroke:#FB923C,stroke-width:2px
  style API fill:#FFE4E6,stroke:#F472B6,stroke-width:2px
  style BACK fill:#EDE9FE,stroke:#7C5CBF,stroke-width:2.5px
  style ORM fill:#DBEAFE,stroke:#60A5FA,stroke-width:2px
  style DB fill:#EDE9FE,stroke:#7C5CBF
```

| Capa | Carpeta | Contiene | Puede llamar | Prohibido |
|---|---|---|---|---|
| FRONTEND | `frontend/` | SPA web + CLI; grilla 00–39, compra, pagos, reporte | API (DTOs + HTTP) | BACK, ORM, SQL |
| API | `api/` | `contratos.py`, `controladores.py`, `servidor.py` (std `http.server`) | BACK (servicios) | SQL, UI, reglas de negocio |
| BACK | `back/dominio/`, `back/servicios/` | entidades puras + reglas y transacciones | interfaces de ORM | HTTP, UI, SQL |
| ORM | `orm/` | `Database`, `RepositorioSQL`, `RepositorioMemoria`, 9 repos | dominio (mapear filas) | servicios, UI |

## Flujo de una compra (carriles)

```
FRONTEND  → POST /api/compras (fetch)
API       → valida DTO y delega en ServicioCompra
BACK      → reserva boleto, crea Pago PENDIENTE, confirma/abona/emite comprobante
ORM       → BEGIN IMMEDIATE ... COMMIT (o ROLLBACK si falla)
```

Las transacciones anidadas usan `SAVEPOINT`. `RepositorioSQL.buscar_por`
valida las claves contra una whitelist: las columnas nunca se interpolan desde
entrada del usuario. Los errores se traducen a HTTP: 400 validación, 401/403
autenticación/roles, 404 no encontrado, 409 conflicto de estado.

> Versión bonita imprimible: `../ENTREGA_Revision.html`.
