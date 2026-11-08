from typing import Dict, Any, List
from gerador.dados_sinteticos import GeradorDadosSinteticos
from nucleo.normalizador import TextNormalizer
from modelos.esquemas import (
    RequisicaoAssentoObito,
    MatrizEvidenciasAtributo,
    EvidenciaFonte,
    StatusConflito,
    OrigemFonte
)
from main import validar_assento_obito


class EvaluatorPoC:

    @classmethod
    def _converter_caso_para_requisicao(cls, caso: Dict[str, Any]) -> RequisicaoAssentoObito:

        fontes = caso["fontes"]
        digitado = fontes["DIGITADO_USUARIO"]
        ocr = fontes["OCR_DECLARACAO_OBITO"]
        base_cpf = fontes.get("BASE_ESTRUTURADA_CPF", {})

        atributos: List[MatrizEvidenciasAtributo] = []

        # 1. Atributo: Nome do Falecido (Comparação Digitado vs OCR)
        norm_dig = TextNormalizer.normalizar(digitado["nome_falecido"])
        norm_ocr = TextNormalizer.normalizar(ocr["nome_falecido"])
        score_jw = TextNormalizer.jaro_winkler(norm_dig, norm_ocr)

        # Regra de Abstenção Calibrada por Confiança do Scanner
        confianca_ocr = ocr.get("confianca", 1.0)

        if confianca_ocr < 0.75:
            # Imagem com baixa confiança -> Abstenção priorizada.
            # Define o score para a matriz como 1.0 para não disparar o gatilho textual de erro grave.
            status_consolidado = StatusConflito.INCONCLUSIVE
            explicacao = "Qualidade do scanner baixa (< 75%). Abstenção ativada para conferência humana."
            score_para_matriz = 1.0
        elif score_jw >= 0.90:
            status_consolidado = StatusConflito.COMPATIBLE
            explicacao = "Nome do falecido compatível entre fontes."
            score_para_matriz = score_jw
        elif score_jw >= 0.60:
            status_consolidado = StatusConflito.INCONCLUSIVE
            explicacao = "Zona de dúvida moderada no nome (60% a 90%)."
            score_para_matriz = score_jw
        else:
            status_consolidado = StatusConflito.DIVERGENT
            explicacao = "Divergência grave no nome do falecido."
            score_para_matriz = score_jw

        atributos.append(
            MatrizEvidenciasAtributo(
                campo="nome_falecido",
                evidencias=[
                    EvidenciaFonte(
                        origem=OrigemFonte.DIGITADO_USUARIO,
                        valor_bruto=digitado["nome_falecido"],
                        valor_normalizado=norm_dig,
                        confianca_fonte=digitado.get("confianca", 0.90)
                    ),
                    EvidenciaFonte(
                        origem=OrigemFonte.OCR_DECLARACAO_OBITO,
                        valor_bruto=ocr["nome_falecido"],
                        valor_normalizado=norm_ocr,
                        confianca_fonte=confianca_ocr
                    )
                ],
                status_consolidado=status_consolidado,
                score_similaridade=score_para_matriz,
                explicacao=explicacao
            )
        )

        # 2. Atributos de Datas (para validação do DeathGuard)
        for campo_data, valor_dt in [
            ("data_nascimento", digitado["data_nascimento"]),
            ("data_obito", digitado["data_obito"])
        ]:
            atributos.append(
                MatrizEvidenciasAtributo(
                    campo=campo_data,
                    evidencias=[
                        EvidenciaFonte(
                            origem=OrigemFonte.DIGITADO_USUARIO,
                            valor_bruto=valor_dt.isoformat() if hasattr(valor_dt, 'isoformat') else str(valor_dt),
                            valor_normalizado=str(valor_dt),
                            confianca_fonte=0.90
                        )
                    ],
                    status_consolidado=StatusConflito.COMPATIBLE,
                    score_similaridade=1.0,
                    explicacao="Data capturada para checagem cronológica."
                )
            )

        # 3. Atributos de Filiação e Declarante (para validação do ParentGuard)
        for campo_nome, valor_str in [
            ("nome_declarante", digitado["nome_declarante"]),
            ("nome_pai", digitado["nome_pai"]),
            ("nome_mae", digitado["nome_mae"])
        ]:
            norm_val = TextNormalizer.normalizar(valor_str)
            atributos.append(
                MatrizEvidenciasAtributo(
                    campo=campo_nome,
                    evidencias=[
                        EvidenciaFonte(
                            origem=OrigemFonte.DIGITADO_USUARIO,
                            valor_bruto=valor_str,
                            valor_normalizado=norm_val,
                            confianca_fonte=0.90
                        )
                    ],
                    status_consolidado=StatusConflito.COMPATIBLE,
                    score_similaridade=1.0,
                    explicacao="Atributo de filiação capturado."
                )
            )

        return RequisicaoAssentoObito(
            id_transacao=caso["id_transacao"],
            atributos=atributos
        )

    @classmethod
    def avaliar_pipeline(cls, total_amostras: int = 100):
        dataset = GeradorDadosSinteticos.gerar_dataset(total_amostras=total_amostras, seed=123)

        tp, fp, tn, fn = 0, 0, 0, 0
        abstencoes = 0

        for caso in dataset:
            ground_truth_erro = caso["ground_truth"]["tem_erro_critico"]
            requisicao = cls._converter_caso_para_requisicao(caso)

            # Processa o caso através do pipeline central
            resultado = validar_assento_obito(requisicao)
            parecer_global = resultado["parecer_global"]

            # Classificação hierárquica das métricas
            if parecer_global == StatusConflito.INCONCLUSIVE:
                abstencoes += 1
            elif parecer_global == StatusConflito.DIVERGENT and ground_truth_erro:
                tp += 1
            elif parecer_global == StatusConflito.DIVERGENT and not ground_truth_erro:
                fp += 1
            elif parecer_global == StatusConflito.COMPATIBLE and not ground_truth_erro:
                tn += 1
            elif parecer_global == StatusConflito.COMPATIBLE and ground_truth_erro:
                fn += 1

        # Métricas estatísticas
        precisao = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        revocacao = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_score = 2 * (precisao * revocacao) / (precisao + revocacao) if (precisao + revocacao) > 0 else 0.0
        taxa_abstencao = (abstencoes / total_amostras) * 100

        divisao_linha = "=" * 60
        divisao_sublinha = "-" * 60

        print(divisao_linha)
        print("    RESULTADOS AVALIAÇÃO REFINADA POC (APP-04 / REF-11)    ")
        print(divisao_linha)
        print(f"Total de Amostras Sintéticas Processadas: {total_amostras}")
        print(f"  • Verdadeiros Positivos (TP): {tp}")
        print(f"  • Falsos Positivos (FP):      {fp}")
        print(f"  • Verdadeiros Negativos (TN): {tn}")
        print(f"  • Falsos Negativos (FN):      {fn}")
        print(f"  • Casos de Abstenção (INCONCLUSIVE): {abstencoes}")
        print(divisao_sublinha)
        print(f"  • Precisão (Precision): {precisao:.4f} ({precisao * 100:.2f}%)")
        print(f"  • Revocação (Recall):   {revocacao:.4f} ({revocacao * 100:.2f}%)")
        print(f"  • F1-Score:             {f1_score:.4f}")
        print(f"  • Taxa de Abstenção:    {taxa_abstencao:.2f}%")
        print(divisao_linha)


if __name__ == "__main__":
    EvaluatorPoC.avaliar_pipeline(total_amostras=100)