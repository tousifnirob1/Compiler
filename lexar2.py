import re

# List of 32 keywords in C
keywords = {
    "auto", "break", "case", "char", "const", "continue", "default",
    "do", "double", "else", "enum", "extern", "float", "for", "goto",
    "if", "int", "long", "register", "return", "short", "signed",
    "sizeof", "static", "struct", "switch", "typedef", "union",
    "unsigned", "void", "volatile", "while"
}

# Token categories
token_types = {
    "parenthesis": r"[(){}\[\]]",
    "punctuation": r"[;:,]",
    "arithmetic_op": r"[+\-*/]",
    "logical_op": r"(>=|<=|==|!=|>|<)",
    "assign_op": r"=",
    "constant": r"\b\d+\b",
    "identifier": r"[A-Za-z_]\w*",
    "comment": r"//.*"
}

def classify_token(token):
    if token in keywords:
        return "keyword"
    for t_type, pattern in token_types.items():
        if re.fullmatch(pattern, token):
            return t_type
    return None

def lexical_analyzer(code):
    tokens = re.findall(r"//.*|>=|<=|==|!=|[A-Za-z_]\w*|\d+|[+\-*/=<>;:,\[\]{}()]", code)

    result = []
    lines = code.splitlines()
    for line_no, line in enumerate(lines, start=1):
        line_tokens = re.findall(r"//.*|>=|<=|==|!=|[A-Za-z_]\w*|\d+|[+\-*/=<>;:,\[\]{}()]", line)
        for token in line_tokens:
            token_type = classify_token(token)
            if token_type:
                result.append((line_no, token, token_type))
    return result

if __name__ == "__main__":
    # Open and read a C file (example: input.c)
    with open("input.c", "r") as f:
        code = f.read()

    tokens = lexical_analyzer(code)

    # Print output in required format
    for line_no, token, token_type in tokens:
        print(f"{line_no}\t{token}\t{token_type}")
