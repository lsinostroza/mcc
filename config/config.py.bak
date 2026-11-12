import os
from urllib.parse import quote_plus
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

def get_sqlalchemy_uri():
    # driver = os.getenv("SQL_DRIVER", "ODBC Driver 17 for SQL Server")
    # server = os.getenv("SQL_SERVER")
    # database = os.getenv("SQL_DATA")
    # username = os.getenv("SQL_USER")
    # password = os.getenv("SQL_PASS")

    # if not all([driver, server, database, username, password]):
    #     raise ValueError("Faltan variables de entorno para SQLALCHEMY_DATABASE_URI.")

    # # Reemplazar espacios por + (requerido para la URI)
    # driver_uri = driver.replace(" ", "+")

    # # Contraseña codificada
    # password_encoded = quote_plus(password)


    params = urllib.parse.quote_plus(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=172.16.1.204,1433;"
        "DATABASE=MCC;"
        "UID=mcc;"
        "PWD=fY&39k8B@lsp;"
        "Encrypt=no;"
        "TrustServerCertificate=yes;"
        "TDS_Version=7.3;"
    )

    uri = f"mssql+pyodbc:///?odbc_connect={params}"


    # uri = (
    #     f"mssql+pyodbc://{username}:{password_encoded}@{server}:1433/{database}"
    #     f"?driver={driver_uri}&Encrypt=no&TrustServerCertificate=yes"
    # )

    return uri

