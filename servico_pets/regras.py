"""Regras de negócio do serviço de pets (sem Flask, sem rotas)."""
import integracao
from erros import RegraDeNegocioError
from models import Pet, db


def _validar(dados):
    nome = (dados.get("nome") or "").strip()
    especie = (dados.get("especie") or "").strip()
    raca = (dados.get("raca") or "").strip() or None
    if not nome:
        raise RegraDeNegocioError("O campo 'nome' é obrigatório.")
    if not especie:
        raise RegraDeNegocioError("O campo 'especie' é obrigatório.")
    try:
        tutor_id = int(dados.get("tutor_id"))
    except (TypeError, ValueError):
        raise RegraDeNegocioError("O campo 'tutor_id' é obrigatório e deve ser um número.")
    return nome, especie, raca, tutor_id


def _exigir_tutor_ativo(tutor_id):
    """INTEGRAÇÃO (busca 1): pergunta ao serviço de Tutores se o tutor existe e está ativo."""
    resposta = integracao.chamar("TUTORES", "GET", f"/api/tutores/{tutor_id}/ativo")
    if resposta.status_code == 404:
        raise RegraDeNegocioError(f"O tutor {tutor_id} não existe.")
    if resposta.status_code != 200:
        raise RegraDeNegocioError(
            f"O serviço TUTORES respondeu com erro ({resposta.status_code}).")
    if not resposta.json().get("ativo"):
        raise RegraDeNegocioError(f"O tutor {tutor_id} está inativo.")


def criar(dados):
    nome, especie, raca, tutor_id = _validar(dados)
    _exigir_tutor_ativo(tutor_id)
    pet = Pet(nome=nome, especie=especie, raca=raca, tutor_id=tutor_id)
    db.session.add(pet)
    db.session.commit()
    return pet


def dados_iniciais():
    """Cria um pet de exemplo (do tutor 1) se o banco estiver vazio.

    Não consulta o serviço de Tutores aqui: no Render ele pode estar dormindo.
    """
    if Pet.query.count() == 0:
        db.session.add(Pet(nome="Rex", especie="Cachorro", raca="Labrador", tutor_id=1))
        db.session.commit()


def listar():
    return Pet.query.order_by(Pet.id).all()


def buscar(pet_id):
    return db.session.get(Pet, pet_id)


def buscar_com_tutor(pet_id):
    """INTEGRAÇÃO (busca 2): ao consultar o pet, exibe também os dados do tutor.

    Se o serviço de Tutores estiver fora do ar, o pet ainda é devolvido, com um aviso.
    """
    pet = buscar(pet_id)
    if pet is None:
        return None
    resultado = pet.para_dict()
    try:
        resposta = integracao.chamar("TUTORES", "GET", f"/api/tutores/{pet.tutor_id}")
        if resposta.status_code == 200:
            resultado["tutor"] = resposta.json()
        else:
            resultado["tutor"] = None
            resultado["aviso"] = f"Tutor {pet.tutor_id} não encontrado no serviço TUTORES."
    except RegraDeNegocioError as erro:
        resultado["tutor"] = None
        resultado["aviso"] = str(erro)
    return resultado


def atualizar(pet_id, dados):
    pet = buscar(pet_id)
    if pet is None:
        return None
    nome, especie, raca, tutor_id = _validar(dados)
    if tutor_id != pet.tutor_id:
        _exigir_tutor_ativo(tutor_id)
    pet.nome, pet.especie, pet.raca, pet.tutor_id = nome, especie, raca, tutor_id
    db.session.commit()
    return pet


def inativar(pet_id):
    pet = buscar(pet_id)
    if pet is None:
        return None
    if not pet.ativo:
        raise RegraDeNegocioError("O pet já está inativo.")
    pet.ativo = False
    db.session.commit()
    return pet
