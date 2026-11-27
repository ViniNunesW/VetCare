from flask import Blueprint, jsonify, request

import regras

rotas = Blueprint("consultas", __name__, url_prefix="/api")


def _nao_encontrado():
    return jsonify(erro="Consulta não encontrada."), 404


# Agendar: busca Pets e Veterinários, salva e lança a dívida no Tutor (com compensação).
@rotas.post("/consultas")
def criar():
    consulta = regras.criar(request.get_json(silent=True) or {})
    return jsonify(consulta.para_dict()), 201


@rotas.get("/consultas")
def listar():
    pet_id = request.args.get("pet_id", type=int)
    return jsonify([c.para_dict() for c in regras.listar(pet_id)])


@rotas.get("/consultas/<int:consulta_id>")
def buscar(consulta_id):
    consulta = regras.buscar(consulta_id)
    return jsonify(consulta.para_dict()) if consulta else _nao_encontrado()


@rotas.put("/consultas/<int:consulta_id>")
def atualizar(consulta_id):
    consulta = regras.atualizar(consulta_id, request.get_json(silent=True) or {})
    return jsonify(consulta.para_dict()) if consulta else _nao_encontrado()


# Cancelar: abate a dívida no Tutor e marca a consulta como cancelada.
@rotas.patch("/consultas/<int:consulta_id>/cancelar")
def cancelar(consulta_id):
    consulta = regras.cancelar(consulta_id)
    return jsonify(consulta.para_dict()) if consulta else _nao_encontrado()
