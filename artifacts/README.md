# Artefactos de distribución

| Carpeta | Contenido |
| --- | --- |
| `android/release/` | APK firmado de distribución, checksum e información de firma auxiliar |
| `android/debug/` | APK de desarrollo y sus archivos auxiliares |

Los binarios no se versionan ni se incluyen en el build web. La firma privada sigue únicamente en `.env`; no se guarda en esta carpeta. Los intermedios y la firma histórica de desarrollo permanecen en `android/build/`, ignorado.

- Desarrollo: `bash android/build.sh`
- Distribución: `python3 scripts/android-release.py`
- Publicación del APK firmado: `python3 scripts/publish-android.py`
- Comprobación de descarga y firma: `python3 tests/distribution_check.py`

Los scripts calculan las rutas desde el repositorio. No copiar APK manualmente a la raíz. La descarga pública se define en `web/release.json`, con URL ligada al hash del archivo.
