"""Regras de negócio do serviço de veterinários (sem Flask, sem rotas)."""
from erros import RegraDeNegocioError
from models import Veterinario, db


def _validar(dados):
    nome = (dados.get("nome") or "").strip()
    crmv = (dados.get("crmv") or "").strip()
    if not nome:
        raise RegraDeNegocioError("O campo 'nome' é obrigatório.")
    if not crmv:
        raise RegraDeNegocioError("O campo 'crmv' é obrigatório.")
    especialidade = (dados.get("especialidade") or "").strip() or None
    return nome, crmv, especialidade


def _crmv_em_uso(crmv, ignorar_id=None):
    q = Veterinario.query.filter_by(crmv=crmv)
    if ignorar_id is not None:
        q = q.filter(Veterinario.id != ignorar_id)
    return q.first() is not None


def criar(dados):
    nome, crmv, especialidade = _validar(dados)
    if _crmv_em_uso(crmv):
        raise RegraDeNegocioError(f"Já existe um veterinário com o CRMV {crmv}.")
    vet = Veterinario(nome=nome, crmv=crmv, especialidade=especialidade)
    db.session.add(vet)
    db.session.commit()
    return vet


def dados_iniciais():
    """Cria um veterinário de exemplo se o banco estiver vazio (o .db some no Render gratuito)."""
    if Veterinario.query.count() == 0:
        db.session.add(Veterinario(nome="Dra. Ana Costa", crmv="SC-12345",
                                   especialidade="Clínica geral"))
        db.session.commit()


def listar():
    return Veterinario.query.order_by(Veterinario.id).all()


def buscar(vet_id):
    return db.session.get(Veterinario, vet_id)


def atualizar(vet_id, dados):
    vet = buscar(vet_id)
    if vet is None:
        return None
    nome, crmv, especialidade = _validar(dados)
    if _crmv_em_uso(crmv, ignorar_id=vet_id):
        raise RegraDeNegocioError(f"Já existe um veterinário com o CRMV {crmv}.")
    vet.nome, vet.crmv, vet.especialidade = nome, crmv, especialidade
    db.session.commit()
    return vet


def inativar(vet_id):
    vet = buscar(vet_id)
    if vet is None:
        return None
    if not vet.ativo:
        raise RegraDeNegocioError("O veterinário já está inativo.")
    vet.ativo = False
    db.session.commit()
    return vet
