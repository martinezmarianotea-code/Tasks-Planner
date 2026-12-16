# Seguridad

Cada cuenta tiene un plan privado. Los roles de aplicación se verifican en PostgreSQL y las tablas de operación tienen permisos explícitos. La interfaz de soporte no adjunta ni abre planes ajenos.

Para reportar un problema, usa Ayuda y soporte en la aplicación y una descripción mínima. No publiques credenciales, datos ajenos o detalles explotables en un issue abierto. No hay todavía un correo externo dedicado de seguridad; debe establecerse antes de una distribución comercial.

Las claves administrativas y de firma pertenecen al `.env` local protegido. Nunca se usan en web, Vercel o el APK. Las pruebas de integración crean únicamente cuentas propias temporales y las limpian incluso si fallan.

No se declara auditoría de penetración completa, cifrado de extremo a extremo ni certificación. Los responsables de infraestructura conservan acceso técnico a los sistemas que operan.
