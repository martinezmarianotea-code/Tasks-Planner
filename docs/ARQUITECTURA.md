# Arquitectura y organización

La interfaz web y Android comparten cuenta y reglas. La infraestructura conserva Supabase Free y Vercel, sin IA. El servidor SQLite es un modo privado separado.

```mermaid
flowchart LR
  Web[Web / PWA] --> Auth[Supabase Auth]
  Android[Android WebView] --> Web
  Web --> Rules[Reglas de calendario y tareas]
  Web --> Device[IndexedDB: copia y pendientes por cuenta]
  Web --> RPC[REST / RPC con JWT]
  RPC --> DB[PostgreSQL con RLS y revisión]
  Android --> Alarms[Avisos locales Android]
  Dev[Servidor local opcional] --> SQLite[SQLite privado]
```

## Carpetas

| Ruta | Responsabilidad |
| --- | --- |
| `web/` | Única fuente del producto web; lista permitida para el build |
| `android/src/`, `android/res/` | Contenedor, puente validado, avisos y recursos nativos |
| `android/version.json` | Versión/código Android compartidos por compilación y publicación |
| `artifacts/android/release/` | Distribución firmada y checksum, ignorados por Git |
| `artifacts/android/debug/` | APK de desarrollo y auxiliares, ignorados por Git |
| `android/build/` | Compilación temporal y firma histórica de desarrollo, ignorados |
| `scripts/` | Herramientas concretas de desarrollo, build y operación |
| `tests/` | Reglas, navegador, SQL aislado e integración con fixtures propios |
| `supabase/migrations/` | Historial SQL alineado con remoto; RLS y RPC |
| `docs/api/` | Referencia de endpoints y contratos OpenAPI sin credenciales |
| `docs/` | Arquitectura, operación y publicación |
| `dist/` | Build generado y limpio, ignorado |
| `data/` | SQLite y clave local privados, ignorados |
| `.env` | Secretos locales con permisos 600; nunca se publica |

Se mantienen las rutas públicas de los módulos web para conservar la caché PWA y los enlaces existentes. La separación está en módulos con responsabilidad explícita; mover carpetas sin cambiar responsabilidades no mejora el diseño.

## Módulos de la interfaz

- `app.js`: estado de la pantalla y coordinación de flujos. `cloud.js`: Auth/REST, renovación y aislamiento de identidad. `operations.js`: cuenta, soporte y administración.
- `planner.js`, `task-rules.js`: planificación, dependencias y prioridades.
- `calendar.js`, `timezones.js`, `availability.js`, `notification-rules.js`: reglas puras, recurrencias, tiempo, huecos y silencio.
- `calendar-ui.js`, `library-ui.js`, `preferences-ui.js`: formularios y vistas de sus dominios.
- `offline.js`: IndexedDB por cuenta, cola con comparación de versión, bloqueo entre pestañas y combinación de tres versiones. No contiene credenciales.
- `drafts.js`: recuperación local explícita de formularios; separado de una edición ya guardada en la cola.
- `native.js`: protocolo restringido de Android. `state.js`: compatibilidad y copias. `progress.js`: métricas de tiempo registrado.

## Sincronización y fallos

Cada plan remoto tiene revisión optimista. La cola conserva la versión base y los cambios locales. Al volver la red, se compara con la nube: campos/entidades independientes se combinan; diferencias sobre el mismo dato requieren selección explícita. El servidor comprueba nuevamente la revisión al escribir. No se silencian rechazos por identidad, permisos o mantenimiento.

Los registros de un mismo temporizador usan identidad estable para evitar doble conteo tras una conciliación. Las pestañas comparten un bloqueo por cuenta y la cola usa comparación de ID dentro de una transacción IndexedDB. Las cuotas y la eliminación de datos del navegador pueden afectar almacenamiento local: exportar JSON sigue siendo la copia bajo control del usuario.

Salir retira datos locales de la cuenta y programación Android. Si hay cambios pendientes, se ofrece exportación y confirmación antes de descartarlos. Una respuesta tardía de otra identidad no puede sustituir el plan actual.

## Desarrollo

```bash
python3 scripts/create-launcher.py
python3 scripts/dev.py --mode cloud
python3 scripts/dev.py --mode local
python3 scripts/api-info.py
```

`Tasks-Planner.desktop` se genera dentro del proyecto con la ruta actual y abre una terminal. No se instala globalmente ni se versiona una ruta de equipo; regénéralo si mueves el repositorio. La vista previa nube solo pasa URL/publishable key al build y se limita a 127.0.0.1. Las operaciones de esa vista afectan a la cuenta Supabase real.

Fuentes: [especificación Desktop Entry](https://specifications.freedesktop.org/desktop-entry/latest-single/), [transacciones IndexedDB](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API/Using_IndexedDB), [seguridad de la API](https://supabase.com/docs/guides/api/securing-your-api).
