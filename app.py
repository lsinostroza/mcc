import os
import sys
import threading
import time
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request, app
from flask_cors import CORS
from routes.mcc_documento_routes import mcc_documento_bp
from routes.mcc_documentoJPG_routes import documentoJPG_bp
from routes.mcc_documentoxFacturarMCC_routes import documentosxfacturarMCC_bp
from routes.mcc_numeroReferencia_routes import numeroReferencia_bp
from routes.order_routes import mcc_orders_bp
from scheduler import (
    APScheduler,
    job_actualiza_retiros_birumen,
    job_carga_cedibles_birumen,
    job_cuenta_anf,
    job_cuenta_cpo,
    job_cuenta_enea,
    job_cuenta_tem,
)
from sqlalchemy import text
from utils.logger import configurar_logger
from waitress import create_server
from werkzeug.middleware.proxy_fix import ProxyFix
from config.config import get_sqlalchemy_uri
from extendido.db import db

load_dotenv()

logger = configurar_logger('API_MCC')

def create_app():
    app = Flask(__name__)
    # logger = configurar_logger('API_MCC')
    api_name = '[API_MCC]'

    # Trust one proxy in front of us (Nginx)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

    # CORS
    CORS(app, resources={r'/api/*': {'origins': '*'}})

    # ---------------------------------------------------------------
    # Configuración SQLAlchemy
    # ---------------------------------------------------------------
    app.config['SQLALCHEMY_DATABASE_URI'] = get_sqlalchemy_uri()
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SCHEDULER_API_ENABLED'] = True

    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'connect_args': {
            'timeout': 60,
            'TrustServerCertificate': 'yes',
            'Encrypt': 'no',
        },
        'pool_pre_ping': True,
        'pool_recycle': 600,
        'pool_size': 5,
        'max_overflow': 10,
    }

    # ---------------------------------------------------------------
    # Base de datos
    # ---------------------------------------------------------------
    db.init_app(app)

    if os.getenv('INIT_DB') == 'true':
        with app.app_context():
            logger.info('INIT_DB=true → creando tablas')
            db.create_all()

    # ---------------------------------------------------------------
    # Blueprints
    # ---------------------------------------------------------------
    app.register_blueprint(mcc_orders_bp)
    app.register_blueprint(numeroReferencia_bp)
    app.register_blueprint(mcc_documento_bp)
    app.register_blueprint(documentosxfacturarMCC_bp)
    app.register_blueprint(documentoJPG_bp)

    # ---------------------------------------------------------------
    # Scheduler
    # ---------------------------------------------------------------
    scheduler = APScheduler()
    scheduler.init_app(app)

    scheduler.add_job(
        id='JOB MCC ENEA',
        func=job_cuenta_enea,
        trigger='cron',
        day_of_week='mon-fri',
        hour='*/2',
        minute=0,
        args=[app],
        replace_existing=False,
    )

    scheduler.add_job(
        id='JOB CARGA CEDIBLES BIRUMEN',
        func=job_carga_cedibles_birumen,
        trigger='cron',
        day_of_week='mon-fri',
        hour=14,
        minute=5,
        args=[app],
        replace_existing=False,
    )

    scheduler.add_job(
        id='JOB ACTUALIZA RETIRA MCL',
        func=job_actualiza_retiros_birumen,
        trigger='cron',
        day_of_week='mon-fri',
        hour=21,
        minute=30,
        args=[app],
        replace_existing=False,
    )

    scheduler.start()
    app.config['scheduler'] = scheduler
    logger.info('APScheduler iniciado correctamente')

    for job in scheduler.get_jobs():
        logger.info(
            'Job activo: %s | Próxima ejecución: %s',
            job.id,
            job.next_run_time,
        )

    # ---------------------------------------------------------------
    # Hooks de Request y Auditoría (Migrado de servermcc.py)
    # ---------------------------------------------------------------
    @app.before_request
    def before_request_hooks():
        g._start_time = time.perf_counter()
        ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        logger.info(f'{api_name} Request from IP: {ip} to {request.path}')

    @app.after_request
    def add_duration_header(response):
        try:
            duration_ms = (time.perf_counter() - g._start_time) * 1000
            response.headers['X-Request-Duration-ms'] = f'{duration_ms:.2f}'
            warn_ms = float(os.getenv('LONG_REQUEST_WARN_MS') or 50000)
            if duration_ms > warn_ms:
                logger.warning(
                    f'Request lento ({duration_ms:.0f} ms): {request.method} {request.path}'
                )
        except Exception:
            pass
        return response

    @app.teardown_request
    def log_teardown(exc):
        if exc is not None:
            logger.exception(f'Excepción en request: {exc}')

    # ---------------------------------------------------------------
    # Endpoints de Monitoreo y Control (Migrado de servermcc.py)
    # ---------------------------------------------------------------
    @app.route('/')
    def home():
        return 'API MCC'

    @app.get('/health')
    def health():
        db_ok = False
        try:
            db.session.execute(text('SELECT 1'))
            db_ok = True
        except Exception as e:
            logger.error(f'Healthcheck DB falló: {e}')

        sched = app.config.get('scheduler')
        sched_ok = bool(sched and sched.running)

        status_code = 200 if (db_ok and sched_ok) else 503
        return (
            jsonify(
                status='ok' if status_code == 200 else 'degraded',
                pid=os.getpid(),
                database='connected' if db_ok else 'error',
                scheduler='running' if sched_ok else 'stopped',
            ),
            status_code,
        )

    def graceful_close_server():
        server = app.config.get('waitress_server')
        if server:
            try:
                logger.info('Cerrando servidor Waitress (close sockets)...')
                server.close()
            except Exception as e:
                logger.error(f'Error al cerrar servidor: {e}')

    @app.post('/admin/shutdown')
    def admin_shutdown():
        token = request.headers.get('X-Admin-Token')
        expected = os.getenv('ADMIN_TOKEN')
        if expected and token != expected:
            return jsonify(error='Unauthorized'), 401

        def _shutdown():
            time.sleep(0.2)
            graceful_close_server()

        threading.Thread(target=_shutdown, daemon=True).start()
        return jsonify(message='Shutdown scheduled'), 202

    def restart_process():
        graceful_close_server()
        python = sys.executable
        args = [python] + sys.argv
        logger.info('Reiniciando proceso...')
        os.execv(python, args)

    @app.post('/admin/restart')
    def admin_restart():
        token = request.headers.get('X-Admin-Token')
        expected = os.getenv('ADMIN_TOKEN')
        if expected and token != expected:
            return jsonify(error='Unauthorized'), 401
        threading.Thread(target=restart_process, daemon=True).start()
        return jsonify(message='Restart scheduled'), 202

    # Manejo de errores
    @app.errorhandler(500)
    def error_500(e):
        logger.exception('Error 500')
        return jsonify(error='Error interno del servidor'), 500

    @app.errorhandler(404)
    def error_404(e):
        logger.warning('Ruta no encontrada')
        return jsonify(error='Ruta no encontrada'), 404

    app.config['REQUESTS_TIMEOUT_SECS'] = float(
        os.getenv('REQUESTS_TIMEOUT_SECS') or 30.0
    )

    return app

if __name__ == '__main__':
    ip = 'localhost' or '0.0.0.0' 
    port = int(os.getenv('APP_PORT') or os.getenv('PORT') or 5004)
    threads = int(os.getenv('WAITRESS_THREADS') or 4)
    async_timeout = float(os.getenv('ASYNC_LOOP_TIMEOUT') or 0.1)
    conn_limit = int(os.getenv('WAITRESS_CONN_LIMIT') or 100)

    server = create_server(
        app,
        host=ip,
        port=port,
        threads=threads,
        asyncore_loop_timeout=async_timeout,
        connection_limit=conn_limit,
    )
    # guardar referencia para endpoints admin
    app.config['waitress_server'] = server

    try:
        logger.info(f"Iniciando API Bodega con Waitress en {ip}:{port} (threads={threads})...")
        server.run()
    except KeyboardInterrupt:
        # No imprimir traceback ruidoso; dejar que waitress haga su shutdown interno
        logger.info("Ctrl+C recibido: cerrando servidor...")
        # No llamar graceful_close_server() aquí
    finally:
        # Cerrar sockets si siguen abiertos (idempotente)
        try:
            server.close()
        except Exception:
            pass
        logger.info("Servidor cerrado correctamente.")


# if __name__ == '__main__':
#     logger = configurar_logger('API_MCC')
#     use_waitress = os.getenv('USE_WAITRESS', 'True') == 'True'
#     port = int(os.getenv('APP_PORT') or os.getenv('PORT') or 5004)
#     host = os.getenv('IP_SERVER', '0.0.0.0')

#     app = create_app()

#     if use_waitress:
#         threads = int(os.getenv('WAITRESS_THREADS') or 4)
#         async_timeout = float(os.getenv('ASYNC_LOOP_TIMEOUT') or 0.1)
#         conn_limit = int(os.getenv('WAITRESS_CONN_LIMIT') or 100)

#         server = create_server(
#             app,
#             host=host,
#             port=port,
#             threads=threads,
#             asyncore_loop_timeout=async_timeout,
#             connection_limit=conn_limit,
#         )
#         app.config['waitress_server'] = server

#         try:
#             logger.info(
#                 f'Iniciando API MCC con Waitress en {host}:{port} (threads={threads})...'
#             )
#             server.run()
#         except KeyboardInterrupt:
#             logger.info('Ctrl+C recibido: cerrando servidor...')
#         finally:
#             try:
#                 server.close()
#             except Exception:
#                 pass
#             logger.info('Servidor cerrado correctamente.')
#     else:
#         debug = os.getenv('APP_DEBUG', 'False') == 'True'
#         app.run(host=host, debug=debug, port=port)

