import re

keywords = {"if", "else", "int", "float", "char", "void", "return", "for", "while", "do", "break", "continue"}

parenthesis = {"(", ")", "{", "}", "[", "]"}
punctuation = {";", ":", ","}
arithmetic_ops = {"+", "-", "*", "/", "="}
logical_ops = {">", "<", ">=", "<=", "==", "!="}

file_path = "input.c"  
with open(file_path, "r") as f:
    code = f.read()

code = re.sub(r"//.*", "", code)              
code = re.sub(r"/\*[\s\S]*?\*/", "", code)    

tokens = re.findall(r"[A-Za-z_]\w*|\d+\.\d+|\d+|'.'|==|!=|>=|<=|[^\s]", code)

found = {
    "Keyword": set(),
    "Identifier": set(),
    "Constant": set(),
    "Arithmetic Operator": set(),
    "Logical Operator": set(),
    "Punctuation": set(),
    "Parenthesis": set()
}


for token in tokens:
    if token in keywords:
        found["Keyword"].add(token)
    elif token in parenthesis:
        found["Parenthesis"].add(token)
    elif token in punctuation:
        found["Punctuation"].add(token)
    elif token in arithmetic_ops:
        found["Arithmetic Operator"].add(token)
    elif token in logical_ops:
        found["Logical Operator"].add(token)
    elif re.match(r"^\d+$", token) or re.match(r"^\d+\.\d+$", token) or re.match(r"^'.'$", token):
        found["Constant"].add(token)
    elif re.match(r"^[A-Za-z_]\w*$", token):
        found["Identifier"].add(token)


for category, items in found.items():
    print(f"{category} ({len(items)}): {', '.join(items)}")