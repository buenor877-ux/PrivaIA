"""Encontra dados pessoais em um texto, troca cada um por uma etiqueta e desfaz a troca."""

import re

from privaia_nucleo.bancarios import (
    encontrar_agencias,
    encontrar_chaves_pix,
    encontrar_contas,
)
from privaia_nucleo.nomes import encontrar_nomes_por_modelo, encontrar_nomes_por_prefixo


def encontrar_emails(texto):
    # devolve uma lista com todos os emails encontrados no texto
    padrao = r"[A-Za-z0-9_+.-]+@(?:[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\.)+[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"
    return re.findall(padrao, texto)


def encontrar_telefones(texto):
    # devolve uma lista com todos os telefones encontrados no texto
    padrao = r"(?<!\d)(?:\+?\d{2}\s*)?(?:\(\d{2}\)\s*)?\d{4,5}-?\d{4}(?!\d)"
    return re.findall(padrao, texto)


def encontrar_cartoes(texto):
    candidatos = re.findall(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)", texto)
    return [candidato for candidato in candidatos if validar_cartao(candidato)]


def so_numeros(texto):
    # devolve só os dígitos do texto
    numeros = ""
    for c in texto:
        if c.isdigit():
            numeros += c
    return numeros


def validar_cpf(cpf):
    # 1. Deixar só os números
    numeros = so_numeros(cpf)

    # 2. Se não tiver 11 dígitos, devolver False
    if len(numeros) != 11:
        return False

    # 3. Se todos os dígitos forem iguais, devolver False
    if len(set(numeros)) == 1:
        return False

    # 4. Calcular o 1º dígito verificador
    soma = sum(
        int(digito) * peso for digito, peso in zip(numeros[:9], range(10, 1, -1))
    )
    resto = soma % 11
    primeiro = 0 if resto < 2 else 11 - resto

    # 5. Calcular o 2º dígito verificador
    soma = sum(
        int(digito) * peso for digito, peso in zip(numeros[:9], range(11, 2, -1))
    )
    soma += primeiro * 2
    resto = soma % 11
    segundo = 0 if resto < 2 else 11 - resto

    # 6. Comparar os dois com os dois últimos dígitos do CPF
    return numeros.endswith(f"{primeiro}{segundo}")


def validar_cnpj(cnpj):
    # 1. Deixar só os números
    numeros = so_numeros(cnpj)

    # 2. Se não tiver 14 dígitos, devolver False
    if len(numeros) != 14:
        return False

    # 3. Se todos os dígitos forem iguais, devolver False
    if len(set(numeros)) == 1:
        return False

    # 4. Calcular o 1º dígito verificador
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(digito) * peso for digito, peso in zip(numeros[:12], pesos))
    resto = soma % 11
    primeiro = 0 if resto < 2 else 11 - resto

    # 5. Calcular o 2º dígito verificador
    pesos = [6] + pesos
    soma = sum(int(digito) * peso for digito, peso in zip(numeros[:12], pesos))
    soma += primeiro * pesos[-1]
    resto = soma % 11
    segundo = 0 if resto < 2 else 11 - resto

    # 6. Comparar os dois com os dois últimos dígitos do CNPJ
    return numeros.endswith(f"{primeiro}{segundo}")


def validar_cartao(cartao):
    # Deixar só os números e validar o tamanho
    numeros = so_numeros(cartao)
    if not 13 <= len(numeros) <= 19:
        return False

    # Aplicar o algoritmo de Luhn da direita para a esquerda
    soma = 0
    dobrar = False
    for digito in reversed(numeros):
        valor = int(digito)
        if dobrar:
            valor *= 2
            if valor > 9:
                valor -= 9
        soma += valor
        dobrar = not dobrar

    return soma % 10 == 0


def encontrar_cpfs(texto):
    # 1. Achar todos os candidatos com re.findall
    padrao = r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)"
    candidatos = re.findall(padrao, texto)
    # 2. Devolver só os candidatos que passam no validar_cpf
    return [candidato for candidato in candidatos if validar_cpf(candidato)]


def encontrar_cnpjs(texto):
    # Encontrar candidatos e devolver apenas os CNPJs válidos
    padrao = r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?-?\d{4}-?\d{2}(?!\d)"
    candidatos = re.findall(padrao, texto)
    return [candidato for candidato in candidatos if validar_cnpj(candidato)]


# A ordem importa: cada tipo procura no texto que os anteriores já mascararam.
# Assim um pedaço de chave PIX ou de cartão não é lido de novo como telefone.
TIPOS = [
    ("EMAIL", encontrar_emails),
    ("PIX", encontrar_chaves_pix),
    ("CPF", encontrar_cpfs),
    ("CNPJ", encontrar_cnpjs),
    ("CARTAO", encontrar_cartoes),
    ("AGENCIA", encontrar_agencias),
    ("CONTA", encontrar_contas),
    ("TELEFONE", encontrar_telefones),
    ("NOME", encontrar_nomes_por_prefixo),
]


class Mascarador:
    """Mascara um ou vários textos usando as mesmas etiquetas.

    O mesmo dado recebe sempre a mesma etiqueta, e um dado visto em um texto
    também é escondido nos outros. `modelo` é um modelo do spaCy já carregado
    (ver `privaia_nucleo.nomes.carregar_modelo`), para achar nomes fora dos prefixos.
    """

    def __init__(self, modelo=None):
        self._modelo = modelo
        self._contagem = {}
        self._marcador_por_dado = {}
        self.dados_por_marcador = {}

    def mascarar(self, texto):
        self._detectar(texto)
        return self._aplicar(texto)

    def mascarar_todos(self, textos):
        """Mascara uma lista de textos. Primeiro reconhece tudo, depois troca em todos."""
        textos = list(textos)
        for texto in textos:
            self._detectar(texto)
        return [self._aplicar(texto) for texto in textos]

    def restaurar(self, texto):
        return restaurar(texto, self.dados_por_marcador)

    def _detectar(self, texto):
        detectores = list(TIPOS)
        if self._modelo is not None:
            detectores.append(("NOME", lambda t: encontrar_nomes_por_modelo(t, self._modelo)))

        # Os detectores olham o texto original, escondendo só o que acharam nele mesmo.
        # Um dado conhecido de outro texto não pode atrapalhar a leitura deste.
        restante = texto
        for tipo, encontrar in detectores:
            achados = encontrar(restante)
            for dado in achados:
                self._registrar(tipo, dado, texto)
            restante = self._aplicar(restante, achados)

    def _registrar(self, tipo, dado, texto):
        if dado in self._marcador_por_dado:
            return
        numero = self._contagem.get(tipo, 0) + 1
        marcador = f"[{tipo}_{numero}]"
        # Se o texto original já tiver essa etiqueta escrita, usa o próximo número.
        while marcador in texto:
            numero += 1
            marcador = f"[{tipo}_{numero}]"

        self._contagem[tipo] = numero
        self._marcador_por_dado[dado] = marcador
        self.dados_por_marcador[marcador] = dado

    def _aplicar(self, texto, dados=None):
        # Os maiores primeiro, e só como palavra inteira: "ANA" não mexe em "BANANA".
        dados = self._marcador_por_dado if dados is None else set(dados)
        for dado in sorted(dados, key=len, reverse=True):
            marcador = self._marcador_por_dado[dado]
            texto = re.sub(rf"(?<!\w){re.escape(dado)}(?!\w)", lambda _, m=marcador: m, texto)
        return texto


def mascarar(texto, modelo=None):
    mascarador = Mascarador(modelo)
    mascarado = mascarador.mascarar(texto)
    return mascarado, mascarador.dados_por_marcador


def restaurar(texto, dados_por_marcador):
    restaurado = texto
    for marcador, dado in dados_por_marcador.items():
        restaurado = restaurado.replace(marcador, dado)
    return restaurado


def sobrou_etiqueta(texto):
    # True se ainda tiver alguma etiqueta, como [CPF_1] ou [cpf_1]
    padrao = r"\[[A-Za-z]+_\d+\]"
    return re.search(padrao, texto) is not None
