# servermcc.py
from waitress import create_server
from app import create_app
from utils.logger import configurar_logger
from flask import request, jsonify
import os
import sys
import threading
from dotenv import load_dotenv
import time

load_dotenv()

app = create_app()
logger = configurar_logger('API_MCC')
api_name = "[API_MCC]"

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

if __name__ == '__main__':
    ip = os.getenv('IP_SERVER') or '0.0.0.0'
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
        logger.info(f"Iniciando API MCC con Waitress en {ip}:{port} (threads={threads})...")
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
