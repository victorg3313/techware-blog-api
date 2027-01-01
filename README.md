# TECHWARE Blog API

Esta es mi API para el blog de TECHWARE. Con ella se pueden registrar usuarios, iniciar sesión, publicar artículos (o guardarlos como borrador), organizarlos por categorías y etiquetas, y comentar.

Está hecha con **FastAPI** y **SQLAlchemy**. Usa tokens JWT para la sesión, permisos según el rol, caché para las lecturas y un límite de peticiones para frenar abusos.

## Contenido
1. [Cómo correrlo](#1-cómo-correrlo)
2. [Cómo llegué a esta solución](#2-cómo-llegué-a-esta-solución)
3. [Qué puede hacer cada rol](#3-qué-puede-hacer-cada-rol)
4. [Endpoints](#4-endpoints)
5. [Seguridad](#5-seguridad)
6. [Problemas que me encontré](#6-problemas-que-me-encontré)
7. [Reto extra: límite de peticiones y caché](#7-reto-extra-límite-de-peticiones-y-caché)
8. [Cómo probarlo](#8-cómo-probarlo)

---

## 1. Cómo correrlo

Necesitas **Python 3.10 o superior** y **Git**.

**1. Clonar el proyecto**
```bash
git clone https://github.com/victorg3313/techware-blog-api.git
cd techware-blog-api
```

**2. Crear y activar el entorno virtual** (sirve para que las librerías de este proyecto no se mezclen con las de otros)
```bash
# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# Windows (PowerShell)
python -m venv venv
venv\Scripts\Activate.ps1
```

**3. Instalar las dependencias**
```bash
pip install -r requirements.txt
```

**4. Crear el archivo `.env`**
```bash
cp .env.example .env
```

| Variable | Para qué sirve |
| :--- | :--- |
| `APP_NAME` | Nombre de la aplicación |
| `ENV` | Entorno (`development`) |
| `DATABASE_URL` | Dónde está la base de datos |
| `JWT_SECRET_KEY` | Clave para firmar los tokens. **Es obligatoria** y en producción debe ser larga y secreta |
| `JWT_ALGORITHM` | Algoritmo del token (`HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Cuántos minutos dura la sesión |
| `CORS_ORIGINS` | Qué páginas web pueden llamar a la API |

**5. Cargar los datos de prueba**
```bash
python -m app.seed
```
Crea las tablas y agrega usuarios, categorías, etiquetas, dos artículos publicados, un borrador y un comentario. Si ya hay usuarios, no hace nada para no duplicar datos.

**6. Levantar el servidor**
```bash
uvicorn app.main:app --reload
```

Ya encendido:
- Estado del servidor: `http://127.0.0.1:8000/api/health`
- Documentación interactiva (Swagger): `http://127.0.0.1:8000/api/docs`
- ReDoc: `http://127.0.0.1:8000/api/redoc`

### Usuarios de prueba
| Rol | Correo | Contraseña |
| :--- | :--- | :--- |
| Admin | `admin@techware.dev` | `Admin1234!` |
| Author | `author@techware.dev` | `Author1234!` |
| User | `user@techware.dev` | `User1234!` |

---

## 2. Cómo llegué a esta solución

### Por qué estas herramientas
- **FastAPI:** revisa solo que los datos que llegan estén bien y genera la documentación Swagger automáticamente. Así me pude concentrar en las reglas del blog.
- **SQLAlchemy:** me permite manejar las tablas y sus relaciones desde Python.
- **SQLite:** el blog tiene datos muy relacionados (un artículo tiene autor, categoría, etiquetas y comentarios), así que una base relacional era lo natural. SQLite además no necesita instalar un servidor, por lo que cualquiera puede probar el proyecto rápido. Para producción usaría PostgreSQL, cambiando `DATABASE_URL` e instalando su driver (todavía no lo he probado).

### Qué descarté
- **Microservicios:** para un blog de este tamaño solo complicaban el despliegue.
- **Una base de datos no relacional:** habría tenido que cuidar a mano las relaciones entre los datos.

### Cómo está organizado
```text
app/
├── api/v1/     # Los endpoints (auth, users, posts, comments, taxonomías)
├── core/       # Base de datos, seguridad, caché, límite de peticiones y errores
├── models/     # Las tablas
├── schemas/    # Validación de lo que entra y sale
├── utils/      # Utilidades, como generar los slugs
├── main.py     # Arranque de la aplicación y CORS
└── seed.py     # Datos de prueba
docs/           # Colección de Postman
```
Lo separé así para que cada cosa tenga su lugar y sea fácil encontrarla.

### Modelo de datos
- Un **usuario** tiene muchos artículos y muchos comentarios.
- Un **artículo** tiene un autor, puede tener una categoría, varias etiquetas y varios comentarios.
- Una **etiqueta** puede estar en varios artículos.

---

## 3. Qué puede hacer cada rol

| Acción | Sin sesión | User | Author | Admin |
| :--- | :---: | :---: | :---: | :---: |
| Leer artículos publicados | Sí | Sí | Sí | Sí |
| Ver borradores | No | No | Solo los suyos | Todos |
| Comentar | No | Sí | Sí | Sí |
| Editar o borrar comentarios | No | Los suyos | Los suyos | Todos |
| Crear artículos | No | No | Sí | Sí |
| Editar o borrar artículos | No | No | Los suyos | Todos |
| Administrar categorías y etiquetas | No | No | No | Sí |
| Ver y editar su perfil | No | Sí | Sí | Sí |

Quien se registra siempre entra como `user`, para que nadie pueda darse permisos de más.

---

## 4. Endpoints

| Método y ruta | Qué hace |
| :--- | :--- |
| `POST /api/v1/auth/register` | Crear una cuenta |
| `POST /api/v1/auth/login` | Iniciar sesión y obtener el token |
| `GET /api/v1/auth/me` | Ver quién tiene la sesión |
| `GET, PATCH /api/v1/users/me` | Ver mi perfil o cambiar mi nombre |
| `GET /api/v1/users/{id}` | Ver un perfil (solo el propio, o cualquiera si eres admin) |
| `GET, POST /api/v1/posts` | Listar o crear artículos |
| `GET /api/v1/posts/{id_o_slug}` | Ver un artículo |
| `PUT, DELETE /api/v1/posts/{id}` | Editar o borrar un artículo |
| `GET, POST /api/v1/posts/{id}/comments` | Ver o crear comentarios |
| `PUT, DELETE /api/v1/comments/{id}` | Editar o borrar un comentario |
| `GET, POST /api/v1/categories` y `/api/v1/tags` | Listar o crear |
| `PUT, DELETE /api/v1/categories/{id}` y `/api/v1/tags/{id}` | Editar o borrar |
| `GET /api/health` | Revisar que el servidor funciona |

El listado de artículos acepta `page`, `limit`, `q` (buscar texto), `category`, `tag` y `status` (`draft` o `published`). La respuesta incluye `page`, `limit`, `total` y `totalPages`.

```text
GET /api/v1/posts?page=1&limit=10&category=backend&status=published
```

---

## 5. Seguridad

### Inicio de sesión
1. El usuario manda su correo y contraseña.
2. La contraseña se compara con el hash guardado (`bcrypt`). Nunca se guarda en texto plano.
3. Si es correcta, se genera un token JWT con su ID, su rol y una fecha de expiración.
4. En las rutas protegidas se manda como `Authorization: Bearer <token>`.

### Permisos
Primero se revisa que el token sea válido (`401` si no). Después se revisa el rol y si el recurso es suyo (`403` si no le corresponde).

### Borradores
Si alguien pide un borrador que no puede ver, la API responde `404` y no `403`, para no revelar que existe. Esto aplica al detalle del artículo y a sus comentarios.

### Errores
Todos tienen la misma forma y no muestran detalles internos del servidor:
```json
{
  "error": {
    "code": "FORBIDDEN",
    "message": "No puedes ver este perfil."
  }
}
```
Códigos usados: `400`, `401`, `403`, `404`, `422`, `429` y `500`.

### Repositorio
El archivo `.env`, los entornos virtuales y las bases de datos locales están en `.gitignore`.

---

## 6. Problemas que me encontré

### Un autor podía ver borradores de otros
- **Qué pasaba:** revisando el código antes de entregar, salió que el listado solo escondía los borradores a visitantes y usuarios normales. Un `author` veía los de todos. Los comentarios de un borrador tampoco estaban protegidos.
- **Cómo lo arreglé:** el listado de un autor ahora muestra lo publicado y sus propios borradores, y los comentarios usan la misma regla que el artículo.

### Un comentario de puros espacios tiraba un error `500`
- **Qué pasaba:** al agregar la validación, el manejador de errores intentaba convertir a JSON el error interno completo y fallaba.
- **Cómo lo arreglé:** ahora solo devuelve el campo, el mensaje y el tipo de error. La respuesta correcta es `422`.

### El límite de peticiones respondía `500`
- **Qué pasaba:** en el login, los primeros intentos daban `401`, pero el sexto fallaba con `500` porque el manejador leía un dato que la excepción de `slowapi` no tiene.
- **Cómo lo arreglé:** cambié el manejador para que responda `429` con su mensaje y la cabecera `Retry-After`.

### Faltaba `slowapi` en el entorno
- **Qué pasaba:** al agregar el límite de peticiones, el editor marcaba los imports como no encontrados.
- **Cómo lo arreglé:** revisé que el entorno virtual correcto estuviera activo, instalé la librería y actualicé `requirements.txt`.

---

## 7. Reto extra: límite de peticiones y caché

Implementé dos de los tres mecanismos.

### Límite de peticiones
- Login: **5 por minuto** por IP, contra ataques de fuerza bruta.
- Crear comentarios: **10 por minuto** por IP, contra el spam.

Resultados obtenidos en local:
```text
6 intentos de login con contraseña mala: 401, 401, 401, 401, 401, 429
Cabecera en el último intento:           retry-after: 60
11 comentarios seguidos:                 201 (diez veces), 429
```

Para repetir la prueba del login (macOS / Linux), con el servidor encendido:
```bash
for i in {1..6}; do
  curl -s -o /dev/null -w "Intento $i: %{http_code}\n" \
    -X POST http://127.0.0.1:8000/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"user@techware.dev","password":"incorrecta"}'
done
```

### Caché
Los listados públicos y el detalle (por slug) de artículos publicados se guardan 60 segundos en memoria. Al crear, editar o borrar artículos, categorías o etiquetas se limpia la caché, así no se ven datos viejos.

Prueba realizada: se pidió un artículo publicado (`200`), un admin lo pasó a borrador y al pedirlo otra vez sin sesión respondió `404`.

**Limitación:** la caché y el límite viven en la memoria del servidor. Si hubiera varios servidores, usaría Redis.

---

## 8. Cómo probarlo

La colección de Postman está en `docs/TECHWARE_Blog_API.postman_collection.json`. Después de hacer login, copia el `access_token` en la variable `token`. Todos los endpoints también se pueden probar desde Swagger.

Un recorrido rápido:
1. `GET /api/health` responde `200`.
2. `GET /api/v1/posts` sin token solo muestra artículos publicados.
3. `GET /api/v1/posts/borrador-optimizacion-indices-sql` sin token responde `404`.
4. Login con `author@techware.dev` e intentar crear una categoría: responde `403`.
5. Login con `admin@techware.dev` para las tareas de administración.
