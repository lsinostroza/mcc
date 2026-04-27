from flask import Blueprint, jsonify
from services.mcc_documentosxfacturarMCC_services import MCCDocumentosxFacturarService

documentosxfacturarMCC_bp = Blueprint("documentosxfacturarMCC_bp", __name__)

@documentosxfacturarMCC_bp.route("/mcc/documentosxfacturarMCC/procesar",  methods=["POST"])
def procesar_documentos_x_facturar_mcc():
    """
    Ejecuta:
    HANA -> MCC -> save_json_to_sql -> guarda detalle en mcc_procesoGuiasDetalle
    """
    resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC()
    status_code = 200 if resultado.get("ok") else 500
    return jsonify(resultado), status_code


@documentosxfacturarMCC_bp.route("/mcc/documentosxfacturarMCC/ejecucion/<string:id_ejecucion>",  methods=["GET"])
def obtener_detalle_ejecucion(id_ejecucion):
    """
    Consulta el detalle guardado de una ejecución.
    """
    resultado, status_code = MCCDocumentosxFacturarService.get_detalle_ejecucion(id_ejecucion)
    return jsonify(resultado), status_code
