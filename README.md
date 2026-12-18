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

## Arquitetura

1. Léxico e tokenização (`lexer.py`).
2. Parsing, tipos e escopos (`parser.py`).
3. Geração de Assembly MIPS.

## Exemplos disponíveis

- [Programa de entrada](codigo.txt)
- [Programa com erro](codigo_com_erro.txt)
- [Exemplo de saída](saida.asm)

Execute com um destino temporário para preservar os arquivos versionados:

```sh
python3 parser.py codigo.txt /tmp/compiler-example.asm
python3 parser.py codigo_com_erro.txt /tmp/compiler-invalid.asm
```

Projeto acadêmico de compiladores. A execução e os testes de regressão devem ser verificados antes de uma release.
