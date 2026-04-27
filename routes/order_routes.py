from flask import Blueprint, jsonify
import logging
from services.mcc_services import MCCOrderService

mcc_orders_bp = Blueprint("mcc_orders_bp", __name__)
logger = logging.getLogger(__name__)

@mcc_orders_bp.route("/mcc/order/<string:order_number>", methods=["GET"])
def get_order(order_number):
    logger.info(f"[MCC] Solicitud de orden: {order_number}")

    try:
        data, status = MCCOrderService.get_order(order_number)

        if status != 200:
            logger.warning(f"[MCC] Error obteniendo orden {order_number}: {data}")
            return jsonify({
                "error": "No se pudo obtener la orden desde MCC",
                "detalle": data
            }), status

        logger.info(f"[MCC] Orden obtenida correctamente: {order_number}")
        return jsonify(data), 200

    except Exception as e:
        logger.error(f"[MCC] Excepción inesperada: {e}", exc_info=True)
        return jsonify({
            "error": "Error interno en el servicio",
            "detalle": str(e)
        }), 500