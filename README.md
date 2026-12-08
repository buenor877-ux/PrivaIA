# PrivaIA

Protege dados pessoais no uso de IA nas empresas.

**Teste online:** https://privaia-leonardo.streamlit.app

📄 [Documento completo do projeto](docs/PrivaIA-Projeto-v2.pdf)

O PrivaIA fica entre as pessoas da empresa e a inteligência artificial. Antes de um texto ser enviado para uma IA, ele detecta e esconde os dados pessoais. A IA faz o trabalho dela com o texto protegido, e a resposta volta com os dados originais recolocados, sem que eles tenham saído da empresa.

## Vitrine

Uma página para testar o mascaramento no navegador, com dados fictícios: https://privaia-leonardo.streamlit.app. Ela não chama a IA e não guarda o que é digitado.

![Vitrine do PrivaIA](imagens/vitrine.png)

Para abrir no seu computador:
```bash
streamlit run vitrine.py
```

## Como funciona

```
Texto original:   Meu CPF é 111.444.777-35 e meu e-mail é teste@exemplo.com
Enviado à IA:     Meu CPF é [CPF_1] e meu e-mail é [EMAIL_1]
Resposta da IA:   Recebido! Seu CPF é [CPF_1] e seu e-mail é [EMAIL_1].
Resposta final:   Recebido! Seu CPF é 111.444.777-35 e seu e-mail é teste@exemplo.com.
```

1. **Detecta** os dados pessoais no texto.
2. **Mascara** cada dado com uma etiqueta, como `[CPF_1]`.
3. **Envia** o texto mascarado para a IA (Gemini).
4. **Restaura** os dados originais na resposta e avisa se a IA alterou alguma etiqueta.
5. **Registra** uma auditoria em SQLite, guardando um hash (HMAC) no lugar do dado.

## O que detecta hoje

| Dado | Validação |
|---|---|
| CPF | dígitos verificadores |
| CNPJ | dígitos verificadores |
| Cartão | algoritmo de Luhn |
| E-mail | formato |
| Telefone | formato |
| Chave PIX aleatória | formato |
| Agência e conta | número depois das palavras "ag", "agência", "conta", "c/c" |
| Nomes | o que vem depois de "PIX REC", "PAGTO", "Salário"...; com o spaCy, também no meio de frases |

Limites: nomes escritos só em minúsculas não são reconhecidos, e a vitrine não usa o spaCy.

## Como biblioteca

O detector é instalável e não depende de mais nada:

```bash
pip install .            # só as regras
pip install ".[nomes]"   # com o spaCy (o modelo pt_core_news_sm é instalado à parte)
```

```python
from privaia_nucleo import Mascarador

mascarador = Mascarador()
protegidos = mascarador.mascarar_todos(["PIX REC MARIA S SOUZA", "Salário Ana Lima"])
resposta = mascarador.restaurar("Recebido de [NOME_1].")
```

## Tecnologias

- **Python** e **pytest**
- **FastAPI**: API com as rotas `/mascarar` e `/perguntar`
- **Google Gemini**: a IA
- **SQLite**: auditoria
- **Docker e Docker Compose**: a API e o n8n em containers, ligados juntos com um comando
- **n8n**: automação por Webhook chamando a API
- **Streamlit**: a vitrine para testar no navegador

## Como rodar

Crie um arquivo `.env` na pasta do projeto:
```
GEMINI_API_KEY=sua_chave_do_gemini
CHAVE_AUDITORIA=uma_chave_secreta_qualquer
CHAVE_API=uma_chave_para_a_api
```

### Com Docker
```bash
docker compose up --build
```
Isso sobe a API em http://localhost:8000/docs e o n8n em http://localhost:5678.

Para desligar:
```bash
docker compose down
```
Os volumes `privaia-dados` e `n8n_data` guardam a auditoria e os dados do n8n, mesmo depois do `down`.

### Sem Docker
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
fastapi dev api.py
```
### Chave da API
A rota `/perguntar` só responde com a chave da API no cabeçalho `X-API-Key`. Sem a chave, ou com a chave errada, devolve o erro 401. As rotas `/` e `/mascarar` continuam abertas.

```bash
curl -X POST http://localhost:8000/perguntar -H "X-API-Key: sua_chave" -H "Content-Type: application/json" -d "{\"texto\": \"Meu CPF é 529.982.247-25\"}"
```

### Testes
```bash
python -m pytest
```

### n8n
O fluxo está em `n8n/privaia-webhook.json`. Importe no n8n e envie um POST para `/webhook/privaia` com `{"texto": "..."}`.

Dentro do Compose, o fluxo chama a API por `http://api:8000`, o nome do serviço no `docker-compose.yml`.

## Próximos passos

- Detectar endereços
- Suportar outras IAs além do Gemini

## Privacidade

Os testes e exemplos usam **apenas dados fictícios**. As chaves ficam no `.env`, que não vai para o git.
