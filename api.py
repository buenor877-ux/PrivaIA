import hmac
import os
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from detector import mascarar
from privaia import perguntar_com_privacidade

load_dotenv()
CHAVE_API = os.getenv("CHAVE_API")

# cria a API (é ela que vai "escutar" os pedidos)
app = FastAPI(title="PrivaIA")


# quando alguém pedir o endereço "/", roda a função logo abaixo
@app.get("/")
def status():
    # devolve um dicionário: o FastAPI transforma isso em resposta para quem pediu
    return {"status": "ok"}


# o "formulário": todo pedido precisa trazer um campo chamado texto
class Pedido(BaseModel):
    texto: str


@app.post("/mascarar")
def rota_mascarar(pedido: Pedido):
    # usa a mesma função do detector (ela devolve DUAS coisas)
    mascarado, etiquetas = mascarar(pedido.texto)

    # devolve só o texto mascarado e QUANTOS dados foram escondidos
    return {"mascarado": mascarado, "encontrados": len(etiquetas)}


@app.post("/perguntar", responses={401: {"description": "Chave API inválida"}})
def rota_perguntar(
    pedido: Pedido,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
):
    if not x_api_key or not hmac.compare_digest(x_api_key, CHAVE_API or ""):
        raise HTTPException(status_code=401, detail="Chave API inválida")
    return {"resposta": perguntar_com_privacidade(pedido.texto)}
