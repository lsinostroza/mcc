from waitress import serve
from app import create_app
from utils.logger import configurar_logger
from flask import request
from werkzeug.middleware.proxy_fix import ProxyFix
import os
from dotenv import load_dotenv

load_dotenv()

app = create_app()  
logger = configurar_logger()

# Si estás detrás de Nginx/Apache, asegura que X-Forwarded-* se interprete correctamente
# Ajusta el número de proxies según tu cadena. Si solo tienes Nginx -> 1 suele ser correcto.
app.wsgi_app = ProxyFix(
    app.wsgi_app,
    x_for=int(os.getenv("PROXY_X_FOR", "1")),
    x_proto=int(os.getenv("PROXY_X_PROTO", "1")),
    x_host=int(os.getenv("PROXY_X_HOST", "1")),
    x_port=int(os.getenv("PROXY_X_PORT", "0")),
    x_prefix=int(os.getenv("PROXY_X_PREFIX", "0")),
)

@app.before_request
def log_remote_ip():
    # Si hay proxy, X-Forwarded-For puede contener varias IP; tomamos la primera (cliente real)
    xff = request.headers.get('X-Forwarded-For')
    ip = xff.split(',')[0].strip() if xff else request.remote_addr
    logger.info(f"Request from IP: {ip} to {request.method} {request.path}")

if __name__ == '__main__':
    host = os.getenv("IP_SERVER", "0.0.0.0")
    port = int(os.getenv("PORT", "5004"))

    # Concurrencia y límites (ajústalos según perfil I/O/CPU)
    threads = int(os.getenv("WAITRESS_THREADS", "16"))            # más hilos para I/O (SAP/DB)
    connection_limit = int(os.getenv("WAITRESS_CONN_LIMIT", "200"))  # conexiones simultáneas aceptadas
    backlog = int(os.getenv("WAITRESS_BACKLOG", "128"))           # conexiones en espera antes de rechazo

    # Timeouts y configuración de HTTP
    # channel_timeout: inactividad en el socket antes de cerrar (segundos)
    # expose_tracebacks: No exponer tracebacks a clientes en prod
    channel_timeout = float(os.getenv("WAITRESS_CHANNEL_TIMEOUT", "30"))
    expose_tracebacks = os.getenv("WAITRESS_EXPOSE_TRACEBACKS", "false").lower() == "true"

    # Identificador de servidor (opcional)
    ident = os.getenv("WAITRESS_IDENT", "API DOCKER_MCC")

    logger.info(
        f"Iniciando API MCC con Waitress en {host}:{port} | "
        f"threads={threads} conn_limit={connection_limit} backlog={backlog} "
        f"timeout={channel_timeout}s ident={ident}"
    )

    serve(
        app,
        host=host,
        port=port,
        threads=threads,
        connection_limit=connection_limit,
        backlog=backlog,
        channel_timeout=channel_timeout,
        expose_tracebacks=expose_tracebacks,
        ident=ident,
        # Ajustes útiles:
        # asyncore_use_poll=True,   # en algunos entornos mejora el manejo de sockets
        # url_scheme='http',        # o 'https' si el proxy ya termina TLS y pasas X-Forwarded-Proto
    )
