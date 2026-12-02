# APP-04 · CrossCheck Registral & Validadores Especializados

Prova de Conceito (PoC) desenvolvida no âmbito da disciplina **INE5448 — Inteligência Artificial e Segurança** (Universidade Federal de Santa Catarina — UFSC), voltada à validação preventiva, explicável e auditável de assentos de óbito na etapa de pré-lavratura em serventias de Registro Civil das Pessoas Naturais (RCPN).

## Visão Geral da Solução

O **APP-04** atua como uma camada de verificação multifonte (*CrossCheck*) entre três origens de dados:
1. **Digitação do Escrevente** (`DIGITADO_USUARIO`)
2. **Extração por OCR da Declaração de Óbito** (`OCR_DECLARACAO_OBITO`)
3. **Base Estruturada de Referência / CPF** (`BASE_ESTRUTURADA_CPF`)

A arquitetura combina **validadores determinísticos especializados**, **comparação textual/fonética** e **Abstenção Calibrada** sob o paradigma *Human-in-the-Loop*, emitindo pareceres tripartites:
- `COMPATIBLE`: Fontes convergentes e regras íntegras (despacho automático liberado).
- `INCONCLUSIVE`: Baixa confiança de OCR (`< 0,75`) ou zona de ambiguidade fonética/ortográfica (`0,60 <= score < 0.90`), direcionando o caso para revisão humana assistida.
- `DIVERGENT`: Violação cronológica, biológica ou de filiação detectada (bloqueio preventivo com justificativa explicável).

## Estrutura do Repositório

```text
app04/
├── modelos/
│   └── esquemas.py                   # Contratos de dados Pydantic v2 e Matriz de Evidências
├── nucleo/
│   ├── normalizador.py               # Normalização NFD, Jaro-Winkler e Metaphone PT-BR
│   ├── death_guard.py                # Validador de inviolabilidade cronológica vital
│   ├── parent_guard.py               # Validador de inversão de filiação e janela biológica
│   └── evaluator.py                  # Benchmark calibrado em lote sintético
├── gerador/
│   └── dados_sinteticos.py           # Gerador sintético anônimo (conformidade LGPD)
├── painel_visual.py                  # Interface web HTML5/JS lado a lado (Human-in-the-Loop)
├── teste_independente_holdout.py     # Avaliação hold-out independente (N=300, seed=2026)
├── main.py                           # API RESTful FastAPI, autenticação X-API-Key e QualityGate
├── requirements.txt                  # Dependências do projeto
└── README.md                         # Documentação e guia de reprodução
```

## Requisitos do Ambiente

- **Python:** 3.11 ou superior
- **Dependências:** `fastapi`, `uvicorn[standard]`, `pydantic` (v2)

## Instalação e Configuração

1. Clone o repositório e acesse o diretório do projeto:
   ```bash
   git clone [https://github.com/EricAlexCardosoFriess/app04.git](https://github.com/EricAlexCardosoFriess/app04.git)
   cd app04
   ```

2. Crie e ative um ambiente virtual Python:
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # Linux / macOS
   # venv\Scripts\activate         # Windows (PowerShell/CMD)
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

## Execução da Aplicação

### 1. Subir o Servidor da API FastAPI e o Painel Visual
```bash
uvicorn main:app --reload
```
- **Painel de Revisão Visual (Human-in-the-Loop):** [http://127.0.0.1:8000/painel](http://127.0.0.1:8000/painel)
- **Documentação Interativa (Swagger UI):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Chave de API padrão (PoC):** `poc-ine5448-secret-key` (enviada no cabeçalho HTTP `X-API-Key`)

### 2. Executar os Benchmarks de Avaliação
- **Avaliação Calibrada ($N=100$):**
  ```bash
  python nucleo/evaluator.py
  ```
- **Avaliação Independente *Hold-out* ($N=300$, `seed=2026`):**
  ```bash
  python teste_independente_holdout.py
  ```

