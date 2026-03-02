import os
from time import sleep
from flask import Flask, jsonify, request
import psycopg2
import redis

app = Flask(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_HOST = os.getenv("REDIS_HOST")

def wait_for_db(attempts = 20):    
    for _ in range(attempts):
        try:
            conn = psycopg2.connect(DATABASE_URL)
            conn.close()
            return
        except Exception:
            sleep(1)
    raise RuntimeError("DB no respondio, esta muerta!")


def create_db():
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    sql = "Create table if not exists Users(id SERIAL PRIMARY KEY, " \
    "nombre VARCHAR, correo VARCHAR, direccion VARCHAR," \
    "telefono BIGINT, password VARCHAR);"
    cur.execute(sql)
    ## Crear usuario prueba
    cur.execute("SELECT COUNT(*) FROM Users;")
    if not cur.fetchone()[0]:
        cur.execute("INSERT INTO Users(nombre, correo, direccion, telefono, password)" \
        " VALUES ('Juan Pérez', 'juan@ejemplo.com', 'Calle 123', 1234567890, 'password123');")
    conn.commit()
    cur.close()
    conn.close()


def add_visit():
    r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)
    count = r.incr("visits") 


@app.get("/")
def home():
    add_visit()
    return jsonify({
        "message":"Hola desde Flask",
        "services": {
            "/health": "Verifica la salud de la aplicacion",
            "/visits":"Cuenta las visistas usando redis",
            "/users":"Endpoint de ejemplo para crear un usuario en la base de datos"
        }
    })


@app.get("/health")
def health():
    try:
        # Verificar conn db
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("SELECT NOW();")
        now = cur.fetchone()[0]
        cur.close()
        
        # Verificar conn redis
        r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)
        pong = r.ping()

        return jsonify({
            "status": "ok",
            "database_time" : str(now),
            "redis_ping" : pong
        })
    
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

    
@app.get("/visits")
def visits():
    try:
        r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)
        count = r.get("visits")
        return jsonify({
            "visits" : int(count)
        })

    except Exception as e:
        return jsonify({
            "error": "No se pudo acceder"
        }), 500
    

@app.get("/users")
def get_users():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("SELECT * FROM Users;")
        users = cur.fetchall()
        cur.close()
        conn.close()
        
        add_visit()
        
        data = []
        for user in users:
            user = list(user)
            data.append({
                "id": user[0],
                "nombre": user[1],
                "correo": user[2],
                "direccion": user[3],
                "telefono": user[4],
            })
        return jsonify({"users": data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.post("/users")
def add_user():
    try:
        datos_usuario = request.get_json()
        
        # Validar datos
        try:
            required_fields = ["nombre", "correo", "direccion", "telefono", "password"]
            for field in required_fields:
                if field not in datos_usuario:
                    return jsonify({"error": f"Falta el campo: {field}"}), 400
                if field == "correo" and "@" not in datos_usuario[field]:
                    return jsonify({"error": "El campo 'correo' debe ser una dirección de correo válida"}), 400
                if datos_usuario[field] == "" or datos_usuario[field] is None or (isinstance(datos_usuario[field], str) and datos_usuario[field].strip() == ""):
                    return jsonify({"error": f"El campo '{field}' no puede estar vacío"}), 400
                if field == "telefono" and not isinstance(datos_usuario[field], int) and len(datos_usuario[field]) != 10:
                    return jsonify({"error": "El campo 'telefono' debe ser un número entero de 10 dígitos"}), 400
                if field == "password" and len(datos_usuario[field]) > 10:
                    return jsonify({"error": "El campo 'password' no puede tener más de 10 caracteres"}), 400
                if field == "password" and len(datos_usuario[field]) < 6:
                    return jsonify({"error": "El campo 'password' debe tener al menos 6 caracteres"}), 400
                

                
        except Exception as e:
            return jsonify({"error": "Datos de usuario no válidos"}), 400
        
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM Users WHERE correo = %s;", (datos_usuario["correo"],))
        if cur.fetchone()[0] > 0:
            return jsonify({"error": "El correo ya está registrado"}), 400
        cur.execute("SELECT COUNT(*) FROM Users WHERE telefono = %s;", (datos_usuario["telefono"],))
        if cur.fetchone()[0] > 0:
            return jsonify({"error": "El teléfono ya está registrado"}), 400
        sql = "INSERT INTO Users(nombre, correo, direccion, telefono, password) VALUES (%s, %s, %s, %s, %s);"
        cur.execute(sql, (datos_usuario["nombre"], datos_usuario["correo"], datos_usuario["direccion"], datos_usuario["telefono"], datos_usuario["password"]))
        conn.commit()
        cur.close()
        conn.close()

        add_visit()
        
        return jsonify({"message": f"Usuario: {datos_usuario['nombre']} agregado exitosamente"}), 201
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    

if __name__ == "__main__":
    wait_for_db()
    create_db()
    app.run(host="0.0.0.0", port=8000)
