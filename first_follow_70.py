from collections import defaultdict, OrderedDict

_EPS_ALIASES = {"ε", "ϵ", "EPS", "eps", "epsilon", "Epsilon"}
EPS = "ε"

def _normalize_epsilon(tok: str) -> str:
    return EPS if tok in _EPS_ALIASES else tok

def parse_grammar(lines):
    grammar = OrderedDict()
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        line = line.replace("→", "->").replace("::=", "->")
        if "->" not in line:
            raise ValueError(f"Invalid production (no '->'): {raw}")

        lhs, rhs = [p.strip() for p in line.split("->", 1)]
        if not lhs:
            raise ValueError(f"Missing LHS in production: {raw}")

        prods = []
        for alt in rhs.split("|"):
            alt = alt.strip()
            if not alt:
                prods.append([EPS])
                continue
            tokens = [_normalize_epsilon(t) for t in alt.split()]
            if tokens == []:
                tokens = [EPS]
            prods.append(tokens)

        grammar.setdefault(lhs, []).extend(prods)

    nonterminals = list(grammar.keys())
    nt_set = set(nonterminals)

    terminals = set()
    for rhs_list in grammar.values():
        for prod in rhs_list:
            for tok in prod:
                if tok == EPS:
                    continue
                if tok not in nt_set:
                    terminals.add(tok)

    return grammar, nonterminals, terminals


def compute_first(grammar, nonterminals, terminals):
    # FIRST(): fixed-point method per handout.
    first = defaultdict(set)

    for t in terminals:
        first[t].add(t)
    first[EPS].add(EPS)

    for A in nonterminals:
        first[A]

    changed = True
    while changed:
        changed = False
        for A, prods in grammar.items():
            for prod in prods:
                if len(prod) == 1 and prod[0] == EPS:
                    if EPS not in first[A]:
                        first[A].add(EPS)
                        changed = True
                    continue

                add_epsilon = True
                for X in prod:
                    for sym in (first[X] - {EPS}):
                        if sym not in first[A]:
                            first[A].add(sym)
                            changed = True
                    if EPS in first[X]:
                        add_epsilon = True
                    else:
                        add_epsilon = False
                        break

                if add_epsilon and EPS not in first[A]:
                    first[A].add(EPS)
                    changed = True

    return first


def first_of_sequence(seq, first):
    res = set()
    if not seq or (len(seq) == 1 and seq[0] == EPS):
        res.add(EPS)
        return res
    for X in seq:
        res |= (first[X] - {EPS})
        if EPS in first[X]:
            continue
        else:
            break
    else:
        res.add(EPS)
    return res


def compute_follow(grammar, nonterminals, first, start_symbol):
    # FOLLOW(): Rules 1–3 per handout, iterate to a fixed point.
    follow = {A: set() for A in nonterminals}
    follow[start_symbol].add("$")

    changed = True
    while changed:
        changed = False
        for A, prods in grammar.items():
            for prod in prods:
                for i, B in enumerate(prod):
                    if B not in follow:
                        continue
                    beta = [x for x in prod[i + 1 :] if x != EPS]
                    first_beta = first_of_sequence(beta, first)
                    before = len(follow[B])
                    follow[B] |= (first_beta - {EPS})
                    if EPS in first_beta or not beta:
                        follow[B] |= follow[A]
                    if len(follow[B]) > before:
                        changed = True
    return follow


def _format_set(s):
    ordered = sorted(s, key=lambda x: (x == EPS, x == "$", x))
    return "{" + ", ".join(f"'{x}'" for x in ordered) + "}"


def main():
    try:
        n = int(input("Enter number of productions: ").strip())
    except Exception:
        print("Invalid number.")
        return

    print("Enter productions:")
    lines = [input().rstrip("\n") for _ in range(n)]

    grammar, nonterminals, terminals = parse_grammar(lines)
    start_symbol = nonterminals[0]

    first = compute_first(grammar, nonterminals, terminals)
    follow = compute_follow(grammar, nonterminals, first, start_symbol)

    print("\nFIRST sets:")
    for A in nonterminals:
        print(f"FIRST({A}) = {_format_set(first[A])}")

    print("\nFOLLOW sets:")
    for A in nonterminals:
        print(f"FOLLOW({A}) = {_format_set(follow[A])}")

if __name__ == "__main__":
    main()