.DATA
T1: 0
__ret: 0
a: 0
b: 0

.TEXT
    LOADI 12
    STORE T1
    LOADI 14
    STORE a
    LOADI 9
    STORE T1
    LOADI 9
    STORE b
    LOAD a
    CMP b
    JGT Ltrue_1
    JMP Lfalse_2
Ltrue_1:
    PRINT a
    JMP Lend_3
Lfalse_2:
    PRINT b
Lend_3:
Lstart_4:
    LOAD b
    CMP 20
    JLT Lbody_5
    JMP Lend_6
Lbody_5:
    LOAD b
    ADD 2
    STORE T1
    MOV b, T1
    JMP Lstart_4
Lend_6:
    MOV __ret, b
    RET
END_main_7: