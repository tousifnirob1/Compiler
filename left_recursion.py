def parse_grammar(line):
    line = line.strip()
    line = line.replace('→', '->')
    grammar = {}
    if not line:
        return grammar
    rules = [r.strip() for r in line.split(';') if r.strip()]
    for r in rules:
        head, rhs = r.split('->', 1)
        head = head.strip()
        productions = [p.strip() for p in rhs.split('|')]
        grammar[head] = productions
    return grammar


def eliminate_left_recursion(grammar):
    new_grammar = {}
    for A in grammar:
        alpha = []
        beta = []
        for prod in grammar[A]:
            if prod.startswith(A):
                alpha.append(prod[len(A):])
            else:
                beta.append(prod)
        if alpha:
            A_dash = A + "'"
            new_grammar[A] = [b + A_dash for b in beta]
            new_grammar[A_dash] = [a + A_dash for a in alpha] + ['ε']
        else:
            new_grammar[A] = grammar[A]
    return new_grammar


def print_grammar(grammar):
    for head in grammar:
        print(f"{head} -> {' | '.join(grammar[head])}")


def main():
    print("Enter grammar productions (format: A->Aa|b or A→Aa|b).")
    print("For multiple rules, separate them using ';' (e.g. A->Aa|b; B->Bc|d)")
    line = input("Enter grammar: ").strip()
    if not line:
        print("No input provided.")
        return
    grammar = parse_grammar(line)
    print("\nOriginal Grammar:\n")
    print_grammar(grammar)
    new_grammar = eliminate_left_recursion(grammar)
    print("\nGrammar after eliminating left recursion:\n")
    print_grammar(new_grammar)


if __name__ == "__main__":
    main()
