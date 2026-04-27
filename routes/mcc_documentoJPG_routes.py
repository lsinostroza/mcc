from flask import Blueprint, jsonify
from services.mcc_documentoJPG_services import MCCDocumentoJPGService

documentoJPG_bp = Blueprint("documentoJPG_bp", __name__)


@documentoJPG_bp.route("/mcc/documentoJPG/<int:folio_documento>", methods=["GET"])
def obtener_foto_por_folio(folio_documento):
    """
    Retorna la imagen JPG/JPEG asociada al FolioDocumento.
    Renderiza inline en el navegador.
    """
    response, status = MCCDocumentoJPGService.get_jpg_by_folio(folio_documento)

    # Cuando el service devuelve un Response (imagen)
    if hasattr(response, "status_code"):
        return response

    # Cuando devuelve dict + status
    return jsonify(response), status


@documentoJPG_bp.route("/mcc/documentoJPG/<int:folio_documento>/info", methods=["GET"])
def obtener_info_foto_por_folio(folio_documento):
    """
    Retorna metadata de la imagen JPG/JPEG sin entregar el binario.
    Útil para diagnóstico.
    """
    response, status = MCCDocumentoJPGService.get_jpg_info_by_folio(folio_documento)
    return jsonify(response), status

