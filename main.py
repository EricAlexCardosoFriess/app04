from fastapi import FastAPI, HTTPException, status, Depends, Security
from fastapi.security import APIKeyHeader
from datetime import datetime
from typing import List, Dict, Any

from modelos.esquemas import (
    RequisicaoAssentoObito,
    MatrizEvidenciasAtributo,
    EvidenciaFonte,
    StatusConflito,
    OrigemFonte
)
from nucleo.normalizador import TextNormalizer
from nucleo.death_guard import DeathGuard
from nucleo.parent_guard import ParentGuard
from gerador.dados_sinteticos import GeradorDadosSinteticos
from fastapi.responses import HTMLResponse
from painel_visual import gerar_html_painel

API_KEY_NAME = "X-API-Key"
API_KEY_SECRET = "poc-ine5448-secret-key"

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


def verificar_api_key(api_key: str = Security(api_key_header)):
    if api_key != API_KEY_SECRET:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acesso não autorizado: API Key inválida ou ausente no cabeçalho X-API-Key."
        )
    return api_key


app = FastAPI(
    title="APP-04: CrossCheck Registral e Validadores Especializados",
    description="API de validação multifonte e checagem contextual para pré-lavratura de assento de óbito.",
    version="0.3.0"
)


@app.get("/", tags=["Healthcheck"])
def healthcheck():
    return {
        "status": "online",
        "modulo": "APP-04 - CrossCheck Registral",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/v1/sintetico/amostra", tags=["Dados Sintéticos"], dependencies=[Depends(verificar_api_key)])
def obter_amostra_sintetica(seed: int = 42):
    amostras = GeradorDadosSinteticos.gerar_dataset(total_amostras=1, seed=seed)
    return amostras[0]


@app.post(
    "/api/v1/validar/assento",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    tags=["Pipeline de Validação"],
    dependencies=[Depends(verificar_api_key)]
)
def validar_assento_obito(payload: RequisicaoAssentoObito):
    if not payload.atributos:
        raise HTTPException(
            status_code=400,
            detail="A requisição deve conter ao menos um atributo na Matriz de Evidências."
        )

    relatorio_atributos: List[Dict[str, Any]] = []
    alertas_criticos: List[str] = []
    houve_inconclusivo: bool = False

    valores_campos: Dict[str, str] = {}
    datas_campo: Dict[str, Any] = {}

    for attr in payload.atributos:
        campo_nome = attr.campo
        status_atributo = attr.status_consolidado
        score_sim = attr.score_similaridade
        explicacao = attr.explicacao

        # Processamento das evidências individuais
        for ev in attr.evidencias:
            norm = TextNormalizer.normalizar(ev.valor_bruto)
            valores_campos[f"{campo_nome}_{ev.origem.value}"] = norm

            if "data" in campo_nome.lower():
                try:
                    datas_campo[campo_nome] = datetime.fromisoformat(ev.valor_bruto)
                except Exception:
                    pass

        # HIERARQUIA DE DECISÃO DO ATRIBUTO:
        # Se o atributo já vem como INCONCLUSIVE (baixa confiança no OCR/scanner),
        # prioriza-se a Abstenção Calibrada e NÃO se gera alerta crítico textual.
        if status_atributo == StatusConflito.INCONCLUSIVE:
            houve_inconclusivo = True
        elif score_sim < 0.60 and status_atributo != StatusConflito.COMPATIBLE:
            status_atributo = StatusConflito.DIVERGENT
            explicacao = f"Divergência textual acentuada (similaridade: {score_sim * 100:.1f}%)."
            alertas_criticos.append(f"Divergência textual grave no campo '{campo_nome}'.")

        relatorio_atributos.append({
            "campo": campo_nome,
            "status": status_atributo,
            "score_similaridade": score_sim,
            "explicacao": explicacao
        })

    # 1. Execução das regras do DeathGuard (Cronologia Vital - Erro Grave Real)
    if "data_nascimento" in datas_campo and "data_obito" in datas_campo:
        res_death = DeathGuard.validar_cronologia(
            data_nascimento=datas_campo["data_nascimento"],
            data_obito=datas_campo["data_obito"]
        )
        if res_death["status"] == StatusConflito.DIVERGENT:
            alertas_criticos.append(res_death["mensagem"])

    # 2. Execução das regras do ParentGuard (Inversão de Filiação - Erro Grave Real)
    declarante = valores_campos.get("nome_declarante_DIGITADO_USUARIO", "")
    falecido = valores_campos.get("nome_falecido_DIGITADO_USUARIO", "")
    pai = valores_campos.get("nome_pai_DIGITADO_USUARIO", "")
    mae = valores_campos.get("nome_mae_DIGITADO_USUARIO", "")

    if declarante and (pai or mae):
        res_parent = ParentGuard.validar_inversao_filiacao(
            nome_declarante=declarante,
            nome_falecido=falecido,
            nome_pai=pai,
            nome_mae=mae
        )
        if res_parent["inversao_detectada"]:
            alertas_criticos.append(res_parent["mensagem"])

    # Consolidação final do Parecer Global para o QualityGate (REF-11)
    # Erros críticos reais (cronologia/filiação) geram DIVERGENT.
    # Ruídos de OCR/scanner geram INCONCLUSIVE (Abstenção Calibrada).
    if alertas_criticos:
        parecer_global = StatusConflito.DIVERGENT
    elif houve_inconclusivo:
        parecer_global = StatusConflito.INCONCLUSIVE
    else:
        parecer_global = StatusConflito.COMPATIBLE

    return {
        "id_transacao": payload.id_transacao,
        "parecer_global": parecer_global,
        "total_alertas_criticos": len(alertas_criticos),
        "alertas_criticos": alertas_criticos,
        "detalhamento_atributos": relatorio_atributos,
        "timestamp_processamento": datetime.now().isoformat()
    }

@app.get("/painel", response_class=HTMLResponse, tags=["Interface Visual"])
def abrir_painel_revisao():
    """Serve o painel visual lado a lado para triagem assistida (Human-in-the-Loop)."""
    return gerar_html_painel()