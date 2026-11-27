from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Tutor(db.Model):
    """Dono(a) dos animais. Guarda também o saldo devedor com a clínica."""
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    telefone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    saldo_devedor = db.Column(db.Float, nullable=False, default=0.0)
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def para_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "telefone": self.telefone,
            "email": self.email,
            "ativo": self.ativo,
            "saldo_devedor": round(self.saldo_devedor, 2),
            "criado_em": self.criado_em.isoformat(timespec="seconds"),
        }
