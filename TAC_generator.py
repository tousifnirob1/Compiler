import re
from typing import List, Tuple

class TACGenerator:
    def __init__(self, allow_x_as_times: bool = False):
        self.allow_x_as_times = allow_x_as_times
        self.temp_counter = 0

        # precedence / associativity
        self.prec = {
            '=': 1,
            '+': 2, '-': 2,
            '*': 3, '/': 3, '%': 3,
            'u+': 4, 'u-': 4,      
            '^': 5,                
        }
        self.assoc = {
            '=': 'right',
            '+': 'left', '-': 'left',
            '*': 'left', '/': 'left', '%': 'left',
            'u+': 'right', 'u-': 'right',
            '^': 'right',
        }
        self.binary_ops = {'+', '-', '*', '/', '%', '^', '='}
        self.unary_ops = {'u+', 'u-'}


    def generate(self, expression: str) -> List[str]:
        tokens = self._tokenize(expression)
        postfix = self._infix_to_postfix(tokens)
        lines, _ = self._postfix_to_tac(postfix)
        return [f"({i}) {line}" for i, line in enumerate(lines, 1)]

    def _normalize_unicode_ops(self, s: str) -> str:
        replacements = {
            '–': '-', '—': '-', '−': '-',      
            '×': '*', '✕': '*', '∙': '*', '·': '*',
            '÷': '/',
        }
        for k, v in replacements.items():
            s = s.replace(k, v)
        return s

    def _tokenize(self, expr: str) -> List[str]:
        expr = self._normalize_unicode_ops(expr.strip())
        if not expr:
            return []

        # Basic tokenizer: identifiers, numbers, single-char ops/parens
        pattern = re.compile(r'\s*([A-Za-z_]\w*|\d+(?:\.\d+)?|[()+\-*/^%=])')
        pos, n = 0, len(expr)
        tokens: List[str] = []
        while pos < n:
            m = pattern.match(expr, pos)
            if not m:
                raise SyntaxError(f"Unexpected character at position {pos}: {expr[pos]!r}")
            tokens.append(m.group(1))
            pos = m.end()

        # Optional: treat letter 'x' between value-like tokens as multiplication.
        if self.allow_x_as_times:
            tokens = self._convert_letter_x_between_operands(tokens)

        # Mark unary + or - as u+ / u-
        tokens = self._mark_unary_plus_minus(tokens)
        return tokens

    def _is_ident(self, t: str) -> bool:
        return bool(re.fullmatch(r'[A-Za-z_]\w*', t))

    def _is_number(self, t: str) -> bool:
        return bool(re.fullmatch(r'\d+(?:\.\d+)?', t))

    def _is_value_token(self, t: str) -> bool:
        """Token that can start/finish a value."""
        return self._is_ident(t) or self._is_number(t) or t in {')', '('} or t in self.unary_ops

    def _convert_letter_x_between_operands(self, tokens: List[str]) -> List[str]:
        """Convert a bare 'x' to '*' ONLY if it's between two value-like tokens."""
        out: List[str] = []
        for i, tok in enumerate(tokens):
            if tok == 'x':
                prev_is_val = i > 0 and self._is_value_token(tokens[i - 1])
                next_is_val = i + 1 < len(tokens) and self._is_value_token(tokens[i + 1])
                out.append('*' if (prev_is_val and next_is_val) else tok)
            else:
                out.append(tok)
        return out

    def _mark_unary_plus_minus(self, tokens: List[str]) -> List[str]:
        """Turn leading/after-op +/- into u+ / u-."""
        out: List[str] = []
        prev: str | None = None
        for tok in tokens:
            if tok in {'+', '-'}:
                if prev is None or prev in self.binary_ops or prev in {'(', '='} or prev in self.unary_ops:
                    out.append('u' + tok)
                else:
                    out.append(tok)
            else:
                out.append(tok)
            prev = out[-1]
        return out

    # --- shunting-yard (infix -> postfix)

    def _infix_to_postfix(self, tokens: List[str]) -> List[str]:
        output: List[str] = []
        stack: List[str] = []
        for tok in tokens:
            if self._is_ident(tok) or self._is_number(tok):
                output.append(tok)
            elif tok in self.unary_ops or tok in self.binary_ops:
                p_tok = self.prec[tok]
                assoc = self.assoc[tok]
                while stack:
                    top = stack[-1]
                    if top == '(':
                        break
                    p_top = self.prec[top]
                    if (assoc == 'left' and p_tok <= p_top) or (assoc == 'right' and p_tok < p_top):
                        output.append(stack.pop())
                    else:
                        break
                stack.append(tok)
            elif tok == '(':
                stack.append(tok)
            elif tok == ')':
                while stack and stack[-1] != '(':
                    output.append(stack.pop())
                if not stack:
                    raise SyntaxError("Mismatched parentheses")
                stack.pop()  # discard '('
                # If a unary op sits before '(', apply it now
                if stack and stack[-1] in self.unary_ops:
                    output.append(stack.pop())
            else:
                raise SyntaxError(f"Unknown token: {tok}")

        while stack:
            op = stack.pop()
            if op in {'(', ')'}:
                raise SyntaxError("Mismatched parentheses")
            output.append(op)
        return output

    def _postfix_to_tac(self, postfix: List[str]) -> Tuple[List[str], str]:
        stack: List[str] = []
        code: List[str] = []
        self.temp_counter = 0

        def new_temp() -> str:
            self.temp_counter += 1
            return f"T{self.temp_counter}"

        for tok in postfix:
            if self._is_ident(tok) or self._is_number(tok):
                stack.append(tok)
            elif tok in self.unary_ops:
                if not stack:
                    raise SyntaxError("Missing operand for unary operator")
                a = stack.pop()
                t = new_temp()
                opname = "uplus" if tok == 'u+' else "uminus"
                code.append(f"{t} = {opname} {a}")
                stack.append(t)
            elif tok == '=':
                if len(stack) < 2:
                    raise SyntaxError("Malformed assignment")
                rhs = stack.pop()
                lhs = stack.pop()
                code.append(f"{lhs} = {rhs}")
                stack.append(lhs) 
            else:
                # binary operator
                if len(stack) < 2:
                    raise SyntaxError(f"Missing operand for operator '{tok}'")
                b = stack.pop()
                a = stack.pop()
                t = new_temp()
                code.append(f"{t} = {a} {tok} {b}")
                stack.append(t)

        # Return the final name on the stack for completeness
        result = stack[-1] if stack else ""
        return code, result


def main():
    import argparse, pathlib, sys
    p = argparse.ArgumentParser(description="Generate Three-Address Code (TAC) from an expression.")
    p.add_argument("-f", "--file", help="Read one expression per line from this file.")
    p.add_argument("-x", "--allow-letter-x", action="store_true",
                   help="Treat the letter 'x' *between operands* as multiplication.")
    args = p.parse_args()

    gen = TACGenerator(allow_x_as_times=args.allow_letter_x)

    # Collect expressions
    exprs: List[str] = []
    if args.file:
        text = pathlib.Path(args.file).read_text(encoding="utf-8")
        exprs = [line.strip() for line in text.splitlines() if line.strip()]
    else:
        try:
            expr = input("Enter expression: ").strip()
        except EOFError:
            expr = ""
        if expr:
            exprs = [expr]

    if not exprs:
        print("No expressions provided.", file=sys.stderr)
        sys.exit(1)

    for i, ex in enumerate(exprs, 1):
        print(f"Expression {i}: {ex}")
        try:
            for line in gen.generate(ex):
                print(line)
        except SyntaxError as e:
            print(f"Error: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
