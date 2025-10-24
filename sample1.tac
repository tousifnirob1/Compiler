(1) T1 = 3 * 4
(2) T2 = 2 + T1
(3) a = T2
(1) T1 = a - 5
(2) b = T1
IF a > b GOTO Ltrue_1
GOTO Lfalse_2
LABEL Ltrue_1
PRINT a
GOTO Lend_3
LABEL Lfalse_2
PRINT b
LABEL Lend_3
LABEL Lstart_4
IF b < 20 GOTO Lbody_5
GOTO Lend_6
LABEL Lbody_5
(1) T1 = b + 2
(2) b = T1
GOTO Lstart_4
LABEL Lend_6
MOV __ret, b
RET
LABEL END_main_7