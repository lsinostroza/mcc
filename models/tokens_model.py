from datetime import datetime
from extendido.db import db


class APIToken(db.Model):
    __tablename__ = "mcc_tokens"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    client_id = db.Column(
        db.String(50),
        nullable=False,
        index=True
    )

    access_token = db.Column(
        db.Text,
        nullable=False
    )

    refresh_token = db.Column(
        db.Text,
        nullable=True
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    # cuenta_mcc = db.Column(
    #     db.String(50),
    #     nullable=False
    # )

    def __init__(
        self,
        client_id,
        access_token,
        refresh_token=None,
        expires_at=None
        #cuenta_mcc=None
    ):
        self.client_id = str(client_id)
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.expires_at = (
            expires_at
            if expires_at
            else datetime.utcnow()
        )
        #self.cuenta_mcc = cuenta_mcc

    @property
    def is_expired(self):
        """
        Retorna True si el token está expirado.
        """
        return datetime.utcnow() >= self.expires_at

    @property
    def seconds_to_expire(self):
        """
        Segundos restantes para expirar.
        """
        return max(
            0,
            int(
                (
                    self.expires_at -
                    datetime.utcnow()
                ).total_seconds()
            )
        )

    def to_dict(self):
        return {
            "id": self.id,
            "client_id": self.client_id,
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_at": (
                self.expires_at.isoformat()
                if self.expires_at
                else None
            ),
            "created_at": (
                self.created_at.isoformat()
                if self.created_at
                else None
            ),
            #"cuenta_mcc": self.cuenta_mcc,
            "is_expired": self.is_expired,
            "seconds_to_expire": self.seconds_to_expire
        }

    def __repr__(self):
        return (
            f"<APIToken "
            f"id={self.id} "
            #f"cuenta={self.cuenta_mcc} "
            f"expira={self.expires_at}>"
        )


    