from flask import Blueprint, jsonify, request

import regras

rotas = Blueprint("pets", __name__, url_prefix="/api")


def _nao_encontrado():
    return jsonify(erro="Pet não encontrado."), 404


@rotas.post("/pets")
def criar():
    pet = regras.criar(request.get_json(silent=True) or {})
    return jsonify(pet.para_dict()), 201


@rotas.get("/pets")
def listar():
    return jsonify([p.para_dict() for p in regras.listar()])


# Devolve o pet + os dados do tutor (buscados no serviço de Tutores).
@rotas.get("/pets/<int:pet_id>")
def buscar(pet_id):
    resultado = regras.buscar_com_tutor(pet_id)
    return jsonify(resultado) if resultado else _nao_encontrado()


@rotas.put("/pets/<int:pet_id>")
def atualizar(pet_id):
    pet = regras.atualizar(pet_id, request.get_json(silent=True) or {})
    return jsonify(pet.para_dict()) if pet else _nao_encontrado()


@rotas.patch("/pets/<int:pet_id>/inativar")
def inativar(pet_id):
    pet = regras.inativar(pet_id)
    return jsonify(pet.para_dict()) if pet else _nao_encontrado()


# BUSCA: o serviço de Consultas pergunta "o pet está ativo?" e de quem ele é.
@rotas.get("/pets/<int:pet_id>/ativo")
def esta_ativo(pet_id):
    pet = regras.buscar(pet_id)
    if pet is None:
        return _nao_encontrado()
    return jsonify(id=pet.id, nome=pet.nome, ativo=pet.ativo, tutor_id=pet.tutor_id)
