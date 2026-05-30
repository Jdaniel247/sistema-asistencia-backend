from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import psycopg2
import os
from dotenv import load_dotenv

# Carga el archivo .env si estás en tu PC
load_dotenv()

app = FastAPI()

DATABASE_URL = os.getenv("DATABASE_URL")

# Estructura para registrar un empleado nuevo
class EmpleadoPayload(BaseModel):
    cedula: str
    nombre_completo: str
    cargo: str

# Estructura para registrar una asistencia
class AsistenciaPayload(BaseModel):
    cedula: str
    tipo_marcaje: str  # "entrada" o "salida"

@app.get("/")
def inicio():
    return {"mensaje": "API de Asistencia Biométrica funcionando"}

# 1. RUTA NUEVA: Registrar o actualizar un empleado
@app.post("/registrar-empleado")
def registrar_empleado(datos: EmpleadoPayload):
    if not DATABASE_URL:
        raise HTTPException(status_code=500, detail="Falta configurar la base de datos.")

    try:
        conexion = psycopg2.connect(DATABASE_URL)
        cursor = conexion.cursor()

        # Este código inserta el empleado. Si la cédula ya existe, actualiza los datos.
        consulta_sql = """
            INSERT INTO empleados (cedula, nombre_completo, cargo) 
            VALUES (%s, %s, %s)
            ON CONFLICT (cedula) 
            DO UPDATE SET nombre_completo = EXCLUDED.nombre_completo, cargo = EXCLUDED.cargo;
        """
        cursor.execute(consulta_sql, (datos.cedula, datos.nombre_completo, datos.cargo))
        
        conexion.commit()
        cursor.close()
        conexion.close()

        return {
            "status": "éxito", 
            "mensaje": f"Empleado {datos.nombre_completo} ({datos.cargo}) guardado correctamente."
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 2. RUTA EXISTENTE: Registrar la asistencia (Marcaje de huella)
@app.post("/marcar-asistencia")
def registrar_asistencia(datos: AsistenciaPayload):
    if not DATABASE_URL:
        raise HTTPException(status_code=500, detail="Falta configurar la base de datos.")

    try:
        conexion = psycopg2.connect(DATABASE_URL)
        cursor = conexion.cursor()
        
        ahora = datetime.now()
        fecha_actual = ahora.date()
        hora_actual = ahora.time()

        consulta_sql = """
            INSERT INTO asistencia (cedula_empleado, fecha, hora_marcaje, tipo) 
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(consulta_sql, (datos.cedula, fecha_actual, hora_actual, datos.tipo_marcaje))
        
        conexion.commit()
        cursor.close()
        conexion.close()

        return {
            "status": "éxito", 
            "mensaje": f"Asistencia guardada: Cédula {datos.cedula} - {datos.tipo_marcaje}"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))