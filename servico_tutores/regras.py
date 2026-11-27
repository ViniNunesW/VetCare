"""Regras de negócio do serviço de tutores (sem Flask, sem rotas)."""
from erros import RegraDeNegocioError
from models import Tutor, db


def _texto(dados, campo):
    return (dados.get(campo) or "").strip() or None


def criar(dados):
    nome = _texto(dados, "nome")
    if not nome:
        raise RegraDeNegocioError("O campo 'nome' é obrigatório.")
    tutor = Tutor(nome=nome, telefone=_texto(dados, "telefone"), email=_texto(dados, "email"))
    db.session.add(tutor)
    db.session.commit()
    return tutor


def dados_iniciais():
    """Cria um tutor de exemplo se o banco estiver vazio (o .db some no Render gratuito)."""
    if Tutor.query.count() == 0:
        db.session.add(Tutor(nome="Maria Silva", telefone="(48) 99999-0001",
                             email="maria@exemplo.com"))
        db.session.commit()


def listar():
    return Tutor.query.order_by(Tutor.id).all()


def buscar(tutor_id):
    return db.session.get(Tutor, tutor_id)


def atualizar(tutor_id, dados):
    tutor = buscar(tutor_id)
    if tutor is None:
        return None
    nome = _texto(dados, "nome")
    if not nome:
        raise RegraDeNegocioError("O campo 'nome' é obrigatório.")
    tutor.nome = nome
    tutor.telefone = _texto(dados, "telefone")
    tutor.email = _texto(dados, "email")
    db.session.commit()
    return tutor


def inativar(tutor_id):
    tutor = buscar(tutor_id)
    if tutor is None:
        return None
    if not tutor.ativo:
        raise RegraDeNegocioError("O tutor já está inativo.")
    if tutor.saldo_devedor > 0:
        raise RegraDeNegocioError(
            f"O tutor ainda deve R$ {tutor.saldo_devedor:.2f} e não pode ser inativado.")
    tutor.ativo = False
    db.session.commit()
    return tutor


def ajustar_debito(tutor_id, dados):
    """ALTERAÇÃO pedida por outro serviço (Consultas).

    valor > 0 lança uma dívida; valor < 0 abate (ex.: consulta cancelada).
    """
    tutor = buscar(tutor_id)
    if tutor is None:
        return None
    try:
        valor = float(dados.get("valor"))
    except (TypeError, ValueError):
        raise RegraDeNegocioError("O campo 'valor' é obrigatório e deve ser numérico.")
    if valor == 0:
        raise RegraDeNegocioError("O campo 'valor' não pode ser zero.")
    if valor > 0 and not tutor.ativo:
        raise RegraDeNegocioError("Não é possível lançar dívida em um tutor inativo.")
    novo_saldo = round(tutor.saldo_devedor + valor, 2)
    if novo_saldo < 0:
        raise RegraDeNegocioError("O abatimento é maior que a dívida atual do tutor.")
    tutor.saldo_devedor = novo_saldo
    db.session.commit()
    return tutor
