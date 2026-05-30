from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from datetime import datetime
from zoneinfo import ZoneInfo
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

DATABASE_URL = os.getenv("DATABASE_URL")

class EmpleadoPayload(BaseModel):
    cedula: str
    nombre_completo: str
    cargo: str

class AsistenciaPayload(BaseModel):
    cedula: str
    tipo_marcaje: str 

@app.get("/")
def inicio():
    return {"mensaje": "API de Asistencia Biométrica funcionando"}


# ==========================================
# DASHBOARD VISUAL CON BUSCADOR INTELIGENTE
# ==========================================
@app.get("/dashboard", response_class=HTMLResponse)
def ver_dashboard(
    buscar: str = Query(default=None),
    mes: int = Query(default=None),
    cargo: str = Query(default=None)
):
    if not DATABASE_URL:
        return "<h1>Error: Base de datos no configurada</h1>"

    try:
        conexion = psycopg2.connect(DATABASE_URL)
        cursor = conexion.cursor()

        # Base de la consulta SQL uniendo asistencia y empleados
        consulta_sql = """
            SELECT a.fecha, a.hora_marcaje, a.tipo, e.cedula, e.nombre_completo, e.cargo
            FROM asistencia a
            LEFT JOIN empleados e ON a.cedula_empleado = e.cedula
            WHERE 1=1
        """
        parametros = []

        # FILTRO DE BÚSQUEDA (Por cédula o nombre)
        if buscar:
            consulta_sql += " AND (e.cedula = %s OR e.nombre_completo ILIKE %s)"
            parametros.append(buscar)
            parametros.append(f"%{buscar}%") # El ILIKE con % permite buscar coincidencias parciales

        # Filtrar por Mes
        if mes:
            consulta_sql += " AND EXTRACT(MONTH FROM a.fecha) = %s"
            parametros.append(mes)

        # Filtrar por Cargo/Trabajo
        if cargo and cargo != "Todos":
            consulta_sql += " AND e.cargo = %s"
            parametros.append(cargo)

        # Ordenar por lo más reciente
        consulta_sql += " ORDER BY a.fecha DESC, a.hora_marcaje DESC;"
        
        cursor.execute(consulta_sql, tuple(parametros))
        asistencias = cursor.fetchall()

        # Contadores para las tarjetas informativas
        cursor.execute("SELECT COUNT(*) FROM empleados;")
        total_empleados = cursor.fetchone()[0]

        cursor.close()
        conexion.close()

    except Exception as e:
        return f"<h1>Error al conectar a la base de datos: {str(e)}</h1>"

    # Construir filas de la tabla dinámicamente
    filas_asistencia = ""
    for reg in asistencias:
        fecha = reg[0]
        # Formato de 12 horas AM/PM corregido
        hora = reg[1].strftime('%I:%M:%S %p') if reg[1] else "--:--:--"
        tipo = reg[2].upper()
        cedula = reg[3] if reg[3] else "No registrado"
        nombre = reg[4] if reg[4] else f"Desconocido ({cedula})"
        cargo_emp = reg[5] if reg[5] else "Sin cargo"

        color_tipo = "bg-green-100 text-green-800" if tipo == "ENTRADA" else "bg-orange-100 text-orange-800"

        filas_asistencia += f"""
        <tr class="border-b hover:bg-gray-50">
            <td class="p-3 text-sm text-gray-700 font-medium">{nombre}</td>
            <td class="p-3 text-sm text-gray-600">{cedula}</td>
            <td class="p-3 text-sm text-gray-600">
                <span class="px-2 py-1 text-xs font-semibold bg-indigo-50 text-indigo-600 rounded-md">{cargo_emp}</span>
            </td>
            <td class="p-3 text-sm text-gray-600">{fecha}</td>
            <td class="p-3 text-sm text-gray-600 font-mono">{hora}</td>
            <td class="p-3 text-sm">
                <span class="px-2 py-1 text-xs font-bold rounded-full {color_tipo}">{tipo}</span>
            </td>
        </tr>
        """

    if not filas_asistencia:
        filas_asistencia = '<tr><td colspan="6" class="p-8 text-center text-gray-500">No se encontraron marcajes con los filtros seleccionados.</td></tr>'

    # Listado de meses para el menú desplegable
    meses_opciones = ""
    nombres_meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    for i, name in enumerate(nombres_meses, 1):
        selected = "selected" if mes == i else ""
        meses_opciones += f'<option value="{i}" {selected}>{name}</option>'

    # Lista de cargos para mantener la selección visual
    cargos_lista = ["Todos", "Docente", "Obrero", "Madre Cocinera", "Administrativo", "Vigilante"]
    cargos_opciones = ""
    for c in cargos_lista:
        selected = "selected" if cargo == c else ""
        cargos_opciones += f'<option value="{c}" {selected}>{c}</option>'

    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Panel de Asistencia Biométrica</title>
        <script src="https://cdn.tailwindcss.com"></script>
    </head>
    <body class="bg-slate-100 font-sans antialiased">

        <nav class="bg-indigo-700 text-white shadow-md p-4">
            <div class="max-w-7xl mx-auto flex justify-between items-center">
                <h1 class="text-xl font-bold tracking-wide">⚙️ Sistema de Asistencia Biométrica</h1>
                <span class="bg-indigo-800 px-3 py-1 rounded text-sm font-medium border border-indigo-600">Panel de Control</span>
            </div>
        </nav>

        <main class="max-w-7xl mx-auto p-4 md:p-8">
            
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
                <div class="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
                    <h2 class="text-lg font-bold text-gray-700 mb-4">👥 Registrar Nuevo Personal</h2>
                    <form id="formEmpleado" class="space-y-3">
                        <div>
                            <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Cédula de Identidad</label>
                            <input type="text" id="empCedula" required class="w-full p-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 outline-none text-sm">
                        </div>
                        <div>
                            <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Nombre Completo</label>
                            <input type="text" id="empNombre" required class="w-full p-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 outline-none text-sm">
                        </div>
                        <div>
                            <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Cargo / Función</label>
                            <select id="empCargo" class="w-full p-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 outline-none text-sm bg-white">
                                <option value="Docente">Docente</option>
                                <option value="Obrero">Obrero</option>
                                <option value="Madre Cocinera">Madre Cocinera</option>
                                <option value="Administrativo">Administrativo</option>
                                <option value="Vigilante">Vigilante</option>
                            </select>
                        </div>
                        <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-semibold p-2 rounded-lg text-sm transition">Guardar en Base de Datos</button>
                    </form>
                </div>

                <div class="bg-white p-6 rounded-xl shadow-sm border border-gray-200 flex flex-col justify-between">
                    <div>
                        <h2 class="text-lg font-bold text-gray-700 mb-4">⚡ Simulador de Captahuellas (Marcaje)</h2>
                        <form id="formAsistencia" class="space-y-3">
                            <div>
                                <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Ingresa Cédula (Poner Dedo)</label>
                                <input type="text" id="asistCedula" required placeholder="Ej: 24618258" class="w-full p-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-none text-sm">
                            </div>
                            <div>
                                <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Tipo de Registro</label>
                                <div class="grid grid-cols-2 gap-2">
                                    <label class="flex items-center justify-center p-2 border rounded-lg cursor-pointer hover:bg-gray-50 text-sm font-medium">
                                        <input type="radio" name="tipoMarcaje" value="entrada" checked class="mr-2 text-emerald-600 focus:ring-emerald-500"> Entrada
                                    </label>
                                    <label class="flex items-center justify-center p-2 border rounded-lg cursor-pointer hover:bg-gray-50 text-sm font-medium">
                                        <input type="radio" name="tipoMarcaje" value="salida" class="mr-2 text-orange-600 focus:ring-orange-500"> Salida
                                    </label>
                                </div>
                            </div>
                            <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-semibold p-2 rounded-lg text-sm transition mt-4">Simular Pulso de Huella</button>
                        </form>
                    </div>
                </div>
            </div>

            <div class="bg-white p-5 rounded-xl shadow-sm border border-gray-200 mb-6">
                <h3 class="text-sm font-bold text-gray-600 uppercase mb-3">🔍 Filtro de Asistencia y Auditoría Rápida</h3>
                <form method="GET" action="/dashboard" class="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
                    <div>
                        <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Buscar por Cédula o Nombre</label>
                        <input type="text" name="buscar" value="{buscar if buscar else ''}" placeholder="Ej: 11128681 o Blanca" class="w-full p-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-slate-500 outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Seleccionar Mes</label>
                        <select name="mes" class="w-full p-2 border border-gray-300 rounded-lg text-sm bg-white">
                            <option value="">-- Todos los Meses --</option>
                            {meses_opciones}
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-gray-500 uppercase mb-1">Filtrar por Trabajo</label>
                        <select name="cargo" class="w-full p-2 border border-gray-300 rounded-lg text-sm bg-white">
                            {cargos_opciones}
                        </select>
                    </div>
                    <div>
                        <button type="submit" class="w-full bg-slate-700 hover:bg-slate-800 text-white font-semibold p-2 rounded-lg text-sm transition">Aplicar Filtros</button>
                    </div>
                </form>
            </div>

            <div class="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                <div class="p-5 border-b border-gray-100 bg-gray-50 flex justify-between items-center">
                    <h2 class="font-bold text-gray-700 text-lg">📋 Registro de Entradas y Salidas</h2>
                    <a href="/dashboard" class="text-sm font-semibold text-indigo-600 hover:text-indigo-800 transition">Resetear Filtros</a>
                </div>
                <div class="overflow-x-auto">
                    <table class="w-full text-left border-collapse">
                        <thead>
                            <tr class="bg-slate-50 border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase tracking-wider">
                                <th class="p-3">Nombre Completo</th>
                                <th class="p-3">Cédula</th>
                                <th class="p-3">Cargo / Área</th>
                                <th class="p-3">Fecha</th>
                                <th class="p-3">Hora</th>
                                <th class="p-3">Acción</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filas_asistencia}
                        </tbody>
                    </table>
                </div>
            </div>

        </main>

        <script>
            document.getElementById('formEmpleado').addEventListener('submit', async (e) => {{
                e.preventDefault();
                const cedula = document.getElementById('empCedula').value;
                const nombre_completo = document.getElementById('empNombre').value;
                const cargo = document.getElementById('empCargo').value;

                const res = await fetch('/registrar-empleado', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ cedula, nombre_completo, cargo }})
                }});

                if (res.ok) {{
                    alert('¡Empleado guardado con éxito!');
                    window.location.reload();
                }} else {{
                    alert('Error al guardar empleado');
                }}
            }});

            document.getElementById('formAsistencia').addEventListener('submit', async (e) => {{
                e.preventDefault();
                const cedula = document.getElementById('asistCedula').value;
                const tipo_marcaje = document.querySelector('input[name="tipoMarcaje"]:checked').value;

                const res = await fetch('/marcar-asistencia', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ cedula, tipo_marcaje }})
                }});

                if (res.ok) {{
                    alert('¡Marcaje de huella recibido con éxito!');
                    window.location.reload();
                }} else {{
                    alert('Error al registrar asistencia');
                }}
            }});
        </script>
    </body>
    </html>
    """
    return html_content


# ==========================================
# PROCESAMIENTO DE DATOS (POST)
# ==========================================
@app.post("/registrar-empleado")
def registrar_empleado(datos: EmpleadoPayload):
    if not DATABASE_URL:
        raise HTTPException(status_code=500, detail="Falta configurar la base de datos.")
    try:
        conexion = psycopg2.connect(DATABASE_URL)
        cursor = conexion.cursor()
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
        return {"status": "éxito", "mensaje": f"Empleado {datos.nombre_completo} guardado."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/marcar-asistencia")
def registrar_asistencia(datos: AsistenciaPayload):
    if not DATABASE_URL:
        raise HTTPException(status_code=500, detail="Falta configurar la base de datos.")
    try:
        conexion = psycopg2.connect(DATABASE_URL)
        cursor = conexion.cursor()
        
        zona_ve = ZoneInfo("America/Caracas")
        ahora = datetime.now(zona_ve)
        
        consulta_sql = """
            INSERT INTO asistencia (cedula_empleado, fecha, hora_marcaje, tipo) 
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(consulta_sql, (datos.cedula, ahora.date(), ahora.time(), datos.tipo_marcaje))
        conexion.commit()
        cursor.close()
        conexion.close()
        return {"status": "éxito", "mensaje": "Asistencia guardada."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))