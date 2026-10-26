from gerador.dados_sinteticos import GeradorDadosSinteticos
from nucleo.normalizador import TextNormalizer
from nucleo.death_guard import DeathGuard
from nucleo.parent_guard import ParentGuard
from modelos.esquemas import StatusConflito

class EvaluatorPoC:

    @classmethod
    def avaliar_pipeline(cls, total_amostras: int = 100):
        dataset = GeradorDadosSinteticos.gerar_dataset(total_amostras=total_amostras, seed=123)

        tp = 0  # Verdadeiros Positivos (Erro real detectado corretamente)
        fp = 0  # Falsos Positivos (Falso alerta de erro)
        tn = 0  # Verdadeiros Negativos (Caso sem erro confirmado)
        fn = 0  # Falsos Negativos (Erro real que passou despercebido)
        abstencoes = 0  # Casos marcados como INCONCLUSIVE

        for caso in dataset:
            ground_truth_erro = caso["ground_truth"]["tem_erro_critico"]
            fontes = caso["fontes"]

            # 1. Extração das fontes
            digitado = fontes["DIGITADO_USUARIO"]
            ocr = fontes["OCR_DECLARACAO_OBITO"]
            base_cpf = fontes["BASE_ESTRUTURADA_CPF"]

            # 2. Análise do DeathGuard (Cronologia Vital)
            res_death = DeathGuard.validar_cronologia(
                data_nascimento=digitado["data_nascimento"],
                data_obito=digitado["data_obito"]
            )

            # 3. Análise do ParentGuard (Inversão de Filiação)
            res_parent = ParentGuard.validar_inversao_filiacao(
                nome_declarante=digitado["nome_declarante"],
                nome_falecido=digitado["nome_falecido"],
                nome_pai=digitado["nome_pai"],
                nome_mae=digitado["nome_mae"]
            )

            # 4. Análise Textual/Soberania de Fontes (Comparação OCR vs Digitado)
            norm_digitado = TextNormalizer.normalizar(digitado["nome_falecido"])
            norm_ocr = TextNormalizer.normalizar(ocr["nome_falecido"])
            score_jw = TextNormalizer.jaro_winkler(norm_digitado, norm_ocr)

            # Regra de Abstenção Calibrada
            res_soberania = DeathGuard.validar_soberania_fontes(
                confianca_fonte_oficial=base_cpf["confianca"],
                confianca_ocr=ocr["confianca"],
                dados_divergem=(score_jw < 0.90)
            )

            # Consolidação do Diagnóstico do Sistema
            if res_death["status"] == StatusConflito.DIVERGENT or res_parent["status"] == StatusConflito.DIVERGENT:
                detectou_erro_critico = True
            else:
                detectou_erro_critico = False

            if res_soberania == StatusConflito.INCONCLUSIVE or res_death["status"] == StatusConflito.INCONCLUSIVE:
                houve_abstencao = True
            else:
                houve_abstencao = False

            # Contabilização das Métricas
            if houve_abstencao:
                abstencoes += 1
            elif detectou_erro_critico and ground_truth_erro:
                tp += 1
            elif detectou_erro_critico and not ground_truth_erro:
                fp += 1
            elif not detectou_erro_critico and not ground_truth_erro:
                tn += 1
            elif not detectou_erro_critico and ground_truth_erro:
                fn += 1

        # Cálculo de Precisão
        if (tp + fp) > 0:
            precisao = tp / (tp + fp)
        else:
            precisao = 0.0

        # Cálculo de Revocação
        if (tp + fn) > 0:
            revocacao = tp / (tp + fn)
        else:
            revocacao = 0.0

        # Cálculo de F1-Score
        if (precisao + revocacao) > 0:
            f1_score = 2 * (precisao * revocacao) / (precisao + revocacao)
        else:
            f1_score = 0.0

        taxa_abstencao = (abstencoes / total_amostras) * 100

        divisao_linha = "=" * 60
        divisao_sublinha = "-" * 60

        print(divisao_linha)
        print("    RESULTADOS PRELIMINARES DA AVALIAÇÃO DA POC (APP-04)    ")
        print(divisao_linha)
        print(f"Total de Amostras Sintéticas Processadas: {total_amostras}")
        print(f"  • Verdadeiros Positivos (TP): {tp}")
        print(f"  • Falsos Positivos (FP): {fp}")
        print(f"  • Verdadeiros Negativos (TN): {tn}")
        print(f"  • Falsos Negativos (FN): {fn}")
        print(f"  • Casos de Abstenção (INCONCLUSIVE): {abstencoes}")
        print(divisao_sublinha)
        print(f"  • Precisão (Precision): {precisao:.4f} ({precisao * 100:.2f}%)")
        print(f"  • Revocação (Recall):   {revocacao:.4f} ({revocacao * 100:.2f}%)")
        print(f"  • F1-Score:             {f1_score:.4f}")
        print(f"  • Taxa de Abstenção:    {taxa_abstencao:.2f}%")
        print(divisao_linha)

if __name__ == "__main__":
    EvaluatorPoC.avaliar_pipeline(total_amostras=100)