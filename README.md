# VetCare — Gestão de clínica veterinária em microsserviços

Projeto de Sistemas Distribuídos (Centro Universitário SATC). Back-end em **Python + Flask + Flask-SQLAlchemy (SQLite)**, com API REST em JSON, testado pelo **Thunder Client**.

> **Equipe:** Guilherme Rodrigues Fagundez e Vinícius Nunes Westrup

## Propósito do sistema
O VetCare organiza o atendimento de uma clínica veterinária: cadastra tutores, seus animais e os veterinários, e agenda consultas. Ao agendar, o sistema confere se o pet e o veterinário estão ativos, evita choque de horários e lança automaticamente o valor da consulta como dívida do tutor, que é abatida se a consulta for cancelada.

## Usuários
- **Recepcionista:** cadastra tutores, pets e veterinários e agenda/cancela consultas.
- **Veterinário:** consulta os pets (com os dados do tutor) e as consultas agendadas.
- **Gerente da clínica:** acompanha o saldo devedor dos tutores.

## Requisitos funcionais
1. O sistema deve permitir cadastrar, listar, buscar, atualizar e inativar **tutores**.
2. O sistema deve permitir cadastrar, listar, buscar, atualizar e inativar **pets**, vinculados a um tutor ativo.
3. O sistema deve exibir, ao consultar um pet, os dados do seu tutor.
4. O sistema deve permitir cadastrar, listar, buscar, atualizar e inativar **veterinários**, sem repetir o CRMV.
5. O sistema deve permitir **agendar consultas** para um pet ativo com um veterinário ativo, informando data/hora, motivo e valor.
6. O sistema não deve permitir duas consultas agendadas para o mesmo veterinário no mesmo horário.
7. O sistema deve lançar o valor da consulta no **saldo devedor do tutor** ao agendá-la.
8. O sistema deve permitir **cancelar** uma consulta, abatendo o valor do saldo devedor do tutor.
9. O sistema não deve permitir inativar um tutor com saldo devedor.
10. O sistema deve informar erro claro (e desfazer o que foi salvo) quando outro serviço estiver fora do ar ou recusar a operação.

## Descritivo técnico

Cada microsserviço tem sua pasta, sua porta e seu banco SQLite próprio. Um serviço **nunca** acessa o banco de outro: só conversa por HTTP, guardando apenas o `id` do outro serviço (sem ForeignKey).

| Microsserviço | Porta | Banco | Função |
|---|---|---|---|
| `servico_tutores` | 5001 | `servico_tutores.db` | Cadastro de tutores (donos) e controle do **saldo devedor**. |
| `servico_pets` | 5002 | `servico_pets.db` | Cadastro dos animais; cada pet pertence a um `tutor_id`. |
| `servico_veterinarios` | 5003 | `servico_veterinarios.db` | Cadastro dos veterinários (nome, CRMV, especialidade). |
| `servico_consultas` | 5004 | `servico_consultas.db` | Agendamento e cancelamento de consultas; orquestra os outros três. |

Estrutura de cada serviço (igual à atividade guiada): `app.py` (Flask, logs, rota `/api/health`), `models.py`, `regras.py` (regras de negócio), `rotas.py` (API REST), `erros.py` e `integracao.py` (chamadas HTTP com `requests`, tempo limite e mensagem de erro clara).

### Integrações

| # | Tipo | Quem chama | Quem responde | Rota usada | O que faz |
|---|---|---|---|---|---|
| 1 | Busca | Pets | Tutores | `GET /api/tutores/{id}/ativo` | Ao cadastrar/atualizar um pet, valida que o tutor existe e está ativo. |
| 2 | Busca | Pets | Tutores | `GET /api/tutores/{id}` | Ao consultar um pet, exibe os dados do tutor junto. |
| 3 | Busca | Consultas | Pets | `GET /api/pets/{id}/ativo` | Ao agendar, valida que o pet está ativo e descobre o `tutor_id`. |
| 4 | Busca | Consultas | Veterinários | `GET /api/veterinarios/{id}/ativo` | Ao agendar, valida que o veterinário está ativo. |
| 5 | **Alteração** | Consultas | Tutores | `PATCH /api/tutores/{id}/debito` | Ao agendar, soma o valor à dívida do tutor; ao cancelar, abate. |

### Tratamento de falhas
- **Serviço fora do ar / lento:** `integracao.py` usa tempo limite (5 s, configurável por `TIMEOUT_INTEGRACAO`) e devolve HTTP 400 com mensagem clara (ex.: _"O serviço TUTORES está indisponível. Tente mais tarde."_). Buscas (`GET`) tentam 2 vezes; alterações têm uma só tentativa, para nunca somar a dívida duas vezes.
- **Compensação ao agendar:** a consulta é salva e, se o lançamento da dívida no Tutores falhar, a consulta é **apagada** e o cliente recebe `"Consulta NÃO agendada (desfeita)"`.
- **Cancelamento seguro:** a consulta só vira `cancelada` depois que o abatimento da dívida for aceito; se falhar, continua `agendada`.
- **Degradação suave:** se o Tutores estiver fora do ar, `GET /api/pets/{id}` ainda devolve o pet, com `tutor: null` e um `aviso`.
- **Observabilidade:** cada serviço imprime no terminal o que recebe e quem chama (`[PETS] >>> ligando para TUTORES: GET ...`).

### Dados iniciais
Cada serviço cria um registro de exemplo ao iniciar com o banco vazio (necessário no Render gratuito, onde o `.db` é apagado): tutor **Maria Silva** (id 1), pet **Rex** (id 1, do tutor 1) e veterinária **Dra. Ana Costa** (id 1). O serviço de consultas começa vazio — agendar uma consulta é a própria demonstração.

## Como executar (local)
1. `py -m venv .venv` e `.venv\Scripts\Activate.ps1`
2. `pip install -r requirements.txt`
3. No VS Code: _Executar e Depurar_ > **Iniciar os 4 serviços** (ou dois cliques em `iniciar_servicos.bat`).
4. Importar `thunder-client-colecao.json` no Thunder Client e rodar a pasta **Integrações** na ordem (0 a 9).

Roteiro de demonstração: no passo 2 a consulta é agendada e a dívida da Maria vai a R$ 150; no passo 6 a consulta é cancelada e a dívida volta a zero; no passo 8, **desligue o serviço de Tutores** e tente agendar: a resposta é um erro claro e a consulta não fica salva (passo 9).

## Publicação (Render)
Cada serviço é um _Web Service_ separado apontando para sua pasta (_Root Directory_ = `servico_<nome>`):
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app --timeout 120`
- **Variáveis de ambiente** (use a URL pública de cada serviço, sem barra no final):
  - `servico_pets`: `TUTORES_URL`
  - `servico_consultas`: `PETS_URL`, `VETERINARIOS_URL`, `TUTORES_URL`
  - opcional em todos: `TIMEOUT_INTEGRACAO=70` (permite esperar um serviço dormindo acordar)

Antes da demonstração, chame `/api/health` de cada serviço para acordá-los.

| Serviço | URL publicada |
|---|---|
| Tutores | _preencher_ |
| Pets | _preencher_ |
| Veterinários | _preencher_ |
| Consultas | _preencher_ |