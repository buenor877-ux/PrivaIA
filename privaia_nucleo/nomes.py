"""Nomes de pessoas (e de empresas, que muitas vezes são o nome do dono).

Duas formas:
1. Regra dos prefixos: o que vem depois de "PIX REC", "PAGTO", "Salário"... é um nome.
   Funciona com o texto em maiúsculas dos bancos.
2. spaCy (opcional): acha nomes no meio de uma frase.
"""

import re
import unicodedata

_PREFIXO = (
    r"(?<!\w)(?i:PIX\s+REC|PIX\s+ENV|TRANSF\s+PIX\s+(?:RECEBIDA|ENVIADA)"
    r"|PIX\s+(?:recebido\s+de|enviado\s+para)|PAGTO|Recebimento\s+cliente"
    r"|Pagamento\s+fornecedor|Sal[áa]rio|(?:TED|DOC)\s+(?:de|para))[ \t]+"
)
# Uma palavra que começa com maiúscula, como "Maria", "SOUZA", "Ltda." ou "S/A".
_PALAVRA = r"[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'./]*"
# Ligações que podem aparecer no meio de um nome.
_LIGACAO = r"(?:[ \t]+(?:de|da|do|dos|das|e|&|-))*"
# Há sobrenomes que começam pela ligação, como "da Mota" e "DAS NEVES".
_INICIO = r"(?:(?:de|da|do|dos|das)[ \t]+)?"
_NOME = re.compile(
    rf"{_PREFIXO}({_INICIO}{_PALAVRA}(?:,?{_LIGACAO}[ \t]+(?!(?:NF|CPF|CNPJ|REF)\b){_PALAVRA})*)"
)

# Começos de descrição que são despesas, não nomes.
_DESPESAS = frozenset(
    {
        "ALUGUEL", "ENERGIA", "INTERNET", "AGUA", "TELEFONE", "DARF",
        "IOF", "TARIFA", "TAR", "IMPOSTO", "BOLETO",
    }
)
# Palavras do banco que o spaCy às vezes junta ao nome (ou toma por um nome).
_PALAVRAS_DO_BANCO = frozenset(
    {
        "PIX", "REC", "ENV", "TRANSF", "TED", "DOC", "PAGTO", "PAGAMENTO",
        "RECEBIMENTO", "CLIENTE", "FORNECEDOR", "SALARIO", "RECEBIDA", "ENVIADA",
    }
)


def _sem_acentos(texto):
    normalizado = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in normalizado if not unicodedata.combining(c)).upper()


def _parece_nome(trecho):
    palavras = _sem_acentos(trecho).split()
    if not palavras or palavras[:2] == ["DAS", "SIMPLES"]:  # o imposto "DAS Simples Nacional"
        return False
    return palavras[0] not in _DESPESAS


def _sem_palavras_do_banco(trecho):
    """"Salário Ana Lima" vira "Ana Lima"."""
    while trecho:
        primeira, _, resto = trecho.partition(" ")
        if _sem_acentos(primeira) not in _PALAVRAS_DO_BANCO:
            break
        trecho = resto.lstrip()
    return trecho


def encontrar_nomes_por_prefixo(texto):
    return [nome for nome in _NOME.findall(texto) if _parece_nome(nome)]


def encontrar_nomes_por_modelo(texto, modelo):
    """Nomes de pessoas que o spaCy reconhece. Ignora o que já virou etiqueta."""
    candidatos = (
        _sem_palavras_do_banco(entidade.text)
        for entidade in modelo(texto).ents
        if entidade.label_ == "PER" and not set("[]_") & set(entidade.text)
    )
    return [
        nome for nome in candidatos if any(c.isalpha() for c in nome) and _parece_nome(nome)
    ]


def carregar_modelo(nome="pt_core_news_sm"):
    """Carrega o modelo de português do spaCy. Precisa de `pip install privaia[nomes]`.

    Se o spaCy ou o modelo não estiverem instalados, dá erro: é melhor parar do que
    mandar um texto para a IA achando que os nomes foram escondidos.
    """
    import spacy

    return spacy.load(nome)
