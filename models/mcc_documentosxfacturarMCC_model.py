from datetime import datetime
from extendido.db import db


class ProcesoGuiaDetalle(db.Model):
    __tablename__ = "mcc_procesoGuiasDetalle"

    Id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    IdEjecucion = db.Column(db.String(50), nullable=False, index=True)

    FolioGuia = db.Column(db.Integer, nullable=False, index=True)
    OrdenVenta = db.Column(db.Integer, nullable=True)

    # IMPORTANTE: tipo DateTime real
    FechaHana = db.Column(db.DateTime, nullable=True)

    Entidad = db.Column(db.String(50), nullable=True)
    RUT = db.Column(db.String(50), nullable=True)

    RespuestaHanaJson = db.Column(db.Text, nullable=True)
    StatusConsultaMCC = db.Column(db.Integer, nullable=True)
    RespuestaMCCJson = db.Column(db.Text, nullable=True)

    AccionBD = db.Column(db.String(50), nullable=True)
    ResultadoBDJson = db.Column(db.Text, nullable=True)

    ErrorProceso = db.Column(db.Text, nullable=True)

    FechaProceso = db.Column(db.DateTime, default=datetime.utcnow)

    def __init__(self, **kwargs):
        columnas_validas = {c.name for c in self.__table__.columns}
        for key, value in kwargs.items():
            if key in columnas_validas:
                setattr(self, key, value)

