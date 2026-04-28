from datetime import datetime
from extendido.db import db

class APIToken(db.Model):
    __tablename__ = 'mcc_tokens'

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.String(50), nullable=False)
    access_token = db.Column(db.String(2000), nullable=False)
    refresh_token = db.Column(db.String(2000), nullable=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __init__(self, client_id, access_token, refresh_token=None, expires_at=None):
        self.client_id = str(client_id)
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.expires_at = expires_at if expires_at else datetime.utcnow()


    def to_dict(self):
        return {
            "id": self.id,
            "client_id": self.client_id,
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
    
