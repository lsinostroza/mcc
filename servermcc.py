from waitress import serve
from app import create_app
from utils.logger import configurar_logger
from flask import request, jsonify
import os
import sys
import threading
import time
from dotenv import load_dotenv

load_dotenv()

# Crear app Flask
app = create_app() 

logger = configurar_logger("API_MCC")


# ------------------------------------------------------------
# Logging de IP de origen
# ------------------------------------------------------------
@app.before_request
def log_remote_ip():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    logger.info("Request desde IP: %s", ip)


# ------------------------------------------------------------
# Shutdown / Restart helpers
# ------------------------------------------------------------
def graceful_close_server():
    server = app.config.get("waitress_server")
    if server:
        try:
            logger.info("Cerrando servidor Waitress...")
            server.close()
        except Exception as e:
            logger.error("Error al cerrar servidor: %s", e)


@app.post("/admin/shutdown")
def admin_shutdown():
    token = request.headers.get("X-Admin-Token")
    expected = os.getenv("ADMIN_TOKEN")

    if expected and token != expected:
        return jsonify(error="Unauthorized"), 401

    def _shutdown():
        time.sleep(0.2)
        graceful_close_server()

    threading.Thread(target=_shutdown, daemon=True).start()
    return jsonify(message="Shutdown scheduled"), 202


@app.post("/admin/restart")
def admin_restart():
    token = request.headers.get("X-Admin-Token")
    expected = os.getenv("ADMIN_TOKEN")

    if expected and token != expected:
        return jsonify(error="Unauthorized"), 401

    def _restart():
        graceful_close_server()
        python = sys.executable
        os.execv(python, [python] + sys.argv)

    threading.Thread(target=_restart, daemon=True).start()
    return jsonify(message="Restart scheduled"), 202


# ------------------------------------------------------------
# Entry point (Waitress)
# ------------------------------------------------------------
if __name__ == "__main__":
    ip = os.getenv("172.16.128.157", "0.0.0.0") #"IP_SERVER", "0.0.0.0"
    port = int(os.getenv("APP_PORT", 5004))
    threads = int(os.getenv("WAITRESS_THREADS", 4))

    logger.info("Iniciando Waitress en %s:%s", ip, port)

    serve(
        app,
        host=ip,
        port=port,
        threads=threads
    )

