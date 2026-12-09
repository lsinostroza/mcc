import logging
from logging.handlers import TimedRotatingFileHandler
import os
import sys
import atexit

def configurar_logger(nombre_logger='API_MCC'):
    logger = logging.getLogger(nombre_logger)
    logger.setLevel(logging.INFO)  # en prod suele ser INFO; vuelve a DEBUG si necesitas

    # Evitar duplicados si el logger ya tiene handlers
    if logger.hasHandlers():
        logger.handlers.clear()

    # Importante: no propagar al root logger
    logger.propagate = False  # <— evita dobles impresiones

    formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s')

    # Consola a stdout (explícito)
    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    logger.addHandler(console_handler)

    # Archivo con rotación diaria
    logs_dir = os.path.join(os.getcwd(), '/logs')
    try:
        os.makedirs(logs_dir, exist_ok=True)
    except Exception:
        # Si no se puede crear la carpeta, seguimos sólo con consola
        pass

    log_file = os.path.join(logs_dir, 'app.log')
    try:
        rotating_handler = TimedRotatingFileHandler(
            log_file,
            when="midnight",
            backupCount=7,
            encoding='utf-8',
            delay=True  # Evita abrir el archivo hasta que se escriba
        )
        rotating_handler.setFormatter(formatter)
        rotating_handler.setLevel(logging.INFO)
        logger.addHandler(rotating_handler)
    except Exception:
        # Si hay problemas de permisos o ruta, no rompemos el arranque
        logger.warning("No se pudo iniciar el handler de archivo; se continuará sólo con consola.")

    # Asegurar flush/close limpio al terminar el proceso
    @atexit.register
    def _close_logging_handlers():
        for h in list(logger.handlers):
            try:
                h.flush()
            except Exception:
                pass
            try:
                h.close()
            except Exception:
                pass

    return logger
