from flask import Blueprint, jsonify, request

import regras

rotas = Blueprint("tutores", __name__, url_prefix="/api")


def _nao_encontrado():
    return jsonify(erro="Tutor não encontrado."), 404


@rotas.post("/tutores")
def criar():
    tutor = regras.criar(request.get_json(silent=True) or {})
    return jsonify(tutor.para_dict()), 201


@rotas.get("/tutores")
def listar():
    return jsonify([t.para_dict() for t in regras.listar()])


@rotas.get("/tutores/<int:tutor_id>")
def buscar(tutor_id):
    tutor = regras.buscar(tutor_id)
    return jsonify(tutor.para_dict()) if tutor else _nao_encontrado()


@rotas.put("/tutores/<int:tutor_id>")
def atualizar(tutor_id):
    tutor = regras.atualizar(tutor_id, request.get_json(silent=True) or {})
    return jsonify(tutor.para_dict()) if tutor else _nao_encontrado()


@rotas.patch("/tutores/<int:tutor_id>/inativar")
def inativar(tutor_id):
    tutor = regras.inativar(tutor_id)
    return jsonify(tutor.para_dict()) if tutor else _nao_encontrado()


# BUSCA: outros serviços perguntam "o tutor está ativo?".
@rotas.get("/tutores/<int:tutor_id>/ativo")
def esta_ativo(tutor_id):
    tutor = regras.buscar(tutor_id)
    if tutor is None:
        return _nao_encontrado()
    return jsonify(id=tutor.id, ativo=tutor.ativo)


# ALTERAÇÃO: o serviço de Consultas lança/abate a dívida do tutor.
@rotas.patch("/tutores/<int:tutor_id>/debito")
def ajustar_debito(tutor_id):
    tutor = regras.ajustar_debito(tutor_id, request.get_json(silent=True) or {})
    return jsonify(tutor.para_dict()) if tutor else _nao_encontrado()
