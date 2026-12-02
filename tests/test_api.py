import pytest
from fastapi.testclient import TestClient

import api
import auditoria
import privaia

app = api.app

# o "navegador de mentira" ligado na sua API
cliente = TestClient(app)


def test_status_responde_ok():
    resposta = cliente.get("/")

    # 200 é o código de "deu certo"
    assert resposta.status_code == 200
    # .json() transforma a resposta num dicionário
    assert resposta.json() == {"status": "ok"}


def test_mascarar_esconde_cpf_e_email():
    texto = "Meu CPF é 529.982.247-25 e meu e-mail é teste@exemplo.com"
    resposta = cliente.post("/mascarar", json={"texto": texto})

    dados = resposta.json()
    assert resposta.status_code == 200
    assert dados["encontrados"] == 2
    assert "529.982.247-25" not in dados["mascarado"]


def test_mascarar_sem_texto_da_erro():
    # pedido sem o campo "texto": o formulário Pedido deve recusar
    resposta = cliente.post("/mascarar", json={})

    assert resposta.status_code == 422


def test_perguntar_esconde_e_restaura(monkeypatch, tmp_path):
    # chaves falsas, só durante o teste
    monkeypatch.setattr(auditoria, "CHAVE", "chave-falsa")
    monkeypatch.setattr(api, "CHAVE_API", "chave-teste")

    # a auditoria grava num banco temporário, apagado no fim do teste
    monkeypatch.setattr(auditoria, "ARQUIVO", tmp_path / "teste.db")
    recebidos = []

    # IA de mentira: guarda o texto que recebeu e devolve o mesmo texto
    def perguntar_ia_falsa(texto):
        recebidos.append(texto)
        return texto

    # a troca é feita no privaia.py, o arquivo onde a perguntar_ia é usada
    monkeypatch.setattr(privaia, "perguntar_ia", perguntar_ia_falsa)
    # CPF fictício, válido só no cálculo
    cpf = "529.982.247-25"
    resposta = cliente.post(
        "/perguntar",
        headers={"X-API-Key": "chave-teste"},
        json={"texto": f"Meu CPF é {cpf}"},
    )

    assert resposta.status_code == 200

    dados = resposta.json()

    # o CPF não chegou à IA...
    assert cpf not in recebidos[0]

    # ...mas voltou na resposta final
    assert cpf in dados["resposta"]


def test_perguntar_sem_chave_da_401(monkeypatch):
    monkeypatch.setattr(api, "CHAVE_API", "chave-teste")

    resposta = cliente.post("/perguntar", json={"texto": "Qualquer coisa"})

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Chave API inválida"}


def test_perguntar_com_chave_errada_da_401(monkeypatch):
    monkeypatch.setattr(api, "CHAVE_API", "chave-teste")

    resposta = cliente.post(
        "/perguntar",
        headers={"X-API-Key": "chave-errada"},
        json={"texto": "Qualquer coisa"},
    )

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Chave API inválida"}


def test_sem_chave_auditoria_nao_chama_a_ia(monkeypatch):
    monkeypatch.setattr(auditoria, "CHAVE", None)
    chamadas = []

    def perguntar_ia_falsa(texto):
        chamadas.append(texto)
        return texto

    monkeypatch.setattr(privaia, "perguntar_ia", perguntar_ia_falsa)

    with pytest.raises(RuntimeError):
        privaia.perguntar_com_privacidade("Meu CPF é 529.982.247-25")

    assert chamadas == []
