"""Regras de negócio do serviço de consultas (sem Flask, sem rotas).

É o serviço "orquestrador": para agendar, consulta Pets e Veterinários (buscas)
e depois pede ao serviço de Tutores que lance a dívida (alteração).
"""
from datetime import datetime

import integracao
from erros import RegraDeNegocioError
from models import Consulta, db


def _ler_data(texto):
    try:
        return datetime.fromisoformat(str(texto).strip().replace("T", " "))
    except ValueError:
        raise RegraDeNegocioError(
            "O campo 'data_hora' é obrigatório, no formato AAAA-MM-DD HH:MM.")


def _ler_inteiro(dados, campo):
    try:
        return int(dados.get(campo))
    except (TypeError, ValueError):
        raise RegraDeNegocioError(f"O campo '{campo}' é obrigatório e deve ser um número.")


def _ler_valor(dados):
    try:
        valor = float(dados.get("valor"))
    except (TypeError, ValueError):
        raise RegraDeNegocioError("O campo 'valor' é obrigatório e deve ser numérico.")
    if valor <= 0:
        raise RegraDeNegocioError("O 'valor' da consulta deve ser maior que zero.")
    return round(valor, 2)


def _buscar_pet_ativo(pet_id):
    """INTEGRAÇÃO (busca 1): o pet existe e está ativo? De quem ele é?"""
    resposta = integracao.chamar("PETS", "GET", f"/api/pets/{pet_id}/ativo")
    if resposta.status_code == 404:
        raise RegraDeNegocioError(f"O pet {pet_id} não existe.")
    if resposta.status_code != 200:
        raise RegraDeNegocioError(f"O serviço PETS respondeu com erro ({resposta.status_code}).")
    pet = resposta.json()
    if not pet.get("ativo"):
        raise RegraDeNegocioError(f"O pet {pet_id} está inativo.")
    return pet


def _exigir_veterinario_ativo(vet_id):
    """INTEGRAÇÃO (busca 2): o veterinário existe e está ativo?"""
    resposta = integracao.chamar("VETERINARIOS", "GET", f"/api/veterinarios/{vet_id}/ativo")
    if resposta.status_code == 404:
        raise RegraDeNegocioError(f"O veterinário {vet_id} não existe.")
    if resposta.status_code != 200:
        raise RegraDeNegocioError(
            f"O serviço VETERINARIOS respondeu com erro ({resposta.status_code}).")
    if not resposta.json().get("ativo"):
        raise RegraDeNegocioError(f"O veterinário {vet_id} está inativo.")


def _ajustar_debito(tutor_id, valor):
    """INTEGRAÇÃO (alteração): pede ao serviço de Tutores para somar/abater a dívida."""
    resposta = integracao.chamar("TUTORES", "PATCH", f"/api/tutores/{tutor_id}/debito",
                                 json={"valor": valor})
    if resposta.status_code != 200:
        try:
            motivo = resposta.json().get("erro", "")
        except ValueError:
            motivo = ""
        raise RegraDeNegocioError(
            f"O serviço TUTORES recusou o ajuste da dívida ({resposta.status_code}). {motivo}".strip())


def criar(dados):
    pet_id = _ler_inteiro(dados, "pet_id")
    vet_id = _ler_inteiro(dados, "veterinario_id")
    data_hora = _ler_data(dados.get("data_hora"))
    valor = _ler_valor(dados)
    motivo = (dados.get("motivo") or "").strip() or None

    # 1) Buscas em outros serviços (nada foi salvo ainda).
    pet = _buscar_pet_ativo(pet_id)
    _exigir_veterinario_ativo(vet_id)

    # 2) Regra local: o veterinário não pode ter duas consultas no mesmo horário.
    conflito = Consulta.query.filter_by(veterinario_id=vet_id, data_hora=data_hora,
                                        status="agendada").first()
    if conflito:
        raise RegraDeNegocioError("O veterinário já tem uma consulta nesse horário.")

    # 3) Salva a consulta e pede ao serviço de Tutores para lançar a dívida.
    consulta = Consulta(pet_id=pet_id, tutor_id=pet["tutor_id"], veterinario_id=vet_id,
                        data_hora=data_hora, motivo=motivo, valor=valor)
    db.session.add(consulta)
    db.session.commit()
    try:
        _ajustar_debito(consulta.tutor_id, valor)
    except RegraDeNegocioError as erro:
        # COMPENSAÇÃO: a cobrança falhou, então desfazemos a consulta já salva.
        print(f"[{integracao.EU}] cobrança falhou; desfazendo a consulta {consulta.id}",
              flush=True)
        db.session.delete(consulta)
        db.session.commit()
        raise RegraDeNegocioError(f"Consulta NÃO agendada (desfeita): {erro}")
    return consulta


def listar(pet_id=None):
    q = Consulta.query
    if pet_id is not None:
        q = q.filter_by(pet_id=pet_id)
    return q.order_by(Consulta.id).all()


def buscar(consulta_id):
    return db.session.get(Consulta, consulta_id)


def atualizar(consulta_id, dados):
    """Só o motivo pode ser alterado (mudar pet/valor exigiria refazer a cobrança)."""
    consulta = buscar(consulta_id)
    if consulta is None:
        return None
    if consulta.status != "agendada":
        raise RegraDeNegocioError("Só é possível alterar consultas agendadas.")
    consulta.motivo = (dados.get("motivo") or "").strip() or None
    db.session.commit()
    return consulta


def cancelar(consulta_id):
    """Cancela a consulta e abate a dívida no serviço de Tutores.

    Se o abatimento falhar, a consulta continua agendada (nada fica pela metade).
    """
    consulta = buscar(consulta_id)
    if consulta is None:
        return None
    if consulta.status != "agendada":
        raise RegraDeNegocioError("A consulta já está cancelada.")
    try:
        _ajustar_debito(consulta.tutor_id, -consulta.valor)
    except RegraDeNegocioError as erro:
        raise RegraDeNegocioError(f"Consulta NÃO cancelada: {erro}")
    consulta.status = "cancelada"
    db.session.commit()
    return consulta


def dados_iniciais():
    """Sem dados de exemplo: agendar uma consulta é justamente a demonstração das integrações
    (precisa dos serviços Pets, Veterinários e Tutores no ar)."""
