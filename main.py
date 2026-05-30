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

class AsistenciaPayload(BaseModel):
    cedula: str
    tipo_marcaje: str  # "entrada" o "salida"

@app.get("/")
def inicio():
    return {"mensaje": "API de Asistencia Biométrica funcionando"}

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