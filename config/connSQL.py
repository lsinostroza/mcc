import pyodbc
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

def get_connectionSQL():
    try:
        driver = os.getenv("SQL_DRIVER", "ODBC Driver 17 for SQL Server")
        server = os.getenv("SQL_SERVER")
        database = os.getenv("SQL_DATA")
        username = os.getenv("SQL_USER")
        password = os.getenv("SQL_PASS")

        if not all([driver, server, database, username, password]):
            raise ValueError("Faltan variables de entorno para la conexión a SQL Server.")

        connection_string = (
            f"DRIVER={driver};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"UID={username};"
            f"PWD={password};"
            f"Encrypt=no;"
            f"TrustServerCertificate=yes;"
            f"TDS_Version=7.3;"
        )

        return pyodbc.connect(connection_string)

    except Exception as e:
        print(f"Error al conectar a SQL Server: {e}")
        raise

