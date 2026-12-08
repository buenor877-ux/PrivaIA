from privaia_nucleo import Mascarador, mascarar, restaurar
from privaia_nucleo.bancarios import (
    encontrar_agencias,
    encontrar_chaves_pix,
    encontrar_contas,
)
from privaia_nucleo.nomes import encontrar_nomes_por_modelo, encontrar_nomes_por_prefixo

# Tudo aqui é inventado.
CHAVE = "3f2b8c1e-9a4d-4e7b-b2c6-1d5f8a9e0c47"


def test_agencia_e_conta():
    texto = "Depositar na Ag. 1234-5, conta corrente 98765-4"

    assert encontrar_agencias(texto) == ["1234-5"]
    assert encontrar_contas(texto) == ["98765-4"]
    assert mascarar(texto)[0] == "Depositar na Ag. [AGENCIA_1], conta corrente [CONTA_1]"


def test_agencia_e_conta_abreviadas():
    assert mascarar("AG 0001 CC 123456-7")[0] == "AG [AGENCIA_1] CC [CONTA_1]"


def test_numero_solto_e_valor_nao_sao_conta():
    assert encontrar_contas("Pedido 123456, total 1500,00") == []
    assert encontrar_contas("conta 1500,00") == []
    assert encontrar_agencias("pag 1234") == []


def test_chave_pix_aleatoria():
    assert encontrar_chaves_pix(f"Chave {CHAVE}.") == [CHAVE]
    assert mascarar(f"Minha chave PIX: {CHAVE}")[0] == "Minha chave PIX: [PIX_1]"


def test_cartao_com_tracos_nao_vira_telefone():
    mascarado, etiquetas = mascarar("Cartão 4111-1111-1111-1111")

    assert mascarado == "Cartão [CARTAO_1]"
    assert list(etiquetas) == ["[CARTAO_1]"]


def test_nomes_depois_dos_prefixos_dos_bancos():
    exemplos = {
        "PIX REC MARIA S SOUZA": "MARIA S SOUZA",
        "PIX ENV SILVA E FILHOS": "SILVA E FILHOS",
        "TRANSF PIX RECEBIDA JOAO DA MOTA": "JOAO DA MOTA",
        "PAGTO COSTA - ME": "COSTA - ME",
        "Pix recebido de ANA LIMA": "ANA LIMA",
        "Pix enviado para Rocha Ltda.": "Rocha Ltda.",
        "Recebimento cliente Dra. Lara Nunes - NF 123": "Dra. Lara Nunes",
        "Pagamento fornecedor Costa, Alves e Dias": "Costa, Alves e Dias",
        "Salário Bruno Peixoto": "Bruno Peixoto",
        "PAGTO DAS NEVES S/A": "DAS NEVES S/A",
        "Pagamento fornecedor da Mota": "da Mota",
    }
    for texto, nome in exemplos.items():
        assert encontrar_nomes_por_prefixo(texto) == [nome], texto


def test_despesa_nao_e_nome():
    for texto in ["PIX ENV ENERGIA ELETRICA", "PAGTO DAS SIMPLES NACIONAL", "TARIFA TED"]:
        assert encontrar_nomes_por_prefixo(texto) == [], texto


def test_nome_e_cpf_na_mesma_linha():
    mascarado, _ = mascarar("PIX REC MARIA S SOUZA 123.456.789-09")

    assert mascarado == "PIX REC [NOME_1] [CPF_1]"


def test_mesma_etiqueta_em_textos_diferentes():
    mascarador = Mascarador()

    saida = mascarador.mascarar_todos(["Falar com Ana Lima", "PIX REC Ana Lima"])

    assert saida == ["Falar com [NOME_1]", "PIX REC [NOME_1]"]
    assert mascarador.restaurar("Oi, [NOME_1].") == "Oi, Ana Lima."


def test_nome_curto_nao_estraga_outra_palavra():
    mascarado, etiquetas = mascarar("PIX REC ANA comprou BANANA")

    assert mascarado == "PIX REC [NOME_1] comprou BANANA"
    assert restaurar(mascarado, etiquetas) == "PIX REC ANA comprou BANANA"


class _Entidade:
    def __init__(self, text, label_):
        self.text = text
        self.label_ = label_


class _ModeloDeMentira:
    """Imita o spaCy: devolve as entidades combinadas que aparecem no texto."""

    def __init__(self, *entidades):
        self.entidades = entidades

    def __call__(self, texto):
        documento = type("Documento", (), {})()
        documento.ents = [e for e in self.entidades if e.text in texto]
        return documento


def test_modelo_acha_nome_no_meio_da_frase():
    modelo = _ModeloDeMentira(_Entidade("Carlos Reis", "PER"), _Entidade("Curitiba", "LOC"))

    mascarado, _ = mascarar("O Carlos Reis mora em Curitiba", modelo)

    assert mascarado == "O [NOME_1] mora em Curitiba"


def test_modelo_ignora_etiqueta_e_despesa():
    modelo = _ModeloDeMentira(_Entidade("[CPF_1]", "PER"), _Entidade("ENERGIA ELETRICA", "PER"))

    assert encontrar_nomes_por_modelo("[CPF_1] ENERGIA ELETRICA", modelo) == []


def test_modelo_nao_toma_palavra_do_banco_por_nome():
    modelo = _ModeloDeMentira(_Entidade("Salário", "PER"), _Entidade("Salário Ana Lima", "PER"))

    assert encontrar_nomes_por_modelo("Salário Ana Lima", modelo) == ["Ana Lima"]


def test_nome_curto_conhecido_nao_corta_um_nome_maior():
    modelo = _ModeloDeMentira(_Entidade("Ramos", "PER"))
    mascarador = Mascarador(modelo)

    saida = mascarador.mascarar_todos(["Falei com Ramos", "PAGTO Ramos Pires"])

    assert saida == ["Falei com [NOME_1]", "PAGTO [NOME_2]"]
