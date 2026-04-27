from flask import Blueprint, jsonify
from services.mcc_documento_services import MCCDocumentoService 

mcc_documento_bp = Blueprint("mcc_documento_bp", __name__)

@mcc_documento_bp.route("/mcc/documento/folio/<int:folio_documento>", methods=["GET"])
def ver_pdf_por_folio(folio_documento):
    """
    Visualiza directamente el PDF en el navegador usando FolioDocumento.
    Ejemplo:
        GET /api/mcc/documento/folio/253325
    """
    resultado, status_code = MCCDocumentoService.get_pdf_by_folio(folio_documento)

    # Si el servicio devuelve un Response (PDF inline), se retorna directo
    if not isinstance(resultado, dict):
        return resultado, status_code

    return jsonify(resultado), status_code


@mcc_documento_bp.route("/mcc/documento/info/folio/<int:folio_documento>", methods=["GET"])
def info_pdf_por_folio(folio_documento):
    """
    Retorna metadata del documento para diagnóstico.
    Ejemplo:
        GET /api/mcc/documento/info/folio/253325
    """
    resultado, status_code = MCCDocumentoService.get_pdf_info_by_folio(folio_documento)
    return jsonify(resultado), status_code

