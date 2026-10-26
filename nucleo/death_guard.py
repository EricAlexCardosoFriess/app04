from datetime import datetime
from typing import Dict, Any, Optional
from modelos.esquemas import StatusConflito

class DeathGuard:

    @staticmethod
    def validar_cronologia(data_nascimento: Optional[datetime], data_obito: Optional[datetime]) -> Dict[str, Any]:
        """
        Regra 1 - Inviolabilidade Cronológica: Data de Óbito >= Data de Nascimento.
        """
        if not data_nascimento or not data_obito:
            return {
                "valido": False,
                "status": StatusConflito.INCONCLUSIVE,
                "mensagem": "Data de nascimento ou data de óbito ausente para validação cronológica."
            }

        if data_obito < data_nascimento:
            return {
                "valido": False,
                "status": StatusConflito.DIVERGENT,
                "mensagem": (
                    f"Inconsistência cronológica crítica: Data de óbito ({data_obito.strftime('%d/%m/%Y')}) "
                    f"é anterior à data de nascimento ({data_nascimento.strftime('%d/%m/%Y')})."
                )
            }

        return {
            "valido": True,
            "status": StatusConflito.COMPATIBLE,
            "mensagem": "Cronologia vital coerente."
        }

    @staticmethod
    def validar_soberania_fontes(confianca_fonte_oficial: float, confianca_ocr: float, dados_divergem: bool) -> StatusConflito:
        """
        Regra 3 - Soberania de Fontes: OCR ruidoso (baixa confiança) não pode sobrepor base oficial.
        """
        if dados_divergem and confianca_ocr < 0.75:
            # Em vez de apontar erro grave do cidadão, o sistema se abstém devido à incerteza da imagem
            return StatusConflito.INCONCLUSIVE
        elif dados_divergem:
            return StatusConflito.DIVERGENT
        return StatusConflito.COMPATIBLE