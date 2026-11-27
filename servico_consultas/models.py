from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Consulta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Referências a OUTROS serviços: só números, sem ForeignKey.
    pet_id = db.Column(db.Integer, nullable=False)
    tutor_id = db.Column(db.Integer, nullable=False)       # dono do pet (vem do serviço Pets)
    veterinario_id = db.Column(db.Integer, nullable=False)
    data_hora = db.Column(db.DateTime, nullable=False)
    motivo = db.Column(db.String(200), nullable=True)
    valor = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="agendada")  # agendada | cancelada
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def para_dict(self):
        return {
            "id": self.id,
            "pet_id": self.pet_id,
            "tutor_id": self.tutor_id,
            "veterinario_id": self.veterinario_id,
            "data_hora": self.data_hora.isoformat(timespec="minutes"),
            "motivo": self.motivo,
            "valor": round(self.valor, 2),
            "status": self.status,
            "criado_em": self.criado_em.isoformat(timespec="seconds"),
        }
