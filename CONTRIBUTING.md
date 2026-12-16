# Contribuir

Lee README.md y usa datos sintéticos. No incorpores `.env`, claves de firma, bases SQLite, materiales personales o contexto privado.

Ejecuta `npm test`, sintaxis JS, build con configuración pública ficticia y las pruebas de navegador aisladas. Las pruebas SQL requieren PostgreSQL local temporal. No ejecutes scripts administrativos o tests de producción sin ser operador autorizado de ese proyecto.

Las migraciones conservan compatibilidad con los estados existentes y mantienen RLS y permisos explícitos. Los roles nunca se derivan de metadatos editables por el usuario. Ninguna función de administración debe permitir leer planes ajenos o recibir un identificador de usuario que sustituya al titular en operaciones personales.

Se prefieren cambios concretos, verificables y con documentación de límites. No se añaden IA ni servicios de pago de manera implícita. Al contribuir aceptas que tu aporte se distribuya bajo la licencia [MIT](LICENSE) del proyecto.
