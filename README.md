# Tasks Planner

![Licencia MIT](https://img.shields.io/badge/licencia-MIT-blue) ![Web + Android](https://img.shields.io/badge/plataforma-web%20%7C%20Android-5145cd) ![Sin IA](https://img.shields.io/badge/IA-ninguna-555)

Planificador personal sin IA para web y Android. Una misma aplicación para múltiples usuarios: cada cuenta tiene su propio calendario, tareas, notas y reglas, sincronizados mediante Supabase y protegidos por identidad.

Producción: https://tasks-planner-two.vercel.app · [Guía de uso](COMO-USAR.md) · [Ayuda](https://tasks-planner-two.vercel.app/help.html)

## Funciones

- Calendario mensual, semanal, anual, agenda y disponibilidad; eventos únicos, de varios días y recurrentes; detección de superposiciones y reservas en la agenda automática.
- Tareas, subtareas, etiquetas, dependencias, filtros guardados, acciones múltiples con deshacer y búsqueda global; proyectos renombrables y archivables.
- Recordatorios, posposición y centro de avisos; programación local en Android con límites de permisos y batería.
- Notas, enlaces y borradores recuperables; copias JSON, importación ICS con vista previa y exportación con zonas horarias.
- Edición puntual de series, plantillas, varios avisos, traslados, disponibilidad semanal, silencio y objetivos de enfoque.
- Temas claro/oscuro/sistema, seis acentos, Inter/Manrope autoalojadas, tipografía mono y diseño adaptable.
- Perfil, cambio de contraseña, sesiones y eliminación de cuenta con autenticación reciente.
- Soporte dentro de la aplicación: solicitudes y conversación sin adjuntar el plan del usuario.
- Roles de usuario, soporte, administración y propietario; mantenimiento en modo consulta y auditoría.

## Arquitectura

La web es JavaScript modular y CSS sin un framework de runtime. Vercel sirve únicamente el artefacto de `web/`. Supabase Auth autentica cuentas y PostgreSQL guarda una fila JSON por usuario en `planner_states`, con revisión optimista. Los campos de calendario, notas y avisos se añaden al leer estados anteriores sin reemplazar los datos.

Los roles privilegiados se guardan en un esquema privado; `user_metadata` no concede permisos. Los clientes leen su plan con RLS y escriben por una RPC que valida identidad, revisión, tamaño y mantenimiento. Soporte tiene acceso a solicitudes, no al contenido de planes ajenos. Administración ve metadatos de cuentas y métricas agregadas. Consulta [OPERACION.md](docs/OPERACION.md).

Android ejecuta la interfaz web dentro de una WebView HTTPS y programa avisos locales. La información se sincroniza con la cuenta en la nube; el APK no ejecuta el backend ni contiene claves administrativas.

## Desarrollo

Requisitos: Node.js 22 o posterior, Python 3.12 recomendado y navegador moderno.

```bash
npm test
node --check web/app.js
python3 -m pip install -r requirements-dev.txt
python3 -m playwright install chromium
```

`python3 server.py` conserva un modo local privado con SQLite y clave de vinculación. Usa localhost por defecto. No es el servicio público ni una réplica de Supabase. Nunca publiques `data/`, `.env`, materiales o notas de contexto.

Para construir la web, configura solo las dos variables públicas y ejecuta:

```bash
npm run build
```

`SUPABASE_URL` debe ser un origen HTTPS y `SUPABASE_PUBLISHABLE_KEY` una publishable key o JWT anon. El build usa una lista permitida de archivos, limpia `dist/` y rechaza formatos de clave no públicos. No copies secretos administrativos a variables de Vercel.

## Pruebas

```bash
npm test
PLANNER_LOCAL_ASSETS=1 python3 tests/auth_ui_check.py
PLANNER_LOCAL_ASSETS=1 python3 tests/responsive_check.py
python3 tests/appearance_check.py
python3 tests/calendar_ui_check.py
python3 tests/planning_tools_ui_check.py
python3 tests/session_ui_check.py
python3 tests/operations_ui_check.py
python3 tests/operations_sql_check.py
```

Las pruebas de navegador usan datos sintéticos. La prueba SQL inicia y detiene un PostgreSQL temporal: necesita `initdb`, `pg_ctl` y `psql` en PATH. `PLANNER_CHROMIUM` permite elegir un ejecutable; si se omite se usa el navegador instalado de Playwright o una caché local compatible.

Las pruebas reales `tests/supabase_check.py` y `tests/operations_api_check.py` requieren configuración administrativa local: crean solo usuarios temporales propios y garantizan limpieza. No habilitan mantenimiento global en producción ni consultan planes personales. `tests/browser_check.py` es una herramienta heredada para un servidor local de pruebas; no ejecutarla contra una base SQLite personal.

GitHub Actions no tiene disparadores automáticos por instrucción del usuario. Se conservan las verificaciones locales; no se ejecutan workflows durante las entregas. El workflow manual no contiene secretos de producción.

## Despliegue y operación

El proyecto actual usa Supabase Free y Vercel. `.env.example` muestra nombres de variables, nunca valores reales. Las herramientas administrativas leen únicamente el `.env` local con permisos 600.

```bash
python3 scripts/cloud-admin.py status
python3 scripts/cloud-admin.py migrate
python3 scripts/cloud-admin.py deploy
```

Aplicar **todas** las migraciones de `supabase/migrations` en su orden. La herramienta de migración verifica proyecto y alinea versiones asignadas por Management API con los nombres locales. No mezclar métodos de migración sin reconciliar el historial.

El primer propietario se asigna explícitamente a una cuenta existente:

```bash
python3 scripts/bootstrap-owner.py --email owner@example.com
```

La herramienta no convierte al primer registro en administrador y se niega a crear otro propietario si ya existe uno. Las asignaciones posteriores de soporte/administración se gestionan desde el panel autorizado.

## Android 0.5.0

```bash
bash android/build.sh                    # Desarrollo: conserva la firma anterior
python3 scripts/android-release.py       # Distribución: firma release privada
python3 scripts/publish-android.py       # Publica solo el APK release
```

`PLANNER_ANDROID_SDK` o `ANDROID_HOME` permiten elegir SDK; por defecto se usa `~/Android/Sdk`. La firma release se guarda en `.env` como material base64 y contraseña; se materializa en un directorio temporal privado para firmar y se retira al terminar. Conserva un respaldo privado de `.env`: perder la clave de firma compromete la posibilidad de actualizar esas instalaciones.

El APK release se publica en un bucket específico de artefactos, deliberadamente público, que no admite escrituras de usuarios. No aloja notas ni planes. `web/release.json` contiene la URL pública y el checksum. La página Acerca de ofrece esa descarga; no se anuncia presencia en Google Play.

La firma release es diferente de la antigua firma de desarrollo. La transición puede requerir reinstalar tras exportar una copia y comprobar la sincronización. El build de desarrollo sigue generando `Tasks-Planner.apk` compatible con la firma anterior. Los artefactos están organizados en `artifacts/android/release/` y `artifacts/android/debug/`; se excluyen de Git, al igual que las claves. La versión se define en `android/version.json`.

## Límites actuales

- Registro sin verificación de correo por decisión temporal del propietario del proyecto. La titularidad de una dirección no queda demostrada por registrarla.
- SMTP propio configurado; recuperación y confirmación de cambio de correo verificadas con alias y cuentas temporales.
- En web, los avisos locales requieren la app abierta. Android programa hasta 500 avisos de los próximos 35 días al sincronizar; su entrega física, reinicio y batería necesitan validación en un teléfono.
- Los horarios de eventos son locales flotantes. ICS es exportación, no sincronización bidireccional; en todo el día el aviso se calcula desde las 00:00.
- La edición sin conexión usa una cola por cuenta y revisión de diferencias. No hay cifrado de extremo a extremo, colaboración o Web Push con página cerrada.
- La interfaz privada de administración no sustituye un procedimiento operativo, personal de soporte o una política legal de retención. Responsable público, textos legales definitivos y canal externo de recuperación deben completarse para un lanzamiento comercial.
- Firmar/compilar no equivale a validar hardware ni publicar en una tienda.

[PUBLICACION.md](docs/PUBLICACION.md) describe el estado de la publicación y qué falta para un lanzamiento comercial.

Referencias: [Supabase Auth](https://supabase.com/docs/guides/auth), [User Management](https://supabase.com/docs/guides/auth/managing-user-data), [firma Android](https://developer.android.com/studio/publish/app-signing) y [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545.html).


## Arranque, estructura y endpoints

```bash
python3 scripts/create-launcher.py  # Genera Tasks-Planner.desktop dentro del proyecto
npm run dev                        # Vista previa nube: misma cuenta que producción
npm run dev:local                  # SQLite privado separado
npm run api                        # Lista endpoints sin conectarse ni leer secretos
npm run check                      # Reglas, sintaxis, build y API local aislada
python3 scripts/check.py --browser --sql
```

El lanzador abre una terminal y sirve solo en `127.0.0.1:8765`. El menú contextual permite consultar endpoints o iniciar el modo privado. No instala accesos fuera del repositorio. Si mueves la carpeta, regenera el lanzador.

Referencias: [arquitectura y carpetas](docs/ARQUITECTURA.md), [API y contratos OpenAPI](docs/api/README.md), [artefactos Android](artifacts/README.md), [verificación de esta entrega](docs/VERIFICACION-2026-10-31.md).

## English summary

**Tasks Planner** is an AI-free personal planner for web and Android: calendar (month/week/year/agenda), recurring events, tasks with dependencies, reminders, notes, ICS import/export and offline editing. Accounts are isolated with Supabase Auth + PostgreSQL row-level security; the web client is framework-free modular JavaScript served by Vercel, and the Android app wraps it in a WebView with native local alarms. Run `npm test` and `python3 scripts/check.py --browser --sql` to verify.

## Licencia

Código bajo licencia [MIT](LICENSE). Las tipografías Inter y Manrope incluidas en `web/fonts/` conservan su licencia SIL OFL.

