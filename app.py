from flask import Flask, jsonify
from flask_cors import CORS
import logging
import os
from dotenv import load_dotenv

from config.config import get_sqlalchemy_uri
from extendido.db import db

from routes.order_routes import mcc_orders_bp
from routes.mcc_numeroReferencia_routes import numeroReferencia_bp
from routes.mcc_documento_routes import mcc_documento_bp
from routes.mcc_documentoxFacturarMCC_routes import documentosxfacturarMCC_bp
from routes.mcc_documentoJPG_routes import documentoJPG_bp
from scheduler import job_documentos_x_facturar_mcc, scheduler

load_dotenv()

url = get_sqlalchemy_uri()


# -------------------------------------------------------------------
# Configuración global de logging
# -------------------------------------------------------------------
def configurar_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    )

    # Reducir ruido interno del scheduler
    logging.getLogger("apscheduler").setLevel(logging.INFO)


# -------------------------------------------------------------------
# App factory
# -------------------------------------------------------------------
def create_app():

    configurar_logging()
    logger = logging.getLogger("API_MCC")

    app = Flask(__name__)

    # ---------------------------------------------------------------
    # Configuración base
    # ---------------------------------------------------------------
    app.config["SQLALCHEMY_DATABASE_URI"] = url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    app.config["SCHEDULER_API_ENABLED"] = True

    # ---------------------------------------------------------------
    # Scheduler
    # ---------------------------------------------------------------
    scheduler.init_app(app)
    scheduler.start()
    logger.info("APScheduler iniciado correctamente")

    # scheduler.add_job(
    #     func=lambda: lanzar_mcc_cuenta("TEMUCO"),
    #     trigger="interval",
    #     minutes=2,
    #     #hour=2,
    #     id="mcc_temuco"
    # )

    # scheduler.add_job(
    #     func=lambda: lanzar_mcc_cuenta("ENEA"),
    #     trigger="interval",
    #     minutes=15,
    #     #hour=3,
    #     id="mcc_enea"
    # )


    scheduler.add_job(
        id="JOB MCC ",
        func=job_documentos_x_facturar_mcc,
        trigger="interval",
        hours=1,      # Intervalo real
        #minutes=2,    # para pruebas
        args=[app],
        replace_existing=True
    )

    # scheduler.add_job(
    #     id="JOB MCC ANTOFA",
    #     func=job_documentos_x_facturar_mcc,
    #     trigger="interval",
    #     #hours=2,      # Intervalo real
    #     minutes=10,    # para pruebas
    #     args=[app, "ANTOFA"],
    #     replace_existing=True
    # )

    # scheduler.add_job(
    #     id="JOB MCC COPIAPO",
    #     func=job_documentos_x_facturar_mcc,
    #     trigger="interval",
    #     #hours=2,      # Intervalo real
    #     minutes=25,    # para pruebas
    #     args=[app, "COPIAPO"],
    #     replace_existing=True
    # )

    # scheduler.add_job(
    #     id="JOB MCC ENEA",
    #     func=job_documentos_x_facturar_mcc,
    #     trigger="interval",
    #     #hours=2,      # Intervalo real
    #     minutes=30,    # para pruebas
    #     args=[app, "ENEA"],
    #     replace_existing=True
    # )


    # scheduler.add_job(
    #     func=job_documentos_x_facturar_mcc,
    #     args=[app, "ENEA"],
    #     trigger="cron",
    #     hour=2,
    #     id="mcc_enea"
    # )


    logger.info( "Job 'Documentos x Facturar [POST]' registrado (intervalo: {minutes} minutos o {hours} horas)".format(minutes=2, hours=1) )


    # Log de jobs activos (opcional pero muy útil)
    for job in scheduler.get_jobs():
        logger.info(
            "Job activo: %s | Próxima ejecución: %s",
            job.id,
            job.next_run_time
        )

    # ---------------------------------------------------------------
    # Base de datos
    # ---------------------------------------------------------------
    db.init_app(app)

    with app.app_context():
        db.create_all()

    # ---------------------------------------------------------------
    # CORS
    # ---------------------------------------------------------------
    CORS(app)

    # ---------------------------------------------------------------
    # Blueprints
    # ---------------------------------------------------------------
    app.register_blueprint(mcc_orders_bp)
    app.register_blueprint(numeroReferencia_bp)
    app.register_blueprint(mcc_documento_bp)
    app.register_blueprint(documentosxfacturarMCC_bp)
    app.register_blueprint(documentoJPG_bp)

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
# Entry point
# -------------------------------------------------------------------
if __name__ == "__main__":
    logger = logging.getLogger("API_MCC")

    app = create_app()
    logger.info("API MCC Iniciando servicio...")

    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5004)),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )