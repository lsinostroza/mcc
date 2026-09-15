from sched import scheduler

from flask import Flask, jsonify
from flask_cors import CORS
import logging
import os
from dotenv import load_dotenv

from config.config import get_sqlalchemy_uri
from extendido.db import db
from sqlalchemy.pool import NullPool

from routes.order_routes import mcc_orders_bp
from routes.mcc_numeroReferencia_routes import numeroReferencia_bp
from routes.mcc_documento_routes import mcc_documento_bp
from routes.mcc_documentoxFacturarMCC_routes import documentosxfacturarMCC_bp
from routes.mcc_documentoJPG_routes import documentoJPG_bp

from scheduler import job_cuenta_anf, job_cuenta_cpo, job_cuenta_tem 
#job_documentos_x_facturar_mcc, job_documentos_x_facturar_mccanf, job_documentos_x_facturar_mcccpo, job_documentos_x_facturar_mcctem, scheduler

load_dotenv()


# -------------------------------------------------------------------
# Logging
# -------------------------------------------------------------------
def configurar_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    )
    logging.getLogger("apscheduler").setLevel(logging.INFO)


# -------------------------------------------------------------------
# App factory
# -------------------------------------------------------------------
def create_app():
    configurar_logging()
    logger = logging.getLogger("API_MCC")

    app = Flask(__name__)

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


    CORS(app)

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

    # ---------------------------------------------------------------
    # Scheduler (al FINAL)
    # ---------------------------------------------------------------
    scheduler.init_app(app)

    # scheduler.add_job(
    #     id="JOB MCC ENEA",
    #     func=job_documentos_x_facturar_mcc,
    #     trigger="interval",
    #     hours=2,      # Intervalo real
    #     #minutes=2,    # para pruebas
    #     args=[app],
    #     replace_existing=True
        
    # )

    scheduler.add_job(
        id="JOB MCC ANTOFA",
        func=job_cuenta_anf,
        trigger="interval",
        #hours=3,      # Intervalo real
        minutes=2,    # para pruebas
        args=[app],
        replace_existing=True
        
    )

    scheduler.add_job(
        id="JOB MCC TEMUCO",
        func=job_cuenta_tem,
        trigger="interval",
        #hours=4,      # Intervalo real
        minutes=7,    # para pruebas
        args=[app],
        replace_existing=True
        
    )

    scheduler.add_job(
        id="JOB MCC COPIAPO",
        func=job_cuenta_cpo,
        trigger="interval",
        #hours=3,      # Intervalo real
        minutes=10,    # para pruebas
        args=[app],
        replace_existing=True
        
    )


    scheduler.start()
    logger.info("APScheduler iniciado correctamente")

    for job in scheduler.get_jobs():
        logger.info("Job activo: %s | Próxima ejecución: %s",
                    job.id, job.next_run_time)

    # ---------------------------------------------------------------
    # Health check
    # ---------------------------------------------------------------
    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    # ---------------------------------------------------------------
    # Errores globales
    # ---------------------------------------------------------------
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Recurso no encontrado"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Error interno del servidor"}), 500

    logger.info("API MCC inicializada correctamente")
    return app


# -------------------------------------------------------------------
# Entry point (solo DEV)
# -------------------------------------------------------------------
if __name__ == "__main__":
    app = create_app()
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5004)),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )
