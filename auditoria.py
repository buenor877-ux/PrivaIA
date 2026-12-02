import hashlib
import hmac
import os
import sqlite3
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()
CHAVE = os.getenv("CHAVE_AUDITORIA")
ARQUIVO = os.getenv("ARQUIVO_AUDITORIA", "auditoria.db")


def conferir_chave():
    """Para antes de chamar a IA se a CHAVE_AUDITORIA não estiver no .env."""
    if not CHAVE:
        raise RuntimeError("A CHAVE_AUDITORIA não está configurada no .env.")


def gerar_hash(dado):
    """Gera a impressão digital do dado com HMAC-SHA256: não dá para voltar ao dado original."""
    if isinstance(dado, str):
        dado = dado.encode("utf-8")
    chave = CHAVE.encode("utf-8")
    return hmac.new(chave, dado, hashlib.sha256).hexdigest()


def criar_tabela():
    """Cria a tabela de auditoria e fecha a conexão."""
    conexao = sqlite3.connect(ARQUIVO)
    conexao.execute(
        "CREATE TABLE IF NOT EXISTS registros ("
        "id INTEGER PRIMARY KEY, "
        "data_hora TEXT, "
        "tipo_dado TEXT, "
        "impressao_digital TEXT, "
        "ia_utilizada TEXT, "
        "aviso INTEGER)"
    )
    conexao.commit()
    conexao.close()


def registrar(tipo, dado, modelo, aviso):
    """Registra o hash do dado e os metadados da auditoria."""
    criar_tabela()
    data_hora = datetime.now().isoformat(timespec="seconds")
    impressao_digital = gerar_hash(dado)
    conexao = sqlite3.connect(ARQUIVO)
    conexao.execute(
        "INSERT INTO registros (data_hora, tipo_dado, impressao_digital, ia_utilizada, aviso) "
        "VALUES (?, ?, ?, ?, ?)",
        (data_hora, tipo, impressao_digital, modelo, aviso),
    )
    conexao.commit()
    conexao.close()
