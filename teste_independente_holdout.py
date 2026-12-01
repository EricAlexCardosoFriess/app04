import random
from datetime import datetime, timedelta
from typing import Dict, Any, List

from modelos.esquemas import (
    RequisicaoAssentoObito,
    MatrizEvidenciasAtributo,
    EvidenciaFonte,
    StatusConflito,
    OrigemFonte,
)
from nucleo.normalizador import TextNormalizer
from main import validar_assento_obito


def _montar_requisicao_holdout(
    id_transacao: str,
    nome_falecido: str,
    nome_ocr: str,
    conf_ocr: float,
    data_nasc: datetime,
    data_obito: datetime,
    nome_declarante: str,
    nome_pai: str,
    nome_mae: str,
) -> RequisicaoAssentoObito:
    """Constrói o DTO completo sem depender do gerador calibrado."""
    norm_dig = TextNormalizer.normalizar(nome_falecido)
    norm_ocr = TextNormalizer.normalizar(nome_ocr)
    score = TextNormalizer.jaro_winkler(norm_dig, norm_ocr)

    if conf_ocr < 0.75:
        st_nome = StatusConflito.INCONCLUSIVE
        score_matriz = 1.0
        explicacao_nome = "Qualidade do OCR abaixo de 75%. Abstenção ativada."
    elif score >= 0.90:
        st_nome = StatusConflito.COMPATIBLE
        score_matriz = score
        explicacao_nome = "Nome compatível entre digitação e OCR."
    elif score >= 0.60:
        st_nome = StatusConflito.INCONCLUSIVE
        score_matriz = score
        explicacao_nome = "Zona de dúvida moderada (60% a 90%)."
    else:
        st_nome = StatusConflito.DIVERGENT
        score_matriz = score
        explicacao_nome = "Divergência textual grave no nome."

    return RequisicaoAssentoObito(
        id_transacao=id_transacao,
        atributos=[
            MatrizEvidenciasAtributo(
                campo="nome_falecido",
                evidencias=[
                    EvidenciaFonte(
                        origem=OrigemFonte.DIGITADO_USUARIO,
                        valor_bruto=nome_falecido,
                        valor_normalizado=norm_dig,
                        confianca_fonte=0.95,
                    ),
                    EvidenciaFonte(
                        origem=OrigemFonte.OCR_DECLARACAO_OBITO,
                        valor_bruto=nome_ocr,
                        valor_normalizado=norm_ocr,
                        confianca_fonte=conf_ocr,
                    ),
                ],
                status_consolidado=st_nome,
                score_similaridade=score_matriz,
                explicacao=explicacao_nome,
            ),
            MatrizEvidenciasAtributo(
                campo="data_nascimento",
                evidencias=[
                    EvidenciaFonte(
                        origem=OrigemFonte.DIGITADO_USUARIO,
                        valor_bruto=data_nasc.isoformat(),
                        valor_normalizado=str(data_nasc),
                        confianca_fonte=0.95,
                    )
                ],
                status_consolidado=StatusConflito.COMPATIBLE,
                score_similaridade=1.0,
                explicacao="Data de nascimento informada.",
            ),
            MatrizEvidenciasAtributo(
                campo="data_obito",
                evidencias=[
                    EvidenciaFonte(
                        origem=OrigemFonte.DIGITADO_USUARIO,
                        valor_bruto=data_obito.isoformat(),
                        valor_normalizado=str(data_obito),
                        confianca_fonte=0.95,
                    )
                ],
                status_consolidado=StatusConflito.COMPATIBLE,
                score_similaridade=1.0,
                explicacao="Data de óbito informada.",
            ),
            MatrizEvidenciasAtributo(
                campo="nome_declarante",
                evidencias=[
                    EvidenciaFonte(
                        origem=OrigemFonte.DIGITADO_USUARIO,
                        valor_bruto=nome_declarante,
                        valor_normalizado=TextNormalizer.normalizar(nome_declarante),
                        confianca_fonte=0.95,
                    )
                ],
                status_consolidado=StatusConflito.COMPATIBLE,
                score_similaridade=1.0,
                explicacao="Nome do declarante informado.",
            ),
            MatrizEvidenciasAtributo(
                campo="nome_pai",
                evidencias=[
                    EvidenciaFonte(
                        origem=OrigemFonte.DIGITADO_USUARIO,
                        valor_bruto=nome_pai,
                        valor_normalizado=TextNormalizer.normalizar(nome_pai),
                        confianca_fonte=0.95,
                    )
                ],
                status_consolidado=StatusConflito.COMPATIBLE,
                score_similaridade=1.0,
                explicacao="Nome do pai informado.",
            ),
            MatrizEvidenciasAtributo(
                campo="nome_mae",
                evidencias=[
                    EvidenciaFonte(
                        origem=OrigemFonte.DIGITADO_USUARIO,
                        valor_bruto=nome_mae,
                        valor_normalizado=TextNormalizer.normalizar(nome_mae),
                        confianca_fonte=0.95,
                    )
                ],
                status_consolidado=StatusConflito.COMPATIBLE,
                score_similaridade=1.0,
                explicacao="Nome da mãe informado.",
            ),
        ],
    )


def executar_avaliacao_independente(
    total_amostras: int = 300,
    seed: int = 2026,
    tempo_medio_revisao_min: float = 2.0,
) -> Dict[str, Any]:
    """
    Executa avaliação independente (Hold-out Test Set) com cenários inéditos
    e estima o custo operacional da taxa de abstenção.
    """
    random.seed(seed)

    nomes_falecidos = [
        "Antonio Carlos Mendes",
        "Beatriz Helena Nogueira",
        "Claudio Roberto Teixeira",
        "Daniela Cristina Barbosa",
        "Eduardo Henrique Monteiro",
        "Fernanda Aparecida Castro",
    ]
    nomes_pais = [
        "Sebastiao Almeida Rocha",
        "Geraldo Magela Ribeiro",
        "Raimundo Nonato Gomes",
        "Benedito Tavares Pinto",
    ]
    nomes_maes = [
        "Terezinha de Jesus Dias",
        "Conceicao Aparecida Lopes",
        "Francisca das Chagas Lima",
        "Raimunda Nonata Sousa",
    ]
    nomes_declarantes = [
        "Marcos Vinicius Araujo",
        "Patricia Regina Cardoso",
        "Leonardo Augusto Neves",
        "Camila Fernanda Correia",
    ]
    sufixos_geracionais = ["Junior", "Filho", "Neto"]
    pares_foneticos_validos = [
        ("Thiago Sousa", "Tiago Souza"),
        ("Luiz Henrique", "Luis Henrique"),
        ("Cristiane Melo", "Christiane Mello"),
        ("Felipe Vasconcelos", "Phelipe Vasconcellos"),
    ]

    cenarios = [
        "VALIDO_PADRAO",
        "VALIDO_HOMONIMO_JUNIOR",
        "VALIDO_FONETICO",
        "VALIDO_OBITO_MESMO_DIA",
        "OCR_RUIDO_BAIXA_CONFIANCA",
        "OCR_RUIDO_ALTA_CONFIANCA",
        "ERRO_CRONOLOGIA_INVERTIDA",
        "ERRO_INVERSAO_PAI",
        "ERRO_INVERSAO_MAE",
        "ERRO_DECLARANTE_FALECIDO",
    ]
    pesos = [0.20, 0.12, 0.10, 0.08, 0.18, 0.07, 0.08, 0.06, 0.06, 0.05]

    tp = fp = tn = fn = abstencoes = 0
    metricas_por_cenario: Dict[str, Dict[str, int]] = {
        c: {"total": 0, "acerto": 0, "fp": 0, "fn": 0, "abstencao": 0} for c in cenarios
    }
    exemplos_falhas: List[Dict[str, Any]] = []

    for i in range(total_amostras):
        cenario = random.choices(population=cenarios, weights=pesos, k=1)[0]
        metricas_por_cenario[cenario]["total"] += 1

        nome_falecido = random.choice(nomes_falecidos)
        nome_pai = random.choice(nomes_pais)
        nome_mae = random.choice(nomes_maes)
        nome_declarante = random.choice(nomes_declarantes)

        data_nasc = datetime(1955, 1, 1) + timedelta(days=random.randint(0, 12000))
        data_obito = data_nasc + timedelta(days=random.randint(7000, 18000))
        nome_ocr = nome_falecido
        conf_ocr = 0.93
        tem_erro_real = False

        if cenario == "VALIDO_PADRAO":
            nome_ocr = nome_falecido.upper()

        elif cenario == "VALIDO_HOMONIMO_JUNIOR":
            # Caso real frequente: filho homônimo declarando o óbito do pai
            nome_pai = "Carlos Eduardo Silva"
            nome_declarante = f"Carlos Eduardo Silva {random.choice(sufixos_geracionais)}"

        elif cenario == "VALIDO_FONETICO":
            # Variações ortográficas legítimas entre digitação e documento
            dig, ocr_var = random.choice(pares_foneticos_validos)
            nome_falecido = dig
            nome_ocr = ocr_var

        elif cenario == "VALIDO_OBITO_MESMO_DIA":
            # Caso limite válido: óbito no mesmo dia do nascimento
            data_obito = data_nasc

        elif cenario == "OCR_RUIDO_BAIXA_CONFIANCA":
            # Scanner degradado reportando baixa confiança (< 0.75)
            nome_ocr = nome_falecido.replace("a", "4").replace("e", "3").replace("o", "0")
            conf_ocr = 0.62

        elif cenario == "OCR_RUIDO_ALTA_CONFIANCA":
            # Scanner corrompido mas reportando confiança alta (> 0.75)
            nome_ocr = nome_falecido.replace("a", "4").replace("e", "3").replace("o", "0").replace("i", "1")
            conf_ocr = 0.86

        elif cenario == "ERRO_CRONOLOGIA_INVERTIDA":
            data_obito = data_nasc - timedelta(days=random.randint(1, 500))
            tem_erro_real = True

        elif cenario == "ERRO_INVERSAO_PAI":
            nome_declarante = nome_pai
            tem_erro_real = True

        elif cenario == "ERRO_INVERSAO_MAE":
            nome_declarante = nome_mae
            tem_erro_real = True

        elif cenario == "ERRO_DECLARANTE_FALECIDO":
            # Inversão cruzada: o próprio falecido lançado como declarante
            nome_declarante = nome_falecido
            tem_erro_real = True

        req = _montar_requisicao_holdout(
            id_transacao=f"HOLDOUT-{i+1:04d}",
            nome_falecido=nome_falecido,
            nome_ocr=nome_ocr,
            conf_ocr=conf_ocr,
            data_nasc=data_nasc,
            data_obito=data_obito,
            nome_declarante=nome_declarante,
            nome_pai=nome_pai,
            nome_mae=nome_mae,
        )

        resultado = validar_assento_obito(req)
        parecer = resultado["parecer_global"]

        if parecer == StatusConflito.INCONCLUSIVE:
            abstencoes += 1
            metricas_por_cenario[cenario]["abstencao"] += 1
        elif parecer == StatusConflito.DIVERGENT and tem_erro_real:
            tp += 1
            metricas_por_cenario[cenario]["acerto"] += 1
        elif parecer == StatusConflito.DIVERGENT and not tem_erro_real:
            fp += 1
            metricas_por_cenario[cenario]["fp"] += 1
            if len(exemplos_falhas) < 8:
                exemplos_falhas.append({
                    "id": req.id_transacao,
                    "cenario": cenario,
                    "tipo_falha": "FALSO_POSITIVO (FP)",
                    "alertas": resultado["alertas_criticos"],
                })
        elif parecer == StatusConflito.COMPATIBLE and not tem_erro_real:
            tn += 1
            metricas_por_cenario[cenario]["acerto"] += 1
        elif parecer == StatusConflito.COMPATIBLE and tem_erro_real:
            fn += 1
            metricas_por_cenario[cenario]["fn"] += 1
            if len(exemplos_falhas) < 8:
                exemplos_falhas.append({
                    "id": req.id_transacao,
                    "cenario": cenario,
                    "tipo_falha": "FALSO_NEGATIVO (FN)",
                    "alertas": ["Passou sem bloqueio"],
                })

    precisao = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    revocacao = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1_score = 2 * (precisao * revocacao) / (precisao + revocacao) if (precisao + revocacao) > 0 else 0.0
    taxa_abstencao = (abstencoes / total_amostras) * 100
    cobertura_auto = 100.0 - taxa_abstencao

    # Estimativa de custo operacional para um cartório com 200 assentos/dia
    assentos_dia_referencia = 200
    revisoes_dia = (taxa_abstencao / 100.0) * assentos_dia_referencia
    horas_homem_dia = (revisoes_dia * tempo_medio_revisao_min) / 60.0

    linha = "=" * 68
    sublinha = "-" * 68

    print(linha)
    print("      AVALIAÇÃO FINAL INDEPENDENTE - HOLD-OUT TEST SET (APP-04)     ")
    print(linha)
    print(f"Amostras Inéditas: {total_amostras} | Seed: {seed}")
    print(f"  • Verdadeiros Positivos (TP): {tp}")
    print(f"  • Falsos Positivos (FP):      {fp}")
    print(f"  • Verdadeiros Negativos (TN): {tn}")
    print(f"  • Falsos Negativos (FN):      {fn}")
    print(f"  • Abstenções (INCONCLUSIVE):  {abstencoes}")
    print(sublinha)
    print(f"  • Precisão (Precision):       {precisao:.4f} ({precisao * 100:.2f}%)")
    print(f"  • Revocação (Recall):         {revocacao:.4f} ({revocacao * 100:.2f}%)")
    print(f"  • F1-Score:                   {f1_score:.4f}")
    print(f"  • Cobertura Automatizada:     {cobertura_auto:.2f}%")
    print(f"  • Taxa de Abstenção:          {taxa_abstencao:.2f}%")
    print(sublinha)
    print("IMPACTO OPERACIONAL ESTIMADO (Cartório de 200 assentos/dia):")
    print(f"  • Revisões manuais/dia:       ~{revisoes_dia:.1f} assentos")
    print(f"  • Esforço humano (@{tempo_medio_revisao_min:.1f} min):   ~{horas_homem_dia:.2f} horas/dia")
    print(linha)
    print("DETALHAMENTO POR CENÁRIO DE BORDA:")
    for cen, st in metricas_por_cenario.items():
        print(
            f"  - {cen:<26} | Total: {st['total']:>2} | "
            f"OK: {st['acerto']:>2} | Abst: {st['abstencao']:>2} | FP: {st['fp']:>2} | FN: {st['fn']:>2}"
        )
    print(linha)
    if exemplos_falhas:
        print("AMOSTRA DE FALHAS ENCONTRADAS NOS EDGE CASES:")
        for falha in exemplos_falhas:
            print(f"  • [{falha['id']}] {falha['cenario']} -> {falha['tipo_falha']}: {falha['alertas']}")
        print(linha)

    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "abstencoes": abstencoes,
        "precisao": precisao,
        "revocacao": revocacao,
        "f1_score": f1_score,
        "taxa_abstencao": taxa_abstencao,
    }


if __name__ == "__main__":
    executar_avaliacao_independente(total_amostras=300, seed=2026)