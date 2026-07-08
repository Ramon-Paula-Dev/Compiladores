import sys
from lexer import lexer # Puxando o lexer que já fez

class TabelaDeSimbolos:
    def __init__(self):
        # A tabela de símbolos é uma pilha de dicionários. Cada dicionário representa um escopo.
        self.escopos = [{}] 

    def entrar_escopo(self):
        self.escopos.append({})

    def sair_escopo(self):
        # Varre as variáveis do bloco para ver quais não foram usadas antes de destruí-lo
        variaveis_nao_usadas = []
        
        if not self.escopos: 
            return variaveis_nao_usadas
            
        escopo_atual = self.escopos[-1]
        
        for nome, info in escopo_atual.items():
            if not info['usada']:
                variaveis_nao_usadas.append((nome, info['linha'], info['coluna']))

        # Só sai se não for o global
        if len(self.escopos) > 1:
            self.escopos.pop()
            
        return variaveis_nao_usadas

    def declarar(self, nome, tipo, linha, coluna):
        escopo_atual = self.escopos[-1]
        if nome in escopo_atual:
            return False # Variável já declarada neste escopo exato
        
        # Salva como um dicionário para guardar se ela foi usada
        escopo_atual[nome] = {'tipo': tipo, 'usada': False, 'linha': linha, 'coluna': coluna}
        return True

    def buscar_geral(self, nome):
        # Busca a variável do escopo mais interno (atual) até o mais externo (global)
        for escopo in reversed(self.escopos):
            if nome in escopo:
                escopo[nome]['usada'] = True # Marca que a variável foi utilizada
                return escopo[nome]['tipo']
        return None


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0 # Ponteiro para saber em qual token está na lista
        
        # Pega o primeiro token se a lista não estiver vazia
        self.current_token = self.tokens[self.pos] if self.tokens else None
        
        self.errors = [] # Lista para guardar erros sintáticos
        self.semantic_errors = [] # Lista para guardar os erros semânticos
        self.warnings = [] # Lista para guardar os warnings
        self.tabela_simbolos = TabelaDeSimbolos() # Instancia o motor semântico

        # --- VARIÁVEIS PARA GERADOR MIPS DIRETAMENTE NA SINTAXE ---
        self.mips_data = [".data"]
        self.mips_text = [".text", ".globl main", "main:"]
        self.reg_count = 0
        self.label_count = 0
        self.variaveis_declaradas = set() # Para não duplicar variáveis no .data

    # ==========================================
    #        MÉTODOS AUXILIARES DO MIPS
    # ==========================================
    def novo_reg(self):
        # Gera um registador infinito $t0, $t1, $t2...
        reg = f"$t{self.reg_count}"
        self.reg_count += 1
        return reg

    def nova_label(self, prefixo):
        lbl = f"{prefixo}_{self.label_count}"
        self.label_count += 1
        return lbl

    def finalizar_mips(self, ficheiro_saida="codigo_gerado.asm"):
        # Fim do programa no MIPS (syscall de término)
        self.mips_text.append("    li $v0, 10") 
        self.mips_text.append("    syscall")
        
        with open(ficheiro_saida, "w") as f:
            for linha in self.mips_data:
                f.write(linha + "\n")
            f.write("\n")
            for linha in self.mips_text:
                f.write(linha + "\n")

    # ==========================================
    #        MÉTODOS DO PARSER / SINTAXE
    # ==========================================
    def advance(self):
        # Anda uma casa na lista de tokens e pega o proximo
        self.pos += 1
        if self.pos < len(self.tokens):
            self.current_token = self.tokens[self.pos]
        else:
            self.current_token = None # EOF (fim do arquivo)

    def match(self, expected_kind, expected_value=None):
        if not self.current_token:
            self.reporta_erro(f"O ficheiro acabou de repente, esperava encontrar um {expected_kind}")
            return False

        kind, value, linha, coluna = self.current_token
        
        if kind == expected_kind and (expected_value is None or value == expected_value):
            self.advance() 
            return True
        
        esperado = expected_value if expected_value else expected_kind
        self.reporta_erro(f"Erro de sintaxe: Esperava '{esperado}', mas veio '{value}'", linha, coluna)
        return False

    def reporta_erro(self, message, linha=None, coluna=None):
        if linha is None and self.current_token:
            _, _, linha, coluna = self.current_token
        self.errors.append(f"Linha {linha}, Coluna {coluna}: {message}")

    def reporta_erro_semantico(self, message, linha=None, coluna=None):
        if linha is None and self.current_token:
            _, _, linha, coluna = self.current_token
        self.semantic_errors.append(f"Linha {linha}, Coluna {coluna}: {message}")

    def reporta_warning(self, message, linha, coluna):
        self.warnings.append(f"Linha {linha}, Coluna {coluna}: Aviso - {message}")

    def checar_variaveis_nao_usadas(self, lista_nao_usadas):
        for nome, linha, col in lista_nao_usadas:
            self.reporta_warning(f"A variável '{nome}' foi declarada, mas nunca utilizada.", linha, col)

    def checar_tipos_atribuicao(self, tipo_esperado, tipo_recebido, nome_var, linha, coluna):
        if tipo_esperado == 'unknown' or tipo_recebido == 'unknown':
            return
            
        if tipo_esperado == 'int' and tipo_recebido == 'float':
            self.reporta_erro_semantico(f"Incompatibilidade: A variável '{nome_var}' é 'int' e não pode receber um valor 'float' (perda de precisão).", linha, coluna)
        elif tipo_esperado == 'float' and tipo_recebido == 'int':
            pass
        elif tipo_esperado != tipo_recebido:
            self.reporta_erro_semantico(f"Incompatibilidade: A variável '{nome_var}' é do tipo '{tipo_esperado}', mas está a receber '{tipo_recebido}'.", linha, coluna)

    def panic_mode(self):
        while self.current_token:
            kind, value, _, _ = self.current_token
            if value in (';', '}'):
                self.advance()
                return
            if kind in ('INT', 'FLOAT', 'CHAR', 'IF', 'WHILE', 'FOR', 'RETURN'):
                return
            self.advance() 

    def parse_program(self):
        while self.current_token:
            self.parse_direcionamento()
                
        nao_usadas = self.tabela_simbolos.sair_escopo()
        self.checar_variaveis_nao_usadas(nao_usadas)

    def parse_direcionamento(self):
        if not self.current_token:
            return None

        kind, value, _, _ = self.current_token

        try:
            if kind in ('INT', 'FLOAT', 'CHAR', 'VOID'):
                self.parse_declaracao_variavel()
            elif kind == 'IF':
                self.parse_if()
            elif kind == 'WHILE':
                self.parse_while()
            elif kind == 'FOR':
                self.parse_for()
            elif kind == 'IDENT': 
                self.parse_atribuicao()
            else:
                self.reporta_erro(f"Comando iniciado com '{value}' não reconhecido.")
                self.panic_mode() 
                
        except Exception:
            self.panic_mode()

    def parse_declaracao_variavel(self):
        if not self.current_token:
            self.reporta_erro("Erro: era esperada uma declaração de variável.")
            raise Exception("Panic")

        type_token = self.current_token[1]
        self.advance() 

        if not self.current_token or self.current_token[0] != 'IDENT':
            self.reporta_erro("Falta o nome da variável.")
            raise Exception("Panic")
        
        variavel_nome = self.current_token[1]
        linha_decl, col_decl = self.current_token[2], self.current_token[3]
        self.advance() 

        if not self.tabela_simbolos.declarar(variavel_nome, type_token, linha_decl, col_decl):
            self.reporta_erro_semantico(f"A variável '{variavel_nome}' já foi declarada neste escopo.", linha_decl, col_decl)
        else:
            # GERADOR MIPS: Adiciona variável à secção .data se ainda não existir
            if variavel_nome not in self.variaveis_declaradas:
                self.mips_data.append(f"{variavel_nome}: .word 0")
                self.variaveis_declaradas.add(variavel_nome)

        if self.current_token and self.current_token[0] == 'OPER_ATRIBUI':
            self.advance() 
            expressao = self.parse_expression()
            
            if expressao and expressao.get('eval_type'):
                tipo_recebido = expressao['eval_type']
                self.checar_tipos_atribuicao(type_token, tipo_recebido, variavel_nome, linha_decl, col_decl)
            
            # GERADOR MIPS: Grava o valor da expressão na memória da variável
            reg_valor = expressao['reg']
            self.mips_text.append(f"    sw {reg_valor}, {variavel_nome}")

        if not self.match('DELIM', ';'):
            raise Exception("Panic")

    def parse_atribuicao(self):
        if not self.current_token:
            self.reporta_erro("Erro: era esperada uma atribuição.")
            raise Exception("Panic")

        variavel_nome = self.current_token[1]
        linha_uso, col_uso = self.current_token[2], self.current_token[3]
        self.advance() 

        tipo_var = self.tabela_simbolos.buscar_geral(variavel_nome)
        if not tipo_var:
            self.reporta_erro_semantico(f"A variável '{variavel_nome}' está a ser usada mas não foi declarada.", linha_uso, col_uso)

        if not self.match('OPER_ATRIBUI', '='):
            raise Exception("Panic")
        
        expr = self.parse_expression()
        
        tipo_recebido = expr.get('eval_type', 'unknown')
        if tipo_var:
            self.checar_tipos_atribuicao(tipo_var, tipo_recebido, variavel_nome, linha_uso, col_uso)

        # GERADOR MIPS: Grava o valor calculado na variável
        reg_valor = expr['reg']
        self.mips_text.append(f"    sw {reg_valor}, {variavel_nome}")

        if not self.match('DELIM', ';'):
            raise Exception("Panic")

    def parse_if(self):
        self.advance() 
        
        if not self.match('DELIM', '('): raise Exception("Panic")
        
        condition = self.parse_expression() 
        
        lbl_false = self.nova_label("if_false")
        lbl_end = self.nova_label("if_fim")
        
        # GERADOR MIPS: Se a condição for 0 (falsa), salta para o false/else
        self.mips_text.append(f"    beq {condition['reg']}, $zero, {lbl_false}")
        
        if not self.match('DELIM', ')'): raise Exception("Panic")

        self.parse_block() 
        
        # GERADOR MIPS: Fim do bloco True, salta para o final
        self.mips_text.append(f"    j {lbl_end}")
        
        # GERADOR MIPS: Label do Else/False
        self.mips_text.append(f"{lbl_false}:")

        if self.current_token and self.current_token[0] == 'ELSE':
            self.advance() 
            self.parse_block()

        # GERADOR MIPS: Label do Fim do IF
        self.mips_text.append(f"{lbl_end}:")

    def parse_while(self):
        self.advance() 
        
        lbl_inicio = self.nova_label("while_inicio")
        lbl_fim = self.nova_label("while_fim")
        
        # GERADOR MIPS: Início do laço
        self.mips_text.append(f"{lbl_inicio}:")
        
        if not self.match('DELIM', '('): raise Exception("Panic")
        condition = self.parse_expression()
        
        # GERADOR MIPS: Testa a condição, se 0, sai do laço
        self.mips_text.append(f"    beq {condition['reg']}, $zero, {lbl_fim}")
        
        if not self.match('DELIM', ')'): raise Exception("Panic")

        self.parse_block()
        
        # GERADOR MIPS: Volta para avaliar a condição
        self.mips_text.append(f"    j {lbl_inicio}")
        self.mips_text.append(f"{lbl_fim}:")

    def parse_for(self):
        self.advance() 
        if not self.match('DELIM', '('): raise Exception("Panic")

        if not self.current_token:
            self.reporta_erro("O ficheiro acabou no meio do 'for'.")
            raise Exception("Panic")

        self.tabela_simbolos.entrar_escopo() 

        # Parte 1: Init
        if self.current_token[0] in ('INT', 'FLOAT', 'CHAR'):
            self.parse_declaracao_variavel() 
        elif self.current_token[0] == 'IDENT':
            self.parse_atribuicao() 
        else:
            self.match('DELIM', ';') 

        lbl_inicio = self.nova_label("for_inicio")
        lbl_fim = self.nova_label("for_fim")
        lbl_corpo = self.nova_label("for_corpo")
        lbl_inc = self.nova_label("for_incremento")
        
        # GERADOR MIPS: Início do For
        self.mips_text.append(f"{lbl_inicio}:")

        # Parte 2: Condição
        condition = self.parse_expression()
        self.mips_text.append(f"    beq {condition['reg']}, $zero, {lbl_fim}")
        # Salta direto para o corpo do For para não executar o incremento na primeira vez
        self.mips_text.append(f"    j {lbl_corpo}") 
        
        if not self.match('DELIM', ';'): raise Exception("Panic")

        # GERADOR MIPS: Label do incremento (será chamado após o corpo)
        self.mips_text.append(f"{lbl_inc}:")

        # Parte 3: Incremento
        if self.current_token and self.current_token[0] == 'IDENT':
            variavel_nome = self.current_token[1]
            linha_inc, col_inc = self.current_token[2], self.current_token[3]
            self.advance()
            
            tipo_var = self.tabela_simbolos.buscar_geral(variavel_nome)
            if not tipo_var:
                self.reporta_erro_semantico(f"A variável '{variavel_nome}' usada no incremento do for não existe.", linha_inc, col_inc)
            
            if self.match('OPER_ATRIBUI', '='):
                expr = self.parse_expression()
                tipo_recebido = expr.get('eval_type', 'unknown')
                
                if tipo_var:
                    self.checar_tipos_atribuicao(tipo_var, tipo_recebido, variavel_nome, linha_inc, col_inc)
                
                # MIPS: Atualiza variável do incremento
                self.mips_text.append(f"    sw {expr['reg']}, {variavel_nome}")
        
        # Volta ao início para testar a condição de novo após o incremento
        self.mips_text.append(f"    j {lbl_inicio}")
        
        if not self.match('DELIM', ')'): raise Exception("Panic")

        # GERADOR MIPS: Início do Corpo do For
        self.mips_text.append(f"{lbl_corpo}:")
        self.parse_block(cria_escopo=False)
        
        # No fim do corpo, salta para fazer o incremento
        self.mips_text.append(f"    j {lbl_inc}")
        
        # GERADOR MIPS: Fim do for
        self.mips_text.append(f"{lbl_fim}:")
        
        nao_usadas = self.tabela_simbolos.sair_escopo() 
        self.checar_variaveis_nao_usadas(nao_usadas)


    def parse_block(self, cria_escopo=True):
        if not self.match('DELIM', '{'): raise Exception("Panic")
        
        if cria_escopo:
            self.tabela_simbolos.entrar_escopo()
            
        while self.current_token and not (self.current_token[0] == 'DELIM' and self.current_token[1] == '}'):
            self.parse_direcionamento()
        
        if not self.match('DELIM', '}'): raise Exception("Panic")
        
        if cria_escopo:
            nao_usadas = self.tabela_simbolos.sair_escopo()
            self.checar_variaveis_nao_usadas(nao_usadas) 

    def parse_expression(self):
        left = self.parse_termo()

        while self.current_token and self.current_token[0] in ('OPER', 'OPER_LOG'):
            op = self.current_token[1]
            linha_op, col_op = self.current_token[2], self.current_token[3]
            self.advance() 
            right = self.parse_termo()
            
            tipo_esq = left.get('eval_type', 'unknown')
            tipo_dir = right.get('eval_type', 'unknown')
            eval_type = 'unknown'

            if op in ('+', '-', '*', '/', '%'):
                if tipo_esq == 'char' or tipo_dir == 'char':
                    self.reporta_erro_semantico(f"Operação matemática '{op}' não permitida com o tipo 'char'.", linha_op, col_op)
                elif tipo_esq == 'float' or tipo_dir == 'float':
                    eval_type = 'float'
                else:
                    eval_type = 'int'
            elif op in ('&&', '||', '!=', '==', '<=', '>=', '<', '>'):
                if (tipo_esq == 'char' and tipo_dir != 'char') or (tipo_dir == 'char' and tipo_esq != 'char'):
                    self.reporta_erro_semantico(f"Operação lógica '{op}' inválida entre tipos incompatíveis ('{tipo_esq}' e '{tipo_dir}').", linha_op, col_op)
                eval_type = 'int'

            # GERADOR MIPS: Emitir a instrução da operação no registador
            reg_resultado = self.novo_reg()
            mapa_op = {
                '+': 'add', '-': 'sub', '*': 'mul', '/': 'div',
                '==': 'seq', '!=': 'sne', '<': 'slt', '>': 'sgt', '<=': 'sle', '>=': 'sge'
            }
            
            if op in mapa_op:
                inst_mips = mapa_op[op]
                self.mips_text.append(f"    {inst_mips} {reg_resultado}, {left['reg']}, {right['reg']}")

            # Atualiza o left para reter o registador e continuar a expressão
            left = {'eval_type': eval_type, 'reg': reg_resultado}
            
        return left

    def parse_termo(self):
        if not self.current_token:
            self.reporta_erro("Faltou completar a expressão matemática ou lógica.")
            raise Exception("Panic")
            
        kind, value, linha, coluna = self.current_token
        eval_type = 'unknown'
        
        reg_termo = self.novo_reg() # Registador onde o valor deste termo será colocado
        
        if kind in ('IDENT', 'NUM_INT', 'NUM_FLOAT', 'STR_LIT', 'CHAR_LIT'):
            self.advance()
            
            if kind == 'IDENT':
                tipo_var = self.tabela_simbolos.buscar_geral(value)
                if not tipo_var:
                    self.reporta_erro_semantico(f"A variável '{value}' usada na expressão não foi declarada.", linha, coluna)
                else:
                    eval_type = tipo_var
                
                # GERADOR MIPS: Carrega o valor da variável
                self.mips_text.append(f"    lw {reg_termo}, {value}")
                
            elif kind == 'NUM_INT': 
                eval_type = 'int'
                # GERADOR MIPS: Carrega número inteiro
                self.mips_text.append(f"    li {reg_termo}, {value}")
                
            elif kind == 'NUM_FLOAT': 
                eval_type = 'float'
                # (Simplificação: trata floats como se estivessem em registadores normais)
                self.mips_text.append(f"    li {reg_termo}, {int(float(value))}")
                
            elif kind in ('STR_LIT', 'CHAR_LIT'): 
                eval_type = 'char'
                # Carrega o código ASCII se for char
                if len(value) == 3 and kind == 'CHAR_LIT': # Ex: 'a'
                    self.mips_text.append(f"    li {reg_termo}, {ord(value[1])}")
            
            return {'eval_type': eval_type, 'reg': reg_termo}
            
        elif kind == 'DELIM' and value == '(': 
            self.advance()
            expr = self.parse_expression()
            if not self.match('DELIM', ')'): raise Exception("Panic")
            return expr
        
        self.reporta_erro(f"Elemento inválido na expressão: '{value}'")
        raise Exception("Panic")


def main():
    # Agora exige 3 argumentos (o script python, o arquivo de entrada e o de saída)
    if len(sys.argv) < 3:
        print("Uso incorreto!")
        print("Digite no terminal: python parser.py <arquivo_de_entrada.txt> <arquivo_de_saida.asm>")
        return
    
    code_txt = sys.argv[1]
    arquivo_saida = sys.argv[2] # Pega o nome do arquivo de saída passado pelo terminal
    
    try:
        with open(code_txt, 'r') as arq:
            code = arq.read()            
            
        tokens = []
        for token in lexer(code):
            if token[0] != 'TOKEN_INEX':
                tokens.append(token)        
                
        parser = Parser(tokens)
        
        print(f"\n[Compilador] Analisando: {code_txt}")
        
        # O programa é analisado e o código MIPS é gerado nativamente neste passo
        parser.parse_program() 
        
        if parser.errors or parser.semantic_errors or parser.warnings:
            if parser.errors:
                print(f"\nO parser encontrou {len(parser.errors)} erro(s) de sintaxe:")
                for erro in parser.errors:
                    print(f" -> {erro}")
            
            if parser.semantic_errors:
                print(f"\nO analisador semântico encontrou {len(parser.semantic_errors)} erro(s) semântico(s):")
                for erro in parser.semantic_errors:
                    print(f" -> {erro}")
                    
            if parser.warnings:
                print(f"\nO analisador gerou {len(parser.warnings)} WARNING(S):")
                for aviso in parser.warnings:
                    print(f" -> {aviso}")
                    
        # Se não houver erros sintáticos ou semânticos graves, escreve o MIPS no arquivo escolhido pelo usuário!
        if not parser.errors and not parser.semantic_errors:
            print("\n[SUCESSO] Código analisado sem erros sintáticos ou semânticos!")
            parser.finalizar_mips(arquivo_saida) # Passa a variável aqui
            print(f"[MIPS] Código Assembly gerado e salvo em: '{arquivo_saida}'")

    except FileNotFoundError:
        print(f"Erro: O arquivo de entrada '{code_txt}' não foi encontrado. Verifique o nome animal.")

if __name__ == '__main__':
    main()