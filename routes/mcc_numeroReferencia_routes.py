from flask import Blueprint, jsonify
import logging
from services.mcc_numeroReferencia_services import MCCOrderService

numeroReferencia_bp = Blueprint("numeroReferencia_bp", __name__)
logger = logging.getLogger(__name__)

@numeroReferencia_bp.route("/mcc/documentosdte/<string:number_dte>", methods=["GET"])
def get_documentosDTE(number_dte):
    logger.info(f"[MCC] Solicitud documentos referencia: {number_dte}")

    try:
        data, status = MCCOrderService.get_documentosDTE(number_dte)

        if status != 200:
            logger.warning(f"[MCC] Error obteniendo orden {number_dte}: {data}")
            return jsonify({
                "error": "No se pudo obtener la orden desde MCC",
                "detalle": data
            }), status

        logger.info(f"[MCC] Orden obtenida correctamente: {number_dte}")
        
        ok= MCCOrderService.save_json_to_sql(data)

        if ok:
            logger.info(f"[MCC] OK envio para inserción: {ok} {number_dte}")

        return jsonify(data), 200 


    except Exception as e:
        logger.error(f"[MCC] Error inesperado: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500