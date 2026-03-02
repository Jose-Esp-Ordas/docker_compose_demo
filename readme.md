# Servicio Flask con Postgres y Redis

Este repositorio contiene una pequeña API construida con Flask que utiliza PostgreSQL para persistencia y Redis para contar visitas. Está orquestada con `docker-compose` para desarrollo y despliegue local.

**Estructura principal**
- `app/` - código de la aplicación (incluye `main.py` y `requirements.txt`).
- `docker-compose.yml` - definición de servicios: `api`, `db` (Postgres) y `redis`.

## Requisitos
- Docker y Docker Compose (para ejecución con contenedores).
- Alternativamente, Python 3.11+ y un entorno virtual si se quiere ejecutar localmente sin Docker.

## Variables de entorno necesarias
Para ejecutar con `docker-compose` es necesario definir las variables usadas por Postgres en el entorno (por ejemplo en un archivo `.env`):

```
POSTGRES_USER=<postgres>
POSTGRES_PASSWORD=<postgres>
POSTGRES_DB=<app_db>
```

La aplicación usa además internamente las siguientes variables (configuradas automáticamente por `docker-compose` cuando se usa el fichero provisto):
- `DATABASE_URL` (conectará a Postgres)
- `REDIS_HOST` (host del servicio Redis)

## Inicio rápido (Docker Compose)

1. Construir y levantar todos los servicios:

```bash
docker-compose up --build -d
```

2. Ver logs del servicio API:

```bash
docker-compose logs -f api
```

3. Acceder a la API (por defecto expone el puerto 8000):

```
http://localhost:8000/
```

La aplicación esperará a que la base de datos responda, creará la tabla `Users` y añadirá un usuario de prueba si la tabla está vacía.

## Endpoints disponibles

- `GET /` : Mensaje de bienvenida y listado de servicios.
- `GET /health` : Revisa conexión a Postgres y a Redis.
- `GET /visits` : Devuelve el contador de visitas (almacenado en Redis).
- `GET /users` : Lista usuarios almacenados en Postgres.
- `POST /users` : Crea un usuario. Body JSON requerido:

```json
{
  "nombre": "Nombre",
  "correo": "correo@ejemplo.com",
  "direccion": "Calle 123",
  "telefono": 1234567890,
  "password": "secreto"
}
```

Nota: la API valida campos comunes (correo, longitud de password, teléfono) y retorna errores 400 si faltan o son inválidos.

## Ejemplos de uso (curl)

```bash
curl http://localhost:8000/
curl http://localhost:8000/health
curl http://localhost:8000/visits
curl http://localhost:8000/users

curl -X POST -H "Content-Type: application/json" \
  -d '{"nombre":"Ana","correo":"ana@ejemplo.com","direccion":"C/ Falsa 123","telefono":1234567890,"password":"secreto"}' \
  http://localhost:8000/users
```
