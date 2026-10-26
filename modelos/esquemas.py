from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


# 1. Status de resultado do conflito
class StatusConflito(str, Enum):
    COMPATIBLE = "COMPATIBLE"
    DIVERGENT = "DIVERGENT"
    ABSENT = "ABSENT"
    INCONCLUSIVE = "INCONCLUSIVE"


# 2. Tipos de fontes concorrentes
class OrigemFonte(str, Enum):
    DIGITADO_USUARIO = "DIGITADO_USUARIO"
    OCR_DECLARACAO_OBITO = "OCR_DECLARACAO_OBITO"
    BASE_ESTRUTURADA_CPF = "BASE_ESTRUTURADA_CPF"
    HISTORICO_REGISTRAL = "HISTORICO_REGISTRAL"


# 3. DTO de uma evidência individual
class EvidenciaFonte(BaseModel):
    origem: OrigemFonte
    valor_bruto: str
    valor_normalizado: str
    data_coleta: datetime = Field(default_factory=datetime.now)
    confianca_fonte: float = Field(ge=0.0, le=1.0)  # Ex: CPF = 0.99, OCR = 0.80


# 4. DTO da Matriz de Evidências para um único atributo
class MatrizEvidenciasAtributo(BaseModel):
    campo: str  # Ex: "nome_falecido", "data_obito", "nome_mae"
    evidencias: List[EvidenciaFonte]
    status_consolidado: StatusConflito
    score_similaridade: float = Field(ge=0.0, le=1.0)
    explicacao: str  # Texto claro para o operador humano no QualityGate


# 5. DTO da requisição completa do assento de óbito
class RequisicaoAssentoObito(BaseModel):
    id_transacao: str
    atributos: List[MatrizEvidenciasAtributo]

    model_config = ConfigDict(from_attributes=True)