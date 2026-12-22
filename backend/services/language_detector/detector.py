"""[EN] Picks en or pt-BR. [PT] Escolhe en ou pt-BR."""
import re

COMMON = {"en": set("the and is of to it that was with this".split()),
          "pt-BR": set("o a e é de que não uma um para com isso os".split())}


# [EN] A manual choice wins; otherwise common words decide. [PT] A escolha manual vence; senão decidem palavras comuns.
def detect(text, choice="auto"):
    if choice in COMMON:
        return choice
    words = re.findall(r"\w+", text.lower())
    return max(COMMON, key=lambda lang: sum(w in COMMON[lang] for w in words))
