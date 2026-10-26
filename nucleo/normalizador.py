import unicodedata
import re

class TextNormalizer:

    @staticmethod
    def normalizar(texto: str) -> str:
        if not texto:
            return ""

        # 1. Decomposição Unicode (NFD) e remoção de acentos
        texto_nfd = unicodedata.normalize('NFD', texto)
        texto_sem_acentos = ''.join(
            char for char in texto_nfd if unicodedata.category(char) != 'Mn'
        )

        # 2. Minúsculas e limpeza de caracteres especiais (mantém apenas letras, números e espaços)
        texto_limpo = re.sub(r'[^a-z0-9\s]', '', texto_sem_acentos.lower())

        # 3. Remoção de conectivos comuns em nomes
        conectivos = {'de', 'da', 'do', 'dos', 'das', 'e'}
        palavras = texto_limpo.split()
        palavras_filtradas = [p for p in palavras if p not in conectivos]

        return " ".join(palavras_filtradas)

    @staticmethod
    def distancia_levenshtein(s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return TextNormalizer.distancia_levenshtein(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    @staticmethod
    def jaro_winkler(s1: str, s2: str, p: float = 0.1) -> float:

        if s1 == s2:
            return 1.0

        len1, len2 = len(s1), len(s2)
        if len1 == 0 or len2 == 0:
            return 0.0

        # Janela máxima de correspondência
        match_bound = max(len1, len2) // 2 - 1
        if match_bound < 0:
            match_bound = 0

        s1_matches = [False] * len1
        s2_matches = [False] * len2

        matches = 0
        transpositions = 0

        for i in range(len1):
            start = max(0, i - match_bound)
            end = min(i + match_bound + 1, len2)

            for j in range(start, end):
                if s2_matches[j]:
                    continue
                if s1[i] != s2[j]:
                    continue
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break

        if matches == 0:
            return 0.0

        k = 0
        for i in range(len1):
            if not s1_matches[i]:
                continue
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1

        m = float(matches)
        jaro = (m / len1 + m / len2 + (m - transpositions / 2.0) / m) / 3.0

        # Prefixo comum (até 4 caracteres)
        prefix = 0
        for i in range(min(4, min(len1, len2))):
            if s1[i] == s2[i]:
                prefix += 1
            else:
                break

        return jaro + prefix * p * (1.0 - jaro)

    @classmethod
    def obter_chave_fonetica_ptbr(cls, texto: str) -> str:

        texto_norm = cls.normalizar(texto)
        if not texto_norm:
            return ""

        chaves = []
        for palavra in texto_norm.split():
            p = palavra.upper()

            # Substituições de fonemas comuns em português
            p = re.sub(r'PH', 'F', p)
            p = re.sub(r'Y', 'I', p)
            p = re.sub(r'W', 'V', p)
            p = re.sub(r'CHR|CHR', 'K', p)
            p = re.sub(r'C([AOU])', r'K\1', p)
            p = re.sub(r'C([EI])', r'S\1', p)
            p = re.sub(r'Ç', 'S', p)
            p = re.sub(r'Q[UE]?', 'K', p)
            p = re.sub(r'Z', 'S', p)
            p = re.sub(r'X', 'S', p)  # Simplificação fonética
            p = re.sub(r'G([EI])', r'J\1', p)
            p = re.sub(r'N$', 'M', p)  # Canonização de finais de nome (ex: Renan -> Renam)

            # Elimina letras duplicadas seguidas (ex: LL -> L, SS -> S)
            p_reduzido = []
            char_anterior = ''
            for char in p:
                if char != char_anterior:
                    p_reduzido.append(char)
                    char_anterior = char

            chaves.append("".join(p_reduzido))

        return " ".join(chaves)


if __name__ == "__main__":
    # Teste 1: Normalização Preservativa
    nome_bruto = "JOÃO DA SILVA SILVEIRA FILHO."
    nome_norm = TextNormalizer.normalizar(nome_bruto)
    print(f"Bruto: {nome_bruto}")
    print(f"Normalizado: {nome_norm}")  # Saída: "joao silva silveira filho"

    # Teste 2: Jaro-Winkler em Nomes
    s1 = TextNormalizer.normalizar("Frederico")
    s2 = TextNormalizer.normalizar("Frederigo")
    score_jw = TextNormalizer.jaro_winkler(s1, s2)
    print(f"\nJaro-Winkler ('Frederico' vs 'Frederigo'): {score_jw:.4f}")

    # Teste 3: Comparação Fonética
    f1 = TextNormalizer.obter_chave_fonetica_ptbr("Souza")
    f2 = TextNormalizer.obter_chave_fonetica_ptbr("Sousa")
    print(f"\nFonética 'Souza': {f1}")
    print(f"Fonética 'Sousa': {f2}")
    print(f"São foneticamente idênticos? {f1 == f2}")