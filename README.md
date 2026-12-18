# Compilador em Python com saída MIPS

O [analisador léxico](lexer.py) transforma o texto de entrada em tokens. O [parser](parser.py) analisa declarações, expressões, atribuições e estruturas de controle. A análise semântica verifica tipos e escopos antes da geração de Assembly MIPS.

## Execução

Com Python 3, execute na raiz do projeto, substituindo programa.txt por um arquivo escrito na linguagem do compilador:

```sh
python3 parser.py programa.txt resultado.asm
```

O primeiro argumento identifica o código de entrada e o segundo define o destino do Assembly. Escolha um arquivo novo para evitar confundir resultados antigos com os da execução atual.

## Como avaliar

1. Compile um programa válido e confira a mensagem de sucesso e o arquivo gerado.
2. Em uma cópia, altere uma atribuição para usar tipos incompatíveis.
3. Execute com outro nome de saída. Confira os diagnósticos e se a geração foi interrompida diante de erros semânticos.
