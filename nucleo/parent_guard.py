from datetime import datetime
from typing import Dict, Any, Optional
from nucleo.normalizador import TextNormalizer
from modelos.esquemas import StatusConflito

class ParentGuard:

    @staticmethod
    def validar_inversao_filiacao(nome_declarante: str, nome_falecido: str, nome_pai: str, nome_mae: str) -> Dict[str, Any]:
        norm_declarante = TextNormalizer.normalizar(nome_declarante)
        norm_falecido = TextNormalizer.normalizar(nome_falecido)
        norm_pai = TextNormalizer.normalizar(nome_pai)
        norm_mae = TextNormalizer.normalizar(nome_mae)

        if not norm_declarante:
            return {"inversao_detectada": False, "mensagem": "Declarante não informado."}

        # Similaridade do declarante com pai e mãe
        score_pai = TextNormalizer.jaro_winkler(norm_declarante, norm_pai) if norm_pai else 0.0
        score_mae = TextNormalizer.jaro_winkler(norm_declarante, norm_mae) if norm_mae else 0.0

        # Para ser uma INVERSÃO REAL, o declarante precisa ser quase idêntico ao pai/mãe (score >= 0.95)
        # OU ser o próprio falecido constando como seu próprio pai/mãe.
        # Sobrenomes compartilhados legítimos (ex: "João Silva Santos" e "Pedro Silva Santos")
        # geram pontuação entre 0.80 e 0.90 e NÃO devem ser tratados como fraude de inversão.
        limiar_inversao_estrita = 0.95

        inversao_pai = score_pai >= limiar_inversao_estrita
        inversao_mae = score_mae >= limiar_inversao_estrita

        if inversao_pai or inversao_mae:
            genitor_afetado = "pai" if score_pai >= score_mae else "mãe"
            return {
                "inversao_detectada": True,
                "status": StatusConflito.DIVERGENT,
                "mensagem": f"Alerta de Inversão de Filiação: Nome do declarante consta identicamente no campo do(a) {genitor_afetado}."
            }

        return {
            "inversao_detectada": False,
            "status": StatusConflito.COMPATIBLE,
            "mensagem": "Estrutura de filiação sem inversão detectada."
        }

    @staticmethod
    def validar_janela_biologica(data_nasc_genitor: Optional[datetime], data_nasc_falecido: Optional[datetime]) -> Dict[str, Any]:

        if not data_nasc_genitor or not data_nasc_falecido:
            return {
                "valido": True,
                "status": StatusConflito.INCONCLUSIVE,
                "mensagem": "Datas insuficientes para cálculo de janela biológica."
            }

        diferenca_anos = (data_nasc_falecido - data_nasc_genitor).days / 365.25

        if diferenca_anos < 12.0:
            return {
                "valido": False,
                "status": StatusConflito.DIVERGENT,
                "mensagem": f"Inconsistência biológica: Genitor tinha apenas {diferenca_anos:.1f} anos no nascimento do falecido (mínimo esperado: 12 anos)."
            }

        return {
            "valido": True,
            "status": StatusConflito.COMPATIBLE,
            "mensagem": f"Janela biológica coerente ({diferenca_anos:.1f} anos de diferença)."
        }