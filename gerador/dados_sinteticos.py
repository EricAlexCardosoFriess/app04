from datetime import datetime, timedelta
import random
from typing import List, Dict, Any


class GeradorDadosSinteticos:

    NIMES_PRIMEIROS = ["João", "Maria", "Pedro", "Ana", "Carlos", "Juliana", "Frederico", "Luiz"]
    SOBRENOMES = ["Silva", "Santos", "Oliveira", "Souza", "Pereira", "Ferreira", "Costa", "Rodrigues"]

    @classmethod
    def _nome_aleatorio(cls) -> str:
        p = random.choice(cls.NIMES_PRIMEIROS)
        s1 = random.choice(cls.SOBRENOMES)
        s2 = random.choice(cls.SOBRENOMES)
        return f"{p} {s1} {s2}"

    @classmethod
    def _cpf_aleatorio(cls) -> str:
        return "".join([str(random.randint(0, 9)) for _ in range(11)])

    @classmethod
    def gerar_dataset(cls, total_amostras: int = 100, seed: int = None) -> List[Dict[str, Any]]:
        random.seed(seed)
        dataset = []

        for i in range(total_amostras):
            # Escolhe um tipo de cenário com distribuição controlada
            cenario_tipo = random.choices(
                population=["BASELINE", "OCR_LEVE", "DEATHGUARD_ANOMALIA", "PARENTGUARD_INVERSAO"],
                weights=[0.40, 0.25, 0.20, 0.15],
                k=1
            )[0]

            # Dados base
            nome_falecido = cls._nome_aleatorio()
            cpf_falecido = cls._cpf_aleatorio()
            data_nasc = datetime(1950, 1, 1) + timedelta(days=random.randint(0, 15000))
            data_obito = data_nasc + timedelta(days=random.randint(6000, 20000))

            nome_pai = cls._nome_aleatorio()
            nome_mae = cls._nome_aleatorio()
            nome_declarante = cls._nome_aleatorio()

            # Prevenção modular de colisão acidental de nomes nos cenários sem anomalia de filiação
            if cenario_tipo in ["BASELINE", "OCR_LEVE", "DEATHGUARD_ANOMALIA"]:
                while nome_pai == nome_declarante or nome_pai == nome_falecido:
                    nome_pai = cls._nome_aleatorio()
                while nome_mae == nome_declarante or nome_mae == nome_falecido:
                    nome_mae = cls._nome_aleatorio()

            # Estrutura base do caso sintético
            caso = {
                "id_transacao": f"POC-{i+1:04d}",
                "cenario_esperado": cenario_tipo,
                "ground_truth": {
                    "tem_erro_critico": False,
                    "tipo_erro": None
                },
                "fontes": {
                    "DIGITADO_USUARIO": {
                        "nome_falecido": nome_falecido,
                        "cpf": cpf_falecido,
                        "data_nascimento": data_nasc,
                        "data_obito": data_obito,
                        "nome_pai": nome_pai,
                        "nome_mae": nome_mae,
                        "nome_declarante": nome_declarante,
                        "confianca": 0.90
                    },
                    "OCR_DECLARACAO_OBITO": {
                        "nome_falecido": nome_falecido,
                        "cpf": cpf_falecido,
                        "data_nascimento": data_nasc,
                        "data_obito": data_obito,
                        "nome_pai": nome_pai,
                        "nome_mae": nome_mae,
                        "nome_declarante": nome_declarante,
                        "confianca": 0.80
                    },
                    "BASE_ESTRUTURADA_CPF": {
                        "nome_falecido": nome_falecido,
                        "cpf": cpf_falecido,
                        "data_nascimento": data_nasc,
                        "confianca": 0.99
                    }
                }
            }

            # Injeção de anomalias com base no cenário selecionado
            if cenario_tipo == "BASELINE":
                # Variações legítimas (acentuação/caixa)
                caso["fontes"]["OCR_DECLARACAO_OBITO"]["nome_falecido"] = nome_falecido.upper()

            elif cenario_tipo == "OCR_LEVE":
                # Ruído simulado no scanner (ex: substitui 'O' por '0')
                nome_ruidoso = nome_falecido.replace("O", "0").replace("o", "0")
                caso["fontes"]["OCR_DECLARACAO_OBITO"]["nome_falecido"] = nome_ruidoso
                caso["fontes"]["OCR_DECLARACAO_OBITO"]["confianca"] = 0.65  # Imagem de baixa qualidade

            elif cenario_tipo == "DEATHGUARD_ANOMALIA":
                # Injeção de data de óbito anterior ao nascimento
                caso["fontes"]["DIGITADO_USUARIO"]["data_obito"] = data_nasc - timedelta(days=365)
                caso["ground_truth"]["tem_erro_critico"] = True
                caso["ground_truth"]["tipo_erro"] = "INVIOLABILIDADE_CRONOLOGICA"

            elif cenario_tipo == "PARENTGUARD_INVERSAO":
                # Inversão: O nome do declarante é inserido no campo do pai
                caso["fontes"]["DIGITADO_USUARIO"]["nome_pai"] = nome_declarante
                caso["ground_truth"]["tem_erro_critico"] = True
                caso["ground_truth"]["tipo_erro"] = "INVERSAO_FILIACAO"

            dataset.append(caso)

        return dataset


if __name__ == "__main__":
    # Teste rápido do gerador
    ds = GeradorDadosSinteticos.gerar_dataset(total_amostras=5)
    print(f"Total de amostras geradas: {len(ds)}")
    print(f"\nExemplo de caso gerado (Cenário: {ds[3]['cenario_esperado']}):")
    print(f"ID: {ds[3]['id_transacao']}")
    print(f"Ground Truth Erro: {ds[3]['ground_truth']}")
