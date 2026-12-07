"""Dados bancários: agência, conta e chave PIX aleatória.

Agência e conta só são reconhecidas quando vêm depois da palavra ("ag", "conta",
"c/c"...). Sem isso, qualquer número do texto seria tomado por uma conta.
"""

import re

_NUMERO = r"\s*(?:n[ºo°]\.?\s*)?[:\-]?\s*"
# Não pode continuar em mais dígitos nem ser a parte inteira de um valor (1500,00).
_FIM = r"(?!\d|[.,]\d)"

_AGENCIA = re.compile(
    rf"(?<!\w)(?:ag[êe]ncia|ag\.?){_NUMERO}(\d{{3,5}}(?:-[\dx])?){_FIM}", re.IGNORECASE
)
_CONTA = re.compile(
    rf"(?<!\w)(?:conta(?:\s+corrente|\s+poupan[çc]a)?|c/c|cc|cta\.?){_NUMERO}"
    rf"(\d{{3,12}}(?:-?[\dx])?){_FIM}",
    re.IGNORECASE,
)
# A chave aleatória do PIX tem o formato de um UUID: 8-4-4-4-12 letras e números.
_CHAVE_PIX = re.compile(
    r"(?<![\w-])[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?![\w-])",
    re.IGNORECASE,
)


def encontrar_agencias(texto):
    return _AGENCIA.findall(texto)


def encontrar_contas(texto):
    return _CONTA.findall(texto)


def encontrar_chaves_pix(texto):
    return _CHAVE_PIX.findall(texto)
