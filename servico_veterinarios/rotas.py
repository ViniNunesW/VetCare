from flask import Blueprint, jsonify, request

import regras

rotas = Blueprint("veterinarios", __name__, url_prefix="/api")


def _nao_encontrado():
    return jsonify(erro="Veterinário não encontrado."), 404


@rotas.post("/veterinarios")
def criar():
    vet = regras.criar(request.get_json(silent=True) or {})
    return jsonify(vet.para_dict()), 201


@rotas.get("/veterinarios")
def listar():
    return jsonify([v.para_dict() for v in regras.listar()])


@rotas.get("/veterinarios/<int:vet_id>")
def buscar(vet_id):
    vet = regras.buscar(vet_id)
    return jsonify(vet.para_dict()) if vet else _nao_encontrado()


@rotas.put("/veterinarios/<int:vet_id>")
def atualizar(vet_id):
    vet = regras.atualizar(vet_id, request.get_json(silent=True) or {})
    return jsonify(vet.para_dict()) if vet else _nao_encontrado()


@rotas.patch("/veterinarios/<int:vet_id>/inativar")
def inativar(vet_id):
    vet = regras.inativar(vet_id)
    return jsonify(vet.para_dict()) if vet else _nao_encontrado()


# BUSCA: o serviço de Consultas pergunta "o veterinário está ativo?".
@rotas.get("/veterinarios/<int:vet_id>/ativo")
def esta_ativo(vet_id):
    vet = regras.buscar(vet_id)
    if vet is None:
        return _nao_encontrado()
    return jsonify(id=vet.id, nome=vet.nome, ativo=vet.ativo)
