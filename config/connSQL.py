import pyodbc
import os
from dotenv import load_dotenv

load_dotenv()

def get_connectionSQL():
    server = os.getenv("SQL_SERVER")
    database = os.getenv("SQL_DATA")
    username = os.getenv("SQL_USER")
    password = os.getenv("SQL_PASS")

    if not all([server, database, username, password]):
        raise ValueError("Faltan variables de entorno esenciales para la conexión a SQL Server.")

    # Lista de drivers candidatos en orden de preferencia
    drivers_candidatos = [
        os.getenv("SQL_DRIVER"),  # El que venga forzado en el .env (si existe)
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server"
    ]

    # Filtrar nulos si SQL_DRIVER no está definido en el .env
    drivers_candidatos = [d for d in drivers_candidatos if d]

    ultimo_error = None

    for driver in drivers_candidatos:
        if not driver.startswith("{"):
            driver_fmt = f"{{{driver}}}"
        else:
            driver_fmt = driver

        connection_string = (
            f"DRIVER={driver_fmt};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"UID={username};"
            f"PWD={password};"
            f"Encrypt=No;"
            f"TrustServerCertificate=yes;"
        )

        try:
            conn = pyodbc.connect(connection_string)
            # Si conecta con éxito, retorna la conexión de inmediato
            return conn
        except Exception as e:
            ultimo_error = e
            continue  # Prueba con el siguiente driver de la lista

    # Si ninguno de los drivers funcionó, lanza el error acumulado
    print(f"Error crítico: Ningún driver ODBC pudo conectar a SQL Server. Último error: {ultimo_error}")
    raise ultimo_error
    
    