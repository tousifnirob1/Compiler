T1 = 12
a = 14
T1 = 9
b = 9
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
T1 = b + 2
b = T1
GOTO Lstart_4
LABEL Lend_6
__ret = b
RET
LABEL END_main_7