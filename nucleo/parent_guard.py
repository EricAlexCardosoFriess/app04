from datetime import datetime
from typing import Dict, Any, Optional
from nucleo.normalizador import TextNormalizer
from modelos.esquemas import StatusConflito

class ParentGuard:

    @staticmethod
    def validar_inversao_filiacao(nome_declarante: str, nome_falecido: str, nome_pai: str, nome_mae: str) -> Dict[str, Any]:
        norm_declarante = TextNormalizer.normalizar(nome_declarante)
        norm_pai = TextNormalizer.normalizar(nome_pai)
        norm_mae = TextNormalizer.normalizar(nome_mae)

        if not norm_declarante:
            return {"inversao_detectada": False, "mensagem": "Declarante não informado."}

        # Checa similaridade com o pai e com a mãe
        if norm_pai:
            score_pai = TextNormalizer.jaro_winkler(norm_declarante, norm_pai)
        else:
            score_pai = 0.0

            # Cálculo de similaridade com a mãe
        if norm_mae:
            score_mae = TextNormalizer.jaro_winkler(norm_declarante, norm_mae)
        else:
            score_mae = 0.0

        if score_pai >= 0.85 or score_mae >= 0.85:
            genitor_afetado = "pai" if score_pai >= score_mae else "mãe"
            return {
                "inversao_detectada": True,
                "status": StatusConflito.DIVERGENT,
                "mensagem": f"Alerta de Inversão de Filiação: Nome do declarante/filho consta no campo do(a) {genitor_afetado}."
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