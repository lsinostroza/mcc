import os
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

def get_sqlalchemy_uri():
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

    # Filtrar nulos
    drivers_candidatos = [d for d in drivers_candidatos if d]

    # Seleccionamos el primer driver disponible o el configurado por defecto
    driver = drivers_candidatos[0]

    if not driver.startswith("{"):
        driver_fmt = f"{{{driver}}}"
    else:
        driver_fmt = driver

    params = urllib.parse.quote_plus(
        f"DRIVER={driver_fmt};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={username};"
        f"PWD={password};"
        f"Encrypt=No;"
        f"TrustServerCertificate=yes;"
        f"TDS_Version=7.3;"
    )

    return f"mssql+pyodbc:///?odbc_connect={params}"
    
