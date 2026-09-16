from pathlib import Path
from io import BytesIO
from datetime import datetime
import re
import logging
import hashlib
import pyodbc   # Asegúrate que get_connectionSQL devuelve una conexión pyodbc
from config.connSQL import get_connectionSQL

# Config de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

# Ruta UNC (ajusta si es necesario)
RAIZ = Path(r"\\birumen\Cedibles\guias")

#RAIZ = Path(r"C:\\sapb1-py\imagenes_descargadas")

# Extensiones permitidas
EXTENSIONES = {".pdf"}

def calcular_hash(imagen_bytes: bytes) -> bytes:
    """
    Devuelve digest SHA-256 (32 bytes) para detectar duplicado por contenido.
    """
    return hashlib.sha256(imagen_bytes).digest()

def insertar_imagen(cursor, nombre: str, folio: str,
                    imagen_bytes: bytes) -> bool:
    """
    Inserta imagen en SQL Server si no existe duplicado.
    Dedupe por (Nombre, Folio) y opcionalmente por Hash.
    Retorna True si insertó, False si omitió (duplicado).
    """
    # Verificación de duplicado por llave (ajusta según tu lógica)
    #    SELECT COUNT(*)
    #    FROM dbo.ImagenProductos
    #    WHERE Nombre = ? AND Tipo = ? AND Carpeta = ?
    #
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM dbo.DocumentosPDF
        WHERE Nombre = ? or folio = ?
        """,
        (nombre, folio)

    )

    existe = cursor.fetchone()[0]
    if existe > 0:
        logging.info(f"Omitido por llave: {nombre} en GUIAS")
        return False

    # Verificación por hash (contenido), si se usa
    #if img_hash is not None:
    #    cursor.execute(
    #        "SELECT COUNT(*) FROM dbo.ImagenProductos WHERE Hash = ?",
    #        (pyodbc.Binary(img_hash),)
    #    )
    #    if cursor.fetchone()[0] > 0:
    #        logging.info(f"Omitido por contenido (hash): {nombre}{extension} en {carpeta}")
    #        return False

    # Inserción
    cursor.execute(
        """
        INSERT INTO dbo.DocumentosPDF (Nombre, Tipo, Folio, ImagenPDF, FechaCarga)
        VALUES (?, 'GUIA', ?, ?, GETDATE())
        """,
        (nombre, folio, pyodbc.Binary(imagen_bytes))
    )   

    logging.info(f"Insertado: {nombre} en GUIAS")
    return True

def cargar_imagenes_desde_directorio(raiz: Path):
    """
    Recorre el árbol y carga las imágenes binarias en SQL Server
    Maneja transacciones, permisos y errores de lectura.
    """
    if not raiz.exists():
        print(f"No se puede acceder a: {raiz}")
        return

    insertadas = 0
    omitidas = 0
    errores = 0

    conn = None
    cursor = None

    # Obtenemos el año y mes actual
    ahora = datetime.now()
    anio_actual = ahora.year
    mes_actual = ahora.month

    idx=0

    try:
        conn = get_connectionSQL()
        cursor = conn.cursor()
        conn.autocommit = False  # Usar transacción explícita

        for file in raiz.rglob("*"):
            try:
                if not file.is_file():
                    continue

                ext = file.suffix.lower()
                if ext not in EXTENSIONES:
                    continue


                # 1. Obtenemos el timestamp de la última modificación del archivo
                timestamp_modificacion = file.stat().st_mtime

                # 2. Lo convertimos a un objeto datetime legible
                fecha_archivo = datetime.fromtimestamp(timestamp_modificacion)

                # 3. Validamos si coincide el año y el mes actual
                if fecha_archivo.year == anio_actual and fecha_archivo.month == mes_actual:
                    
                    nombre_base = file.stem # Nombre completo del archivo sin extensión
                    nombre = nombre_base.strip()  # Nombre completo sin extensión y sin espacios al inicio/final
                    folio_cedible = nombre_base.split()[-1]  # Última palabra como folio

                    idx += 1

                    logging.info(f"Procesando {idx}: {file} | Nombre: {nombre} | Folio: {folio_cedible} | Fecha: {fecha_archivo}")

                    # Leer bytes del archivo (imagen binaria)
                    try:
                        imagen_bytes = file.read_bytes()
                    except PermissionError:
                        logging.warning(f"[Aviso] Sin permisos para: {file}")
                        errores += 1
                        continue
                    except Exception as e:
                        logging.error(f"[Error] No se pudo leer {file}: {e}")
                        errores += 1
                        continue


                    try:
                        if insertar_imagen(cursor, nombre, folio_cedible, imagen_bytes):
                            insertadas += 1
                        else:
                            omitidas += 1
                        # Confirmamos el cambio inmediatamente por cada archivo exitoso
                        conn.commit()

                    except pyodbc.Error as e:
                        logging.error(f"[Error SQL] {file.name}: {e}")
                        conn.rollback()  # Revertimos este cambio en específico si falla
                        errores += 1


            except Exception as e:
                logging.error(f"[Error] Procesando {file}: {e}")
                errores += 1

        #finalizado el ciclo enviar mensaje con el resumen de la carga
        logging.info(f"Proceso completado. Insertadas: {insertadas} | Omitidas: {omitidas} | Errores: {errores}")
        return {"insertadas": insertadas, "omitidas": omitidas, "errores": errores}

    except Exception as e:
        if conn:
            conn.rollback()
        logging.error(f"[Error general] {e}")

    finally:
        try:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
        except Exception:
            pass

if __name__ == "__main__":
    cargar_imagenes_desde_directorio(RAIZ)

