"""O "telefone" deste serviço para falar com os outros serviços.

Uso (dentro de regras.py):
    import integracao
    resposta = integracao.chamar("PETS", "GET", "/api/pets/1/ativo")

Os endereços podem ser trocados por variáveis de ambiente (útil no Render):
    PETS_URL=https://vetcare-pets.onrender.com
"""
import os

import requests

from erros import RegraDeNegocioError

# Use 127.0.0.1 e não "localhost": no Windows, "localhost" pode tentar IPv6 antes
# e deixar a chamada lenta.
URLS = {
    "TUTORES": os.environ.get("TUTORES_URL", "http://127.0.0.1:5001"),
    "PETS": os.environ.get("PETS_URL", "http://127.0.0.1:5002"),
    "VETERINARIOS": os.environ.get("VETERINARIOS_URL", "http://127.0.0.1:5003"),
    "CONSULTAS": os.environ.get("CONSULTAS_URL", "http://127.0.0.1:5004"),
}
# Tempo limite de cada chamada. No Render gratuito o serviço pode estar dormindo
# (~1 min para acordar); nesse caso aumente com a variável TIMEOUT_INTEGRACAO.
TIMEOUT = float(os.environ.get("TIMEOUT_INTEGRACAO", "5"))
TENTATIVAS_GET = 2  # buscas (GET) podem ser repetidas com segurança; alterações NÃO
EU = "VETERINARIOS"


def chamar(destino, metodo, caminho, **kwargs):
    """Faz a chamada HTTP e mostra no terminal. Se o destino falhar, vira erro 400 claro.

    - GET: tenta até TENTATIVAS_GET vezes (o serviço pode estar acordando).
    - POST/PUT/PATCH: uma única tentativa, para nunca aplicar a alteração duas vezes.
    """
    tentativas = TENTATIVAS_GET if metodo.upper() == "GET" else 1
    for tentativa in range(1, tentativas + 1):
        print(f"[{EU}]   >>> ligando para {destino}: {metodo} {caminho} "
              f"(tentativa {tentativa}/{tentativas})", flush=True)
        try:
            resposta = requests.request(metodo, URLS[destino] + caminho,
                                        timeout=TIMEOUT, **kwargs)
        except requests.exceptions.ConnectionError:
            print(f"[{EU}]   <<< {destino} não atendeu (fora do ar?)", flush=True)
            if tentativa == tentativas:
                raise RegraDeNegocioError(
                    f"O serviço {destino} está indisponível. Tente mais tarde.")
        except requests.exceptions.Timeout:
            print(f"[{EU}]   <<< {destino} demorou demais (timeout)", flush=True)
            if tentativa == tentativas:
                raise RegraDeNegocioError(f"O serviço {destino} demorou demais (timeout).")
        else:
            print(f"[{EU}]   <<< {destino} respondeu {resposta.status_code}", flush=True)
            return resposta
