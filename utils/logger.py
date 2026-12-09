import atexit
import glob
import logging
from logging.handlers import RotatingFileHandler
import os
import sys
import time


class DailySizeRotatingFileHandler(RotatingFileHandler):
    """Handler personalizado que rota archivos por cambio de día O al alcanzar

    un tamaño máximo (maxBytes), manteniendo un límite estricto de archivos
    totales en el directorio de logs.
    """

    def __init__(
        self,
        logs_dir,
        base_filename='app',
        maxBytes=5 * 1024 * 1024,
        max_total_files=5,
        encoding='utf-8',
        delay=True,
    ):
        self.logs_dir = logs_dir
        self.base_filename = base_filename
        self.max_total_files = max_total_files
        self.current_date = time.strftime('%Y-%m-%d')

        # Nombre inicial con la fecha actual: ej. app_2026-12-09.log
        initial_filepath = self._get_daily_filepath(self.current_date)
        super().__init__(
            initial_filepath,
            mode='a',
            maxBytes=maxBytes,
            backupCount=max_total_files,
            encoding=encoding,
            delay=delay,
        )
        self._cleanup_old_files()

    def _get_daily_filepath(self, date_str):
        return os.path.join(
            self.logs_dir, f'{self.base_filename}_{date_str}.log'
        )

    def shouldRollover(self, record):
        # 1. Verificar si cambió el día
        today = time.strftime('%Y-%m-%d')
        if today != self.current_date:
            return 1

        # 2. Verificar si superó los 5 MB (lógica nativa de RotatingFileHandler)
        return super().shouldRollover(record)

    def doRollover(self):
        if self.stream:
            self.stream.close()
            self.stream = None

        today = time.strftime('%Y-%m-%d')

        if today != self.current_date:
            # Rotación por cambio de día: actualizar ruta al nuevo archivo diario
            self.current_date = today
            self.baseFilename = os.path.abspath(
                self._get_daily_filepath(today)
            )
        else:
            # Rotación por tamaño (> 5 MB) dentro del mismo día
            # Renombra app_YYYY-MM-DD.log -> app_YYYY-MM-DD.log.1, .2, etc.
            for i in range(self.backupCount - 1, 0, -1):
                sfn = self.rotation_filename(f'{self.baseFilename}.{i}')
                dfn = self.rotation_filename(f'{self.baseFilename}.{i + 1}')
                if os.path.exists(sfn):
                    if os.path.exists(dfn):
                        os.remove(dfn)
                    os.rename(sfn, dfn)
            dfn = self.rotation_filename(f'{self.baseFilename}.1')
            if os.path.exists(dfn):
                os.remove(dfn)
            if os.path.exists(self.baseFilename):
                self.rotate(self.baseFilename, dfn)

        # Limpiar excedentes para garantizar máximo N archivos en toda la carpeta
        self._cleanup_old_files()

        if not self.delay:
            self.stream = self._open()

    def _cleanup_old_files(self):
        """Elimina los archivos de log más antiguos si el total en la carpeta supera max_total_files."""
        pattern = os.path.join(self.logs_dir, f'{self.base_filename}_*.log*')
        files = glob.glob(pattern)

        if len(files) > self.max_total_files:
            # Ordenar por fecha de última modificación (más antiguos primero)
            files.sort(key=os.path.getmtime)
            files_to_delete = files[: len(files) - self.max_total_files]
            for f in files_to_delete:
                try:
                    os.remove(f)
                except OSError:
                    pass


def configurar_logger(nombre_logger='API_MCC'):
    logger = logging.getLogger(nombre_logger)
    logger.setLevel(logging.INFO)

    if logger.hasHandlers():
        logger.handlers.clear()

    logger.propagate = False

    formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s')

    # Consola a stdout
    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    logger.addHandler(console_handler)

    # Corrección de ruta: sin '/' inicial para que sea relativa al proyecto
    logs_dir = os.path.join(os.getcwd(), 'logs')
    try:
        os.makedirs(logs_dir, exist_ok=True)
    except Exception:
        pass

    try:
        rotating_handler = DailySizeRotatingFileHandler(
            logs_dir=logs_dir,
            base_filename='app',
            maxBytes=5 * 1024 * 1024,  # 5 MB exactos (5,242,880 bytes)
            max_total_files=5,  # Máximo 5 archivos en toda la carpeta
            encoding='utf-8',
            delay=True,
        )
        rotating_handler.setFormatter(formatter)
        rotating_handler.setLevel(logging.INFO)
        logger.addHandler(rotating_handler)
    except Exception as e:
        logger.warning(
            f'No se pudo iniciar el handler de archivo ({e}); se continuará sólo con consola.'
        )

    @atexit.register
    def _close_logging_handlers():
        for h in list(logger.handlers):
            try:
                h.flush()
                h.close()
            except Exception:
                pass

    return logger

    