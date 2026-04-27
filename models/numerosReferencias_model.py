from extendido.db import db


class NumeroReferencia(db.Model):
    __tablename__ = "mcc_numerosReferencia"

    Id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    Alto = db.Column(db.Numeric(18, 4), nullable=True)
    Ancho = db.Column(db.Numeric(18, 4), nullable=True)
    Largo = db.Column(db.Numeric(18, 4), nullable=True)

    Bultos = db.Column(db.Integer, nullable=True)
    CategoriaDespacho = db.Column(db.String(50), nullable=True)
    CodigoCliente = db.Column(db.String(50), nullable=True)
    FolioDocumento = db.Column(db.Integer, nullable=True, index=True)
    EstadoTransporte = db.Column(db.String(50), nullable=True)

    FechaDocEscaneado = db.Column(db.DateTime, nullable=True)
    FechaEntregaTransporte = db.Column(db.DateTime, nullable=True)
    FechaFoto = db.Column(db.DateTime, nullable=True)
    FechaOrden = db.Column(db.DateTime, nullable=True)

    KPV = db.Column(db.Numeric(18, 8), nullable=True)
    Kfinal = db.Column(db.Numeric(18, 8), nullable=True)

    LocalDestino = db.Column(db.String(50), nullable=True)
    NombreRecibe = db.Column(db.String(100), nullable=True)
    NumeroOrden = db.Column(db.String(50), nullable=True)

    Pallets = db.Column(db.Integer, nullable=True)
    Peso = db.Column(db.Numeric(18, 8), nullable=True)

    RutRecibe = db.Column(db.String(15), nullable=True)

    DocumentoImagen = db.Column(db.LargeBinary, nullable=True)
    FotoEntrega = db.Column(db.LargeBinary, nullable=True)

    def __init__(self, **kwargs):
        columnas_validas = {c.name for c in self.__table__.columns}
        for key, value in kwargs.items():
            if key in columnas_validas:
                setattr(self, key, value)

    

    @classmethod
    def obtener_ultimo_por_folio(cls, folio_documento: int):
        """
        Retorna el último registro para un FolioDocumento.
        Si existen duplicados históricos, usa el de mayor Id.
        """
        return (
            cls.query
            .filter(cls.FolioDocumento == folio_documento)
            .order_by(cls.Id.desc())
            .first()
        )



    def actualizar_desde_dict(self, data: dict):
        """
        Actualiza solamente columnas válidas del modelo.
        """
        columnas_validas = {c.name for c in self.__table__.columns}
        for key, value in data.items():
            if key in columnas_validas:
                setattr(self, key, value)

    
    