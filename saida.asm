.data
a: .word 0
b: .word 0
i: .word 0

.text
.globl main
main:
    li $t0, 5
    sw $t0, a
    li $t1, 10
    sw $t1, b
    lw $t2, a
    lw $t3, b
    slt $t4, $t2, $t3
    beq $t4, $zero, if_false_0
    lw $t5, a
    li $t6, 1
    add $t7, $t5, $t6
    sw $t7, a
    j if_fim_1
if_false_0:
    lw $t8, a
    li $t9, 1
    sub $t10, $t8, $t9
    sw $t10, a
if_fim_1:
    li $t11, 0
    sw $t11, i
for_inicio_2:
    lw $t12, i
    li $t13, 10
    slt $t14, $t12, $t13
    beq $t14, $zero, for_fim_3
    j for_corpo_4
for_incremento_5:
    lw $t15, i
    li $t16, 1
    add $t17, $t15, $t16
    sw $t17, i
    j for_inicio_2
for_corpo_4:
    lw $t18, b
    li $t19, 2
    mul $t20, $t18, $t19
    sw $t20, b
    j for_incremento_5
for_fim_3:
    li $v0, 10
    syscall
