import threading
from flask import Flask, jsonify, g, request
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.middleware.proxy_fix import ProxyFix
import os, sys
import time
from scheduler import APScheduler 
from utils.logger import configurar_logger
from config.config import get_sqlalchemy_uri
from extendido.db import db
from sqlalchemy.pool import NullPool
from routes.order_routes import mcc_orders_bp
from routes.mcc_numeroReferencia_routes import numeroReferencia_bp
from routes.mcc_documento_routes import mcc_documento_bp
from routes.mcc_documentoxFacturarMCC_routes import documentosxfacturarMCC_bp
from routes.mcc_documentoJPG_routes import documentoJPG_bp

from scheduler import job_cuenta_anf, job_cuenta_cpo, job_cuenta_tem, job_cuenta_enea, job_carga_cedibles_birumen, job_actualiza_retiros_birumen

load_dotenv()

logger = configurar_logger('API_MCC')

# -------------------------------------------------------------------
# App factory
# -------------------------------------------------------------------
def create_app():
    app = Flask(__name__)
    api_name = "[API_MCC]"

    # Trust one proxy in front of us (adjust x_* if you chain more proxies)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

    # CORS: adjust origins for producción
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    @app.before_request
    def log_remote_ip():
        ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        logger.info(f"{api_name} Request from IP: {ip} to {request.path}")

    @app.get('/health')
    def health():
        return jsonify(status='ok')

    def graceful_close_server():
        """Cerrar Waitress sin duplicar la lógica interna de shutdown."""
        server = app.config.get('waitress_server')
        if server:
            try:
                logger.info("Cerrando servidor Waitress (close sockets)...")
                server.close()  # dejar de aceptar nuevas conexiones
                # Importante: NO llamar server.wait(); waitress.run coordina el shutdown
            except Exception as e:
                logger.error(f"Error al cerrar servidor: {e}")

    @app.post('/admin/shutdown')
    def admin_shutdown():
        token = request.headers.get('X-Admin-Token')
        expected = os.getenv('ADMIN_TOKEN')
        if expected and token != expected:
            return jsonify(error='Unauthorized'), 401
        # Programar cierre para después de responder
        def _shutdown():
            # pequeña espera para permitir que la respuesta salga
            time.sleep(0.2)
            graceful_close_server()
        threading.Thread(target=_shutdown, daemon=True).start()
        return jsonify(message='Shutdown scheduled'), 202

    def restart_process():
        """Cerrar sockets y re-ejecutar el proceso."""
        graceful_close_server()
        python = sys.executable
        args = [python] + sys.argv
        logger.info("Reiniciando proceso...")
        os.execv(python, args)

    @app.post('/admin/restart')
    def admin_restart():
        token = request.headers.get('X-Admin-Token')
        expected = os.getenv('ADMIN_TOKEN')
        if expected and token != expected:
            return jsonify(error='Unauthorized'), 401
        threading.Thread(target=restart_process, daemon=True).start()
        return jsonify(message='Restart scheduled'), 202

    # ---------------------------------------------------------------
    # Configuración SQLAlchemy (OBLIGATORIO ANTES DE init_app)
    # ---------------------------------------------------------------
    app.config["SQLALCHEMY_DATABASE_URI"] = get_sqlalchemy_uri()
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SCHEDULER_API_ENABLED"] = True

    # SQL Server 2008 R2 + ODBC 17 + Jobs en threads
    # Ejemplo de configuración en tu archivo de base de datos
    # En app.py, dentro de SQLALCHEMY_ENGINE_OPTIONS
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        "connect_args": {
            "timeout": 60, # Aumentamos a 60 por la lentitud del 2008
            "TrustServerCertificate": "yes",
            "Encrypt": "no", 
        },
        "pool_pre_ping": True,
        "pool_recycle": 600,  # Bajamos a 10 minutos (600s) para renovar conexiones rápido
        "pool_size": 5,       # Pocas conexiones persistentes
        "max_overflow": 10
    }

    # ---------------------------------------------------------------
    # Base de datos
    # ---------------------------------------------------------------
    db.init_app(app)

    # Crear tablas solo si se solicita explícitamente
    if os.getenv("INIT_DB") == "true":
        with app.app_context():
            logger.info("INIT_DB=true → creando tablas")
            db.create_all()

    # ---------------------------------------------------------------
    # Blueprints
    # ---------------------------------------------------------------
    app.register_blueprint(mcc_orders_bp)
    app.register_blueprint(numeroReferencia_bp)
    app.register_blueprint(mcc_documento_bp)
    app.register_blueprint(documentosxfacturarMCC_bp)
    app.register_blueprint(documentoJPG_bp)

    #programar un scheduler para cada cuenta cada ciertos minutos, para que se ejecute el job de cada cuenta MCC y verifique si el token es válido antes de ejecutar el job

    scheduler = APScheduler()   
    scheduler.init_app(app)

    scheduler.add_job(
        id="JOB MCC ENEA",    
        func=job_cuenta_enea,
        trigger = 'cron',
#        trigger="interval",
        day_of_week='mon-fri', 
        hour='*/2',      # Intervalo real
        minute=0,    # para pruebas
        args=[app],
        replace_existing=False   
    )


    #scheduler.add_job(
    #    id="JOB MCC ANTOFA",    
    #    func=job_cuenta_anf,
    #    # trigger="interval",
    #    trigger="cron", #"interval"
    #    day_of_week='mon-fri', 
    #    hour='*/5',      # Intervalo real
    #    minute=20,    # para pruebas
    #    args=[app],
    #    replace_existing=False   
    #)
    #
    #scheduler.add_job(
    #    id="JOB MCC TEMUCO",
    #    func=job_cuenta_tem,
    #    # trigger="interval",
    #    trigger="cron",
    #    day_of_week='mon-fri', 
    #    hour='*/5',      # Intervalo real
    #    minute=25,    # para pruebas
    #    args=[app],
    #    replace_existing=False
    #)
    #
    #scheduler.add_job(
    #    id="JOB MCC COPIAPO",
    #    func=job_cuenta_cpo,
    #    # trigger="interval",
    #    trigger="cron",
    #    day_of_week='mon-fri', 
    #    hour='*/5',      # Intervalo real
    #    minute=28,    # para pruebas
    #    args=[app],
    #    replace_existing=False
    #  
    #)
    
    scheduler.add_job(
        id="JOB CARGA CEDIBLES BIRUMEN",    
        func=job_carga_cedibles_birumen,
        # trigger="interval",
        trigger='cron', 
        day_of_week='mon-fri', 
        hour=14, 
        minute=5,
        args=[app],
        replace_existing=False
    
    )    
    
    
    scheduler.add_job(
        id="JOB ACTUALIZA RETIRA MCL",
        func = job_actualiza_retiros_birumen,
        #trigger="interval",
        trigger="cron",
        day_of_week='mon-fri', 
        hour=21,      # Intervalo real
        minute=30,    # para pruebas
        args=[app],
        replace_existing=False
    
    
    )


    scheduler.start()
    logger.info("APScheduler iniciado correctamente")

    for job in scheduler.get_jobs():
        logger.info("Job activo: %s | Próxima ejecución: %s",
                    job.id, job.next_run_time)


 
    # Métricas de tiempo por request
    @app.before_request
    def start_timer():
        g._start_time = time.perf_counter()

    @app.after_request
    def add_duration_header(response):
        try:
            duration_ms = (time.perf_counter() - g._start_time) * 1000
            response.headers["X-Request-Duration-ms"] = f"{duration_ms:.2f}"
            warn_ms = float(os.getenv("LONG_REQUEST_WARN_MS") or 50000)
            if duration_ms > warn_ms:
                logger.warning(f"Request lento ({duration_ms:.0f} ms): {request.method} {request.path}")
        except Exception:
            pass
        return response

    @app.teardown_request
    def log_teardown(exc):
        if exc is not None:
            logger.exception(f"Excepción en request: {exc}")

    @app.route('/')
    def home():
        logger.info("Ruta '/' accedida")
        return 'API MCC'

    # Manejo de errores
    @app.errorhandler(500)
    def error_500(e):
        logger.exception("Error 500")
        return jsonify(error="Error interno del servidor"), 500

    @app.errorhandler(404)
    def error_404(e):
        logger.warning("Ruta no encontrada")
        return jsonify(error="Ruta no encontrada"), 404

    # Config útil para timeouts en rutas (usar en requests hacia SL/DB)
    app.config['REQUESTS_TIMEOUT_SECS'] = float(os.getenv('REQUESTS_TIMEOUT_SECS') or 30.0)

    return app

app = create_app()

if __name__ == '__main__':
    debug = os.getenv('APP_DEBUG', 'False') == 'True'
    port = int(os.getenv('APP_PORT', 5004))
    host = os.getenv('IP_SERVER', '0.0.0.0') #opcionalmente se puede cambiar a localhost para pruebas locales

    app.run(host=host, debug=debug, port=port)
    
