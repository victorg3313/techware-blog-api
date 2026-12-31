# TECHWARE Blog API

API REST construida con **FastAPI** y **SQLAlchemy** para el blog de TECHWARE. Este proyecto maneja usuarios, artículos (públicos y borradores), categorías, etiquetas y comentarios, con seguridad mediante tokens JWT, permisos por rol (RBAC), caché en memoria con invalidación automática y protección contra abusos (Rate Limiting `429`).

> **¿Qué es una API REST en palabras simples?** Es como un "mesero" entre una aplicación (por ejemplo, una página web o app móvil) y la base de datos. Tú le envías una petición (como "dame los artículos publicados" o "inicia sesión") y la API responde con datos en formato JSON y un código de estado (como `200` todo bien, `401` no autenticado, `403` sin permiso, `404` no encontrado o `429` demasiadas peticiones).

---

## Tabla de contenidos
1. [Instalación y comandos (paso a paso)](#1-instalación-y-comandos)
2. [Arquitectura y decisiones de stack](#2-arquitectura-y-decisiones-de-stack)
3. [JWT, protección de borradores (`draft`) y errores uniformes](#3-jwt-protección-de-borradores-draft-y-errores-uniformes)
4. [Bugs reales encontrados y cómo se resolvieron](#4-bugs-reales-encontrados-y-cómo-se-resolvieron)
5. [Evidencia del reto extra (Rate Limiting y Caché)](#5-evidencia-del-reto-extra-rate-limiting-y-caché)
6. [Guía rápida de pruebas (Swagger y Postman)](#6-guía-rápida-de-pruebas-swagger-y-postman)

---

## 1. Instalación y comandos

### Requisitos previos
- Tener instalada **Python 3.10+** (en macOS/Linux se suele invocar con `python3`).
- Tener **Git** para clonar o subir cambios.
- Un editor como **VS Code**.

### Paso a paso desde cero
1. **Crear y activar el entorno virtual (`venv`)**  
   Un entorno virtual es una "caja aislada" para que las librerías de este proyecto no choquen con otros proyectos de tu computadora.
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
   *(Sabrás que está activo porque verás `(venv)` al inicio de tu terminal).*

2. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar variables de entorno**  
   Copia el archivo de ejemplo `.env.example` a `.env`. Ahí viven configuraciones sensibles (como la llave secreta para firmar tokens o la URL de la base de datos).
   ```bash
   cp .env.example .env
   ```

4. **Poblar la base de datos con datos iniciales (Seed)**  
   Este comando crea las tablas si no existen e inserta usuarios, categorías, etiquetas, artículos (publicados y borrador) y un comentario de ejemplo. Si ya existen usuarios, omite la carga para no duplicar.
   ```bash
   python -m app.seed
   ```

5. **Levantar el servidor en modo desarrollo**
   ```bash
   uvicorn app.main:app --reload
   ```

### URLs útiles una vez encendido
- **Health Check (¿está vivo el servidor?):** `http://127.0.0.1:8000/api/health`
- **Documentación interactiva (Swagger / OpenAPI):** `http://127.0.0.1:8000/api/docs`
- **Documentación alternativa (ReDoc):** `http://127.0.0.1:8000/api/redoc`

### Usuarios de prueba creados por el Seed
| Rol | Correo | Contraseña | Para qué sirve |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@techware.dev` | `Admin1234!` | Administrar categorías/etiquetas y gestionar cualquier post o comentario. |
| **Author** | `author@techware.dev` | `Author1234!` | Crear artículos y editar/eliminar **solo** sus propios artículos. |
| **User** | `user@techware.dev` | `User1234!` | Leer contenido público y comentar (no puede crear posts ni taxonomías). |

---

## 2. Arquitectura y decisiones de stack

### Estructura del proyecto
```text
techware-blog-api/
├── app/
│   ├── api/v1/          # Endpoints (auth, posts, taxonomies)
│   ├── core/            # Base de datos, seguridad JWT, caché, rate limiter, excepciones
│   ├── models/          # Modelos SQLAlchemy (User, Post, Category, Tag, Comment)
│   ├── schemas/         # Esquemas Pydantic (validación de entrada/salida)
│   ├── utils/           # Utilidades (por ejemplo, generación de slugs)
│   ├── main.py          # Punto de entrada de FastAPI, CORS, middlewares y handlers
│   └── seed.py          # Datos iniciales de prueba
├── docs/                # Colección de Postman exportada
├── .env.example         # Plantilla de variables de entorno
├── .gitignore           # Exclusiones de Git (.env, venv/, *.db)
└── requirements.txt     # Dependencias fijadas
```

### ¿Por qué se eligió este stack?
- **FastAPI:** Permite validar datos automáticamente con Pydantic, genera documentación OpenAPI/Swagger sin esfuerzo extra y mantiene un rendimiento alto.
- **SQLAlchemy:** Facilita modelar relaciones (como posts con etiquetas o comentarios por usuario) y permite cambiar de **SQLite** (ideal para arrancar local sin instalar motores) a **PostgreSQL** en producción ajustando `DATABASE_URL`.

### ¿Qué se descartó y por qué?
- **Microservicios:** Para el alcance de un blog añadirían latencia, despliegues múltiples y complejidad operativa innecesaria.
- **ORMs pesados o sin control de sesión:** Se prefirió un patrón explícito con `get_db()` para cerrar conexiones de forma predecible.

### Seguridad en el repositorio
- `.env`, `venv/` y archivos `*.db` están excluidos en `.gitignore` para evitar filtrar secretos, archivos locales pesados o bases de datos de desarrollo.

---

## 3. JWT, protección de borradores (`draft`) y errores uniformes

### Autenticación con JWT (`HS256`)
1. El usuario envía `email` y `password` a `POST /api/v1/auth/login`.
2. El servidor verifica la contraseña contra su hash (`bcrypt`).
3. Si es válida, firma un **JWT** con `sub` (ID del usuario), `role` y expiración (`exp`).
4. En peticiones protegidas, el cliente envía `Authorization: Bearer <token>`. Se usa `HTTPBearer(auto_error=False)` para que el candado funcione bien en Swagger y los fallos pasen por el formato uniforme de error.

### RBAC (Roles) y propiedad de recursos
- **Rol por defecto al registrarse:** `POST /api/v1/auth/register` siempre asigna `user` para evitar escalada de privilegios desde el registro.
- **Permisos por rol:**
  - `GET` de posts, categorías, etiquetas y comentarios: público.
  - `POST/PUT/DELETE` de categorías y etiquetas: solo `admin` (`403` si no lo es).
  - `POST` de posts: `author` o `admin`.
  - `PUT/DELETE` de posts: `admin` en cualquiera; `author` **solo** en los suyos (`403` si intenta tocar uno ajeno).
  - `PUT/DELETE` de comentarios: `admin` en cualquiera; el dueño del comentario **solo** en el suyo (`403` si no lo es).

### Protección de borradores (`draft`)
- **Listado (`GET /api/v1/posts`):** Si la petición es anónima o de un `user`, solo se devuelven artículos con `status = published`.
- **Detalle (`GET /api/v1/posts/{id_or_slug}`):** Si un artículo es `draft` y quien consulta no es el autor dueño ni `admin`, se responde **`404`** (en lugar de filtrar que existe un borrador privado).

### Formato uniforme de errores
Todas las respuestas de error siguen la misma estructura (sin exponer stack traces):
```json
{
  "error": {
    "code": "FORBIDDEN",
    "message": "No tienes permisos para realizar esta acción."
  }
}
```
Códigos HTTP cubiertos: `400`, `401`, `403`, `404`, `422`, `429` y `500`.

---

## 4. Bugs reales encontrados y cómo se resolvieron

1. **Dependencia faltante en el entorno (`slowapi`)**
   - *Qué pasó:* Al integrar el Rate Limiter, el editor reportaba imports no resueltos porque `slowapi` no estaba instalado dentro del `venv` activo.
   - *Solución:* Se verificó el intérprete activo `(venv)`, se instaló `slowapi` y se actualizó `requirements.txt`.

2. **Error `500` dentro del manejador de `RateLimitExceeded`**
   - *Qué pasó:* Al probar el límite en `/api/v1/auth/login`, los primeros intentos devolvieron `401`, pero el 6to cayó en `500` por intentar leer un atributo inexistente en la excepción de `slowapi`.
   - *Solución:* Se ajustó `rate_limit_handler` en `app/main.py` para devolver explícitamente `JSONResponse(status_code=429, content={"error": {"code": "TOO_MANY_REQUESTS", ...}}, headers={"Retry-After": "60"})`.

---

## 5. Evidencia del reto extra (Rate Limiting y Caché)

### Rate Limiting (`429 Too Many Requests`)
- `POST /api/v1/auth/login`: `5/minute` por IP (ayuda a frenar fuerza bruta).
- `POST /api/v1/posts/{post_id}/comments`: `10/minute` por IP (ayuda a frenar spam).

Prueba rápida en terminal:
```bash
for i in {1..6}; do
  echo "Intento $i:"
  curl -i -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"user@techware.dev","password":"wrong"}' | head -n 12
done
```
Resultado esperado al exceder el límite: `HTTP/1.1 429 Too Many Requests`, cabecera `retry-after: 60` y el JSON uniforme con `TOO_MANY_REQUESTS`.

### Caché con invalidación (`TTLCache`)
- Los listados públicos de `GET /api/v1/posts` se guardan en `posts_cache` con TTL para reducir consultas repetidas.
- Cada vez que se crea, edita o elimina un post, categoría o etiqueta, se ejecuta `posts_cache.invalidate_prefix("posts:")` para evitar servir datos desactualizados.

---

## 6. Guía rápida de pruebas (Swagger y Postman)

- **Colección exportada:** `docs/TECHWARE_Blog_API.postman_collection.json` (incluye variables `base_url` y `token`).
- **Flujo recomendado:**
  1. Probar `GET /api/health` (`200`).
  2. Probar `GET /api/v1/posts` sin token (`200`, solo publicados).
  3. Intentar `GET /api/v1/posts/borrador-optimizacion-indices-sql` sin token (`404`).
  4. Hacer login con `author@techware.dev`, guardar el token y probar `POST /api/v1/categories` (`403`).
  5. Hacer login con `admin@techware.dev` para operaciones administrativas.

