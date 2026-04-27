import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()

def get_sqlalchemy_uri():
    driver = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
    server = os.getenv("SQL_SERVER")
    database = os.getenv("SQL_DATA")
    username = os.getenv("SQL_USER")
    password = os.getenv("SQL_PASS")

    if not all([driver, server, database, username, password]):
        raise ValueError("Faltan variables de entorno para SQLALCHEMY_DATABASE_URI.")

    # Reemplazar espacios por + (requerido para la URI)
    driver_uri = driver.replace(" ", "+")

    # Contraseña codificada
    password_encoded = quote_plus(password)

    uri = (
        f"mssql+pyodbc://{username}:{password_encoded}@{server}/{database}"
        f"?driver={driver_uri}&TrustServerCertificate=yes"
    )

    return uri

