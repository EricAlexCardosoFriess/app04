from fastapi import FastAPI, HTTPException, status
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

app = FastAPI(
    title="APP-04: CrossCheck Registral e Validadores Especializados",
    description="API de validação multifuente e checagem contextual para pré-lavratura de assento de óbito.",
    version="0.2.0"
)

@app.get("/", tags=["Healthcheck"])
def healthcheck():
    """Retorna o status de operacionalidade do motor de validação."""
    return {
        "status": "online",
        "modulo": "APP-04 - CrossCheck Registral",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/sintetico/amostra", tags=["Dados Sintéticos"])
def obter_amostra_sintetica(seed: int = 42):
    """Gera um caso de teste sintético com anomalias controladas para demonstração da PoC."""
    amostras = GeradorDadosSinteticos.gerar_dataset(total_amostras=1, seed=seed)
    return amostras[0]

@app.post(
    "/api/v1/validar/assento",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    tags=["Pipeline de Validação"]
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

    # Dicionário auxiliar para mapear valores e aplicar validações contextuais
    valores_campos: Dict[str, str] = {}
    datas_campo: Dict[str, Any] = {}

    for attr in payload.atributos:
        campo_nome = attr.campo
        status_atributo = attr.status_consolidado
        score_sim = attr.score_similaridade
        explicacao = attr.explicacao

        # Processamento individual das evidências do atributo
        for ev in attr.evidencias:
            norm = TextNormalizer.normalizar(ev.valor_bruto)
            valores_campos[f"{campo_nome}_{ev.origem.value}"] = norm

            # Captura de datas para validação do DeathGuard
            if "data" in campo_nome.lower():
                try:
                    datas_campo[campo_nome] = datetime.fromisoformat(ev.valor_bruto)
                except Exception:
                    pass

        # Aplicação da Abstenção Calibrada e Soberania de Fontes
        if score_sim < 0.90 and score_sim >= 0.60:
            status_atributo = StatusConflito.INCONCLUSIVE
            explicacao = "Zona de dúvida de similaridade (60% a 90%). Requer verificação do operador."
            houve_inconclusivo = True
        elif score_sim < 0.60:
            status_atributo = StatusConflito.DIVERGENT
            explicacao = f"Divergência textual acentuada (similaridade: {score_sim*100:.1f}%)."
            alertas_criticos.append(f"Divergência no campo '{campo_nome}'.")

        relatorio_atributos.append({
            "campo": campo_nome,
            "status": status_atributo,
            "score_similaridade": score_sim,
            "explicacao": explicacao
        })

    # 1. Execução das regras do DeathGuard (Cronologia Vital)
    if "data_nascimento" in datas_campo and "data_obito" in datas_campo:
        res_death = DeathGuard.validar_cronologia(
            data_nascimento=datas_campo["data_nascimento"],
            data_obito=datas_campo["data_obito"]
        )
        if res_death["status"] == StatusConflito.DIVERGENT:
            alertas_criticos.append(res_death["mensagem"])

    # 2. Execução das regras do ParentGuard (Inversão de Filiação)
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

    # Determinação do parecer global para o QualityGate (REF-11)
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