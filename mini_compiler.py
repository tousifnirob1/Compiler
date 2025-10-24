from __future__ import annotations
import re
import sys
import argparse
import pathlib
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict, Any
import importlib.util, importlib.machinery

# ---------------------- dynamic module loading (your files) ------------------

def _load_module_from(path: str, module_name: str):
    spec = importlib.util.spec_from_loader(
        module_name,
        importlib.machinery.SourceFileLoader(module_name, path)
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)  # type: ignore[attr-defined]
    return mod

BASE_DIR = pathlib.Path(__file__).parent

mod_lexar2 = None
mod_symtab = None
mod_tac = None
mod_first_follow = None
mod_left_rec = None

def _maybe_load():
    global mod_lexar2, mod_symtab, mod_tac, mod_first_follow, mod_left_rec
    try: mod_lexar2 = _load_module_from(str(BASE_DIR / "lexar2.py"), "lexar2")
    except Exception: mod_lexar2 = None
    try: mod_symtab = _load_module_from(str(BASE_DIR / "symbolTable(70).py"), "symbolTable70")
    except Exception: mod_symtab = None
    try: mod_tac = _load_module_from(str(BASE_DIR / "TAC_generator.py"), "TAC_generator")
    except Exception: mod_tac = None
    try: mod_first_follow = _load_module_from(str(BASE_DIR / "first_follow_70.py"), "first_follow_70")
    except Exception: mod_first_follow = None
    try: mod_left_rec = _load_module_from(str(BASE_DIR / "left_recursion.py"), "left_recursion_helper")
    except Exception: mod_left_rec = None

_maybe_load()

# ----------------------------- Task 1: Lexical -------------------------------

KEYWORDS = {"def", "return", "if", "else", "while", "print"}
TYPES     = {"int", "float", "void"}
REL_OPS   = {"==", "!=", "<=", ">=", "<", ">"}
SINGLE    = {
    "(": "LPAREN", ")":"RPAREN",
    "{":"LBRACE", "}":"RBRACE",
    ";":"SEMI",   ",":"COMMA",
    "+":"PLUS",   "-":"MINUS",  "*":"STAR", "/":"SLASH", "%":"PERCENT", "^":"CARET",
    "=":"ASSIGN", "<":"RELOP",  ">":"RELOP",
}

@dataclass
class Token:
    type: str
    value: str
    line: int
    col: int
    def __repr__(self): return f"{self.type}({self.value!r})@{self.line}:{self.col}"

class LexError(Exception): pass

class Lexer:
    def __init__(self, text: str):
        self.text = text
        self.n = len(text)
        self.i = 0
        self.line = 1
        self.col = 1

    def _peek(self, k=0):
        j = self.i + k
        return self.text[j] if 0 <= j < self.n else ""

    def _adv(self, k=1):
        for _ in range(k):
            ch = self._peek()
            if not ch: return
            self.i += 1
            if ch == "\n": self.line += 1; self.col = 1
            else: self.col += 1

    def _skip_ws_comments(self):
        while True:
            while self._peek() and self._peek().isspace(): self._adv()
            if self._peek()=="/" and self._peek(1)=="//":
                # support accidental '///'
                while self._peek() not in {"", "\n"}: self._adv()
                continue
            if self._peek()=="/" and self._peek(1)=="*":
                self._adv(2)
                while True:
                    if self._peek()=="" or (self._peek()=="*" and self._peek(1)=="/"): break
                    self._adv()
                if self._peek()=="*" and self._peek(1)=="/": self._adv(2)
                continue
            break

    def tokens(self) -> List[Token]:
        toks: List[Token] = []
        while True:
            self._skip_ws_comments()
            ch = self._peek()
            if ch == "":
                toks.append(Token("EOF", "", self.line, self.col)); break
            L,C = self.line, self.col
            two = ch + self._peek(1)
            if two in REL_OPS: toks.append(Token("RELOP", two, L, C)); self._adv(2); continue
            if ch in SINGLE: toks.append(Token(SINGLE[ch], ch, L, C)); self._adv(); continue
            if ch.isdigit():
                j=0
                while self._peek(j).isdigit(): j+=1
                if self._peek(j)==".":
                    j+=1
                    if not self._peek(j).isdigit(): raise LexError(f"Malformed float at {L}:{C}")
                    while self._peek(j).isdigit(): j+=1
                lit = self.text[self.i:self.i+j]; toks.append(Token("NUMBER", lit, L, C)); self._adv(j); continue
            if ch.isalpha() or ch=="_":
                j=1
                while (self._peek(j).isalnum() or self._peek(j)=="_"): j+=1
                ident = self.text[self.i:self.i+j]
                ttype = "KEYWORD" if ident in KEYWORDS else "TYPE" if ident in TYPES else "ID"
                toks.append(Token(ttype, ident, L, C)); self._adv(j); continue
            raise LexError(f"Unexpected {ch!r} at {L}:{C}")
        return toks

# ----------------------------- AST & Parser ----------------------------------

class ParseError(Exception): pass
class SemanticError(Exception): pass

@dataclass
class AST: pass

@dataclass
class Program(AST):
    funcs: List['FunctionDef']

@dataclass
class FunctionDef(AST):
    name: str
    params: List[str]
    body: 'Block'

@dataclass
class Block(AST):
    items: List[AST]

@dataclass
class Decl(AST):
    vtype: str
    name: str
    init_tokens: Optional[List[Token]]

@dataclass
class Assign(AST):
    name: str
    expr_tokens: List[Token]

@dataclass
class Print(AST):
    expr_tokens: List[Token]

@dataclass
class Return(AST):
    expr_tokens: List[Token]

@dataclass
class If(AST):
    cond_tokens: List[Token]
    then_block: Block
    else_block: Optional[Block]

@dataclass
class While(AST):
    cond_tokens: List[Token]
    body: Block

class Parser:
    def __init__(self, toks: List[Token]):
        self.toks = toks; self.k=0
    def _cur(self) -> Token: return self.toks[self.k]
    def _eat(self, typ=None, val=None) -> Token:
        t = self._cur()
        if typ and t.type != typ: raise ParseError(f"Expected {typ} at {t.line}:{t.col}, got {t.type}({t.value})")
        if val and t.value != val: raise ParseError(f"Expected {val!r} at {t.line}:{t.col}, got {t.value!r}")
        self.k += 1; return t
    def _at(self, typ, val=None) -> bool:
        t=self._cur()
        return t.type==typ and (val is None or t.value==val)

    def parse_program(self) -> Program:
        funcs=[]
        while not self._at("EOF"): funcs.append(self.function_def())
        return Program(funcs)

    # 'def' ID '(' ... ')' Block | TYPE ID '(' ... ')' Block
    def function_def(self) -> FunctionDef:
        if self._at("KEYWORD","def"):
            self._eat("KEYWORD","def"); name=self._eat("ID").value
        else:
            if not self._at("TYPE"):
                t=self._cur(); raise ParseError(f"Expected 'def' or TYPE at {t.line}:{t.col}")
            self._eat("TYPE"); name=self._eat("ID").value
        self._eat("LPAREN")
        params=[]
        if not self._at("RPAREN"):
            params.append(self._eat("ID").value)
            while self._at("COMMA"): self._eat("COMMA"); params.append(self._eat("ID").value)
        self._eat("RPAREN")
        body=self.block()
        return FunctionDef(name, params, body)

    def block(self) -> Block:
        self._eat("LBRACE"); items=[]
        while not self._at("RBRACE"):
            if self._at("TYPE"): items.append(self.decl())
            else: items.append(self.stmt())
        self._eat("RBRACE"); return Block(items)

    def decl(self) -> Decl:
        vtype=self._eat("TYPE").value; name=self._eat("ID").value
        init=None
        if self._at("ASSIGN"): self._eat("ASSIGN"); init=self._read_expr_until({";"})
        self._eat("SEMI"); return Decl(vtype,name,init)

    def _peek_assign(self) -> bool:
        return (self.k+1 < len(self.toks)) and self.toks[self.k+1].type == "ASSIGN"

    def stmt(self) -> AST:
        t=self._cur()
        if t.type=="ID" and self._peek_assign():
            name=self._eat("ID").value; self._eat("ASSIGN")
            expr=self._read_expr_until({";"}); self._eat("SEMI")
            return Assign(name, expr)
        if t.type=="KEYWORD" and t.value=="print":
            self._eat("KEYWORD"); self._eat("LPAREN")
            expr=self._read_expr_until({")"}); self._eat("RPAREN"); self._eat("SEMI")
            return Print(expr)
        if t.type=="KEYWORD" and t.value=="return":
            self._eat("KEYWORD"); expr=self._read_expr_until({";"}); self._eat("SEMI")
            return Return(expr)
        if t.type=="KEYWORD" and t.value=="if":
            self._eat("KEYWORD"); self._eat("LPAREN")
            cond=self._read_expr_until({")"}); self._eat("RPAREN")
            thenb=self.block(); elseb=None
            if self._at("KEYWORD","else"): self._eat("KEYWORD","else"); elseb=self.block()
            return If(cond, thenb, elseb)
        if t.type=="KEYWORD" and t.value=="while":
            self._eat("KEYWORD"); self._eat("LPAREN")
            cond=self._read_expr_until({")"}); self._eat("RPAREN")
            return While(cond, self.block())

        raise ParseError(f"Invalid statement at {t.line}:{t.col}: {t.type}({t.value})")

    def _read_expr_until(self, terms:set[str]) -> List[Token]:
        depth=0; out=[]
        while True:
            t=self._cur()
            if t.type=="EOF": raise ParseError(f"Unexpected EOF in expression; expected one of {terms}")
            if depth==0 and t.value in terms: break
            out.append(t); self.k+=1
            if t.type=="LPAREN": depth+=1
            elif t.type=="RPAREN": depth-=1
        return out

# -------------------------- Task 2: Symbol Table -----------------------------

@dataclass
class VarInfo:
    name: str
    vtype: str
    line: int
    address: str

class Env:
    """
    Function environment backed by your SymbolTable for Task 2 insert/show.
    IR stages use a simple python set 'declared' to avoid redeclaration.
    """
    def __init__(self, func_name: str):
        self.func_name = func_name
        self.declared: set[str] = set()
        self.address_base = func_name + "_"
        if mod_symtab is not None:
            try:
                self.table = mod_symtab.SymbolTable(97)
            except TypeError:
                try: self.table = mod_symtab.SymbolTable(max_size=97)
                except Exception: self.table = mod_symtab.SymbolTable()
        else:
            self.table = None
            self._dict: Dict[str, VarInfo] = {}

    def _addr(self, name: str) -> str: return self.address_base + name

    def declare(self, name: str, vtype: str, line: int):
        if name in self.declared:
            raise SemanticError(f"Redeclaration of '{name}' (function {self.func_name})")
        self.declared.add(name)
        if self.table is not None:
            size = "4" if vtype == "int" else "8"
            self.table.insert(name, vtype, size, "0", str(line), self._addr(name))
        else:
            self._dict[name] = VarInfo(name, vtype, line, self._addr(name))

    def declare_if_needed(self, name: str, vtype: str, line: int):
        if name not in self.declared:
            self.declare(name, vtype, line)

    def ensure(self, name: str, line: int) -> VarInfo:
        if name not in self.declared:
            raise SemanticError(f"Use of undeclared identifier '{name}' at line {line}")
        if self.table is not None:
            # don't call table.search() to avoid extra prints; fabricate info
            vtype = "int"  # unknown here; symbol table has it, but we avoid calling search() now
            return VarInfo(name, vtype, line, self._addr(name))
        else:
            return self._dict[name]

    def dump(self) -> str:
        if self.table is not None:
            from io import StringIO; import sys as _sys
            buf=StringIO(); _old=_sys.stdout
            try:
                _sys.stdout = buf; self.table.show()
            finally:
                _sys.stdout = _old
            return buf.getvalue()
        else:
            lines = ["NAME\tTYPE\tLINE\tADDRESS"]
            for v in self._dict.values():
                lines.append(f"{v.name}\t{v.vtype}\t{v.line}\t{v.address}")
            return "\n".join(lines)

# ------------------ Task 5: IR/TAC (with TAC_generator.py) -------------------

class IRBuilder:
    def __init__(self):
        if mod_tac is None: raise RuntimeError("TAC_generator.py not found")
        self.tacgen = mod_tac.TACGenerator()
        self.lines: List[str] = []
        self.quads: List[Dict[str, Any]] = []
        self.temp_counter = 0; self.label_counter = 0

    def new_temp(self) -> str: self.temp_counter += 1; return f"t{self.temp_counter}"
    def new_label(self, p="L") -> str: self.label_counter += 1; return f"{p}{self.label_counter}"
    def _expr_text(self, toks: List[Token]) -> str: return " ".join(t.value for t in toks)

    def compile_expr_temp(self, tokens: List[Token]) -> str:
        expr = self._expr_text(tokens).strip()
        if re.fullmatch(r"[A-Za-z_]\w*|\d+(?:\.\d+)?", expr):
            return expr
        t = self.new_temp()
        tacl = self.tacgen.generate(f"{t} = {expr}")
        self.lines.extend(tacl); [self._ingest(l) for l in tacl]
        return t

    def compile_assign(self, lhs: str, tokens: List[Token]):
        expr = self._expr_text(tokens)
        tacl = self.tacgen.generate(f"{lhs} = {expr}")
        self.lines.extend(tacl); [self._ingest(l) for l in tacl]

    def compile_print(self, tokens: List[Token]):
        t = self.compile_expr_temp(tokens)
        self.lines.append(f"PRINT {t}")
        self.quads.append({'op':'print','arg1':t,'arg2':None,'res':None})

    def compile_return(self, tokens: List[Token]):
        t = self.compile_expr_temp(tokens)
        self.lines.append(f"MOV __ret, {t}"); self.quads.append({'op':'mov','arg1':t,'arg2':None,'res':'__ret'})
        self.lines.append("RET"); self.quads.append({'op':'ret','arg1':None,'arg2':None,'res':None})

    def compile_if(self, cond_tokens: List[Token], then_blk: 'BlockCompiler', else_blk: Optional['BlockCompiler']):
        Lt=self.new_label("Ltrue_"); Lf=self.new_label("Lfalse_"); Le=self.new_label("Lend_")
        self._emit_cond(cond_tokens, Lt, Lf)
        self.lines.append(f"LABEL {Lt}"); self.quads.append({'op':'label','arg1':Lt,'arg2':None,'res':None})
        then_blk.emit()
        self.lines.append(f"GOTO {Le}"); self.quads.append({'op':'goto','arg1':Le,'arg2':None,'res':None})
        self.lines.append(f"LABEL {Lf}"); self.quads.append({'op':'label','arg1':Lf,'arg2':None,'res':None})
        if else_blk: else_blk.emit()
        self.lines.append(f"LABEL {Le}"); self.quads.append({'op':'label','arg1':Le,'arg2':None,'res':None})

    def compile_while(self, cond_tokens: List[Token], body_blk: 'BlockCompiler'):
        Ls=self.new_label("Lstart_"); Lb=self.new_label("Lbody_"); Le=self.new_label("Lend_")
        self.lines.append(f"LABEL {Ls}"); self.quads.append({'op':'label','arg1':Ls,'arg2':None,'res':None})
        self._emit_cond(cond_tokens, Lb, Le)
        self.lines.append(f"LABEL {Lb}"); self.quads.append({'op':'label','arg1':Lb,'arg2':None,'res':None})
        body_blk.emit()
        self.lines.append(f"GOTO {Ls}"); self.quads.append({'op':'goto','arg1':Ls,'arg2':None,'res':None})
        self.lines.append(f"LABEL {Le}"); self.quads.append({'op':'label','arg1':Le,'arg2':None,'res':None})

    def _emit_cond(self, cond_tokens: List[Token], Lt: str, Lf: str):
        idx=None
        for i,t in enumerate(cond_tokens):
            if t.type=="RELOP": idx=i; break
        if idx is None:
            a=self.compile_expr_temp(cond_tokens)
            self.lines.append(f"IFNZ {a} GOTO {Lt}"); self.quads.append({'op':'ifnz','arg1':a,'arg2':None,'res':Lt})
            self.lines.append(f"GOTO {Lf}"); self.quads.append({'op':'goto','arg1':Lf,'arg2':None,'res':None})
            return
        left=cond_tokens[:idx]; right=cond_tokens[idx+1:]; op=cond_tokens[idx].value
        a=self.compile_expr_temp(left); b=self.compile_expr_temp(right)
        self.lines.append(f"IF {a} {op} {b} GOTO {Lt}")
        self.lines.append(f"GOTO {Lf}")
        self.quads.append({'op':'if'+op,'arg1':a,'arg2':b,'res':Lt})
        self.quads.append({'op':'goto','arg1':Lf,'arg2':None,'res':None})

    def _ingest(self, s: str):
        m=re.match(r"\(\d+\)\s+(.*)", s)
        if m: s=m.group(1)
        mu=re.match(r"(\w+)\s*=\s*(uplus|uminus)\s+(\w+)", s)
        if mu:
            r,op,a=mu.groups(); self.quads.append({'op':('u+' if op=='uplus' else 'u-'),'arg1':a,'arg2':None,'res':r}); return
        mb=re.match(r"(\w+)\s*=\s*(\w+|\d+(?:\.\d+)?)\s*([+\-*/%^])\s*(\w+|\d+(?:\.\d+)?)", s)
        if mb:
            r,a,op,b=mb.groups(); self.quads.append({'op':op,'arg1':a,'arg2':b,'res':r}); return
        ms=re.match(r"(\w+)\s*=\s*(\w+|\d+(?:\.\d+)?)", s)
        if ms:
            r,a=ms.groups(); self.quads.append({'op':'mov','arg1':a,'arg2':None,'res':r}); return
        self.quads.append({'op':';raw','arg1':s,'arg2':None,'res':None})

class BlockCompiler:
    def __init__(self, env: 'Env', ir: IRBuilder, block: Block):
        self.env=env; self.ir=ir; self.block=block
    def emit(self):
        for it in self.block.items:
            if isinstance(it, Decl):
                # Only ensure at IR time; declarations were inserted earlier (Task 2)
                self.env.declare_if_needed(it.name, it.vtype, line=0)  # harmless if already present
                if it.init_tokens:
                    self.ir.compile_assign(it.name, it.init_tokens)
            elif isinstance(it, Assign):
                self.env.ensure(it.name, line=0)
                self.ir.compile_assign(it.name, it.expr_tokens)
            elif isinstance(it, Print):
                self.ir.compile_print(it.expr_tokens)
            elif isinstance(it, Return):
                self.ir.compile_return(it.expr_tokens)
            elif isinstance(it, If):
                BlockCompiler(self.env, self.ir, it.then_block)
                then_blk = BlockCompiler(self.env, self.ir, it.then_block)
                else_blk = BlockCompiler(self.env, self.ir, it.else_block) if it.else_block else None
                self.ir.compile_if(it.cond_tokens, then_blk, else_blk)
            elif isinstance(it, While):
                body_blk = BlockCompiler(self.env, self.ir, it.body)
                self.ir.compile_while(it.cond_tokens, body_blk)
            else:
                raise RuntimeError(f"Unhandled AST node {it}")

# -------------------------- Task 6: Optimizer --------------------------------

def is_number(x: str) -> bool: return bool(re.fullmatch(r"\d+(?:\.\d+)?", str(x)))
def num(x: str) -> float: return float(x) if "." in str(x) else int(x)

class Optimizer:
    def __init__(self, quads: List[Dict[str, Any]]): self.quads=quads
    def run_all(self) -> List[Dict[str, Any]]:
        q=self.const_prop_fold(self.quads)
        q=self.dead_code_elim(q)
        return q
    def const_prop_fold(self, quads):
        env: Dict[str,str]={}; out=[]
        for q in quads:
            op=q['op']
            if op in ('label','goto','ret','print','if==','if!=','if<','if>','if<=','if>=','ifnz',';raw'):
                if op.startswith('if') or op=='label': env={}
                out.append(q); continue
            if op=='mov':
                a=q['arg1']; a=env.get(a,a)
                if is_number(a): env[q['res']]=a
                else: env.pop(q['res'], None)
                out.append({'op':'mov','arg1':a,'arg2':None,'res':q['res']}); continue
            if op in ('+','-','*','/','%','^','u+','u-'):
                a=q['arg1']; b=q['arg2']; a=env.get(a,a); b=env.get(b,b) if b is not None else None
                folded=None
                try:
                    if op in ('u+','u-'):
                        if is_number(a): folded= +num(a) if op=='u+' else -num(a)
                    elif is_number(a) and is_number(b):
                        folded = {'+':num(a)+num(b), '-':num(a)-num(b), '*':num(a)*num(b),
                                  '/':num(a)/num(b), '%':num(a)%num(b), '^':num(a)**num(b)}[op]
                except Exception: folded=None
                if folded is not None:
                    val = str(int(folded)) if isinstance(folded,int) or (isinstance(folded,float) and folded.is_integer()) else str(folded)
                    env[q['res']]=val; out.append({'op':'mov','arg1':val,'arg2':None,'res':q['res']})
                else:
                    env.pop(q['res'], None); out.append({'op':op,'arg1':a,'arg2':b,'res':q['res']})
                continue
            out.append(q)
        return out
    def dead_code_elim(self, quads):
        live=set(['__ret']); essential={'print','ret','label','goto','if==','if!=','if<','if>','if<=','if>=','ifnz'}
        out=[]
        for q in reversed(quads):
            op=q['op']
            if op in essential:
                for k in ('arg1','arg2'):
                    v=q.get(k); 
                    if isinstance(v,str) and v and not is_number(v): live.add(v)
                out.append(q); continue
            if op in ('mov','+','-','*','/','%','^','u+','u-'):
                res=q['res']
                if isinstance(res,str) and res in live:
                    for k in ('arg1','arg2'):
                        v=q.get(k); 
                        if isinstance(v,str) and v and not is_number(v): live.add(v)
                    out.append(q)
                else:
                    pass
                continue
            out.append(q)
        out.reverse(); return out

# ----------------------- Task 7: Assembly Generator --------------------------

class AsmGenerator:
    def __init__(self): self.syms: Dict[str,None] = {}; self.code: List[str]=[]
    def _touch(self, s: Optional[str]):
        if isinstance(s,str) and s and not is_number(s): self.syms[s]=None
    def _op(self, op:str) -> str: return {"+":"ADD","-":"SUB","*":"MUL","/":"DIV","%":"MOD","^":"POW"}[op]
    def translate(self, quads: List[Dict[str, Any]]) -> List[str]:
        for q in quads:
            op=q['op']
            if op=='label': self.code.append(f"{q['arg1']}:")
            elif op=='goto': self.code.append(f"    JMP {q['arg1']}")
            elif op.startswith('if'):
                a=q['arg1']; b=q['arg2']; L=q['res']; self._touch(a); self._touch(b)
                self.code.append(f"    LOAD {a}"); 
                if op!='ifnz': self.code.append(f"    CMP {b}")
                j={"if<":"JLT","if>":"JGT","if==":"JEQ","if!=":"JNE","if<=":"JLE","if>=":"JGE","ifnz":"JNE"}[op]
                self.code.append(f"    {j} {L}")
            elif op=='print':
                a=q['arg1']; self._touch(a); self.code.append(f"    PRINT {a}")
            elif op=='ret': self.code.append("    RET")
            elif op=='mov':
                a=q['arg1']; r=q['res']; self._touch(a); self._touch(r)
                if is_number(a): self.code.append(f"    LOADI {a}"); self.code.append(f"    STORE {r}")
                else: self.code.append(f"    MOV {r}, {a}")
            elif op in ('+','-','*','/','%','^'):
                a=q['arg1']; b=q['arg2']; r=q['res']; self._touch(a); self._touch(b); self._touch(r)
                self.code.append(f"    LOAD {a}"); self.code.append(f"    {self._op(op)} {b}"); self.code.append(f"    STORE {r}")
            elif op in ('u+','u-'):
                a=q['arg1']; r=q['res']; self._touch(a); self._touch(r)
                if op=='u+': self.code.append(f"    MOV {r}, {a}")
                else: self.code.append(f"    LOADI 0"); self.code.append(f"    SUB {a}"); self.code.append(f"    STORE {r}")
            else:
                self.code.append(f"    ; {op} {q.get('arg1')} {q.get('arg2')} {q.get('res')}")
        out=[".DATA"]; 
        for s in sorted(self.syms.keys()): out.append(f"{s}: 0")
        out.append(""); out.append(".TEXT"); out.extend(self.code); return out

# ---------------------------- Orchestration ----------------------------------

class Compiler:
    def _ast_text(self, ast: Program) -> str:
        lines=[]
        def p(d): return "  "*d
        def walk(n,d=0):
            if isinstance(n, Program):
                lines.append("Program"); [walk(f,1) for f in n.funcs]
            elif isinstance(n, FunctionDef):
                lines.append(p(d)+f"FunctionDef {n.name}({', '.join(n.params)})"); walk(n.body,d+1)
            elif isinstance(n, Block):
                lines.append(p(d)+"Block"); [walk(i,d+1) for i in n.items]
            elif isinstance(n, Decl):
                lines.append(p(d)+f"Decl {n.vtype} {n.name}"+(" = <expr>" if n.init_tokens else ""))
            elif isinstance(n, Assign):
                lines.append(p(d)+f"Assign {n.name} = <expr>")
            elif isinstance(n, Print):
                lines.append(p(d)+"Print(<expr>)")
            elif isinstance(n, Return):
                lines.append(p(d)+"Return <expr>")
            elif isinstance(n, If):
                lines.append(p(d)+"If(<cond>)"); walk(n.then_block,d+1)
                if n.else_block: lines.append(p(d)+"Else:"); walk(n.else_block,d+1)
            elif isinstance(n, While):
                lines.append(p(d)+"While(<cond>)"); walk(n.body,d+1)
        walk(ast); return "\n".join(lines)

    def _write(self, path: pathlib.Path, text: str):
        path.write_text(text, encoding="utf-8"); print(f"  -> {path}")

    def compile(self, source: str, name: str):
        base = pathlib.Path(name).name if name != "<stdin>" else "output"
        base_path = pathlib.Path(base)
        print(f"\n================= Compiling {name} =================")

        # Task 1: Lex
        print("\n[TASK 1] Lexical Analysis (tokenization)")
        toks = Lexer(source).tokens()
        tok_dump = "\n".join(f"{t.line}:{t.col}\t{t.type:<10}\t{t.value}" for t in toks)
        self._write(base_path.with_suffix(".tok"), tok_dump)
        if mod_lexar2 is not None:
            try:
                print("  (extra view from lexar2.py)")
                for ln, tk, typ in mod_lexar2.lexical_analyzer(source)[:80]:
                    print(f"    {ln}\t{tk}\t{typ}")
            except Exception as e:
                print(f"    [lexar2 failed: {e}]")

        # Task 3: Syntax
        print("\n[TASK 3] Syntax Analysis (grammar validation)")
        parser = Parser(toks)
        ast = parser.parse_program()
        print("  Syntax: OK")

        # Task 4: AST
        print("\n[TASK 4] Parser / Abstract Syntax Tree")
        ast_text = self._ast_text(ast); print(ast_text); self._write(base_path.with_suffix(".ast"), ast_text)

        # Task 2: Symbol Table (declare everything ONCE)
        print("\n[TASK 2] Symbol Table Creation")
        envs: Dict[str, Env] = {}
        def declare_all(block: Block, env: Env):
            for it in block.items:
                if isinstance(it, Decl):
                    env.declare(it.name, it.vtype, line=0)
                elif isinstance(it, If):
                    declare_all(it.then_block, env)
                    if it.else_block: declare_all(it.else_block, env)
                elif isinstance(it, While):
                    declare_all(it.body, env)
        for f in ast.funcs:
            env = Env(f.name); envs[f.name]=env
            for p in f.params: env.declare(p, "int", line=0)
            declare_all(f.body, env)
            # dump per function
            self._write(pathlib.Path(f"{base}.{f.name}.sym"), "Function: "+f.name+"\n"+env.dump()+"\n")
        self._write(base_path.with_suffix(".sym"), "\n".join(["Function: "+fn+"\n"+envs[fn].dump()+"\n" for fn in envs]))

        # Task 5: IR/TAC
        print("\n[TASK 5] Intermediate Code Generation (TAC)")
        ir = IRBuilder()
        for f in ast.funcs:
            BlockCompiler(envs[f.name], ir, f.body).emit()
            Lend = ir.new_label(f"END_{f.name}_"); ir.lines.append(f"LABEL {Lend}"); ir.quads.append({'op':'label','arg1':Lend,'arg2':None,'res':None})
        self._write(base_path.with_suffix(".tac"), "\n".join(ir.lines))
        quad_lines = ["OP\tARG1\tARG2\tRES"] + [f"{q['op']}\t{q.get('arg1','')}\t{q.get('arg2','')}\t{q.get('res','')}" for q in ir.quads]
        self._write(base_path.with_suffix(".quad.txt"), "\n".join(quad_lines))

        # Task 6: Optimization
        print("\n[TASK 6] Code Optimization (const prop, folding, DCE)")
        opt = Optimizer(ir.quads).run_all()
        opt_text = ["OP\tARG1\tARG2\tRES"] + [f"{q['op']}\t{q.get('arg1','')}\t{q.get('arg2','')}\t{q.get('res','')}" for q in opt]
        self._write(base_path.with_suffix(".opt.quad.txt"), "\n".join(opt_text))
        opt_tac = []
        for q in opt:
            op=q['op']
            if op=='mov': opt_tac.append(f"{q['res']} = {q['arg1']}")
            elif op in ('+','-','*','/','%','^'): opt_tac.append(f"{q['res']} = {q['arg1']} {op} {q['arg2']}")
            elif op=='print': opt_tac.append(f"PRINT {q['arg1']}")
            elif op=='label': opt_tac.append(f"LABEL {q['arg1']}")
            elif op=='goto': opt_tac.append(f"GOTO {q['arg1']}")
            elif op=='ret': opt_tac.append("RET")
            elif op=='ifnz': opt_tac.append(f"IFNZ {q['arg1']} GOTO {q['res']}")
            elif op.startswith('if'): opt_tac.append(f"IF {q['arg1']} {op[2:]} {q['arg2']} GOTO {q['res']}")
            elif op in ('u+','u-'): opt_tac.append(f"{q['res']} = {'+' if op=='u+' else '-'}{q['arg1']}")
            else: opt_tac.append(f"; {op} {q.get('arg1')} {q.get('arg2')} {q.get('res')}")
        self._write(base_path.with_suffix(".opt.tac"), "\n".join(opt_tac))

        # Task 7: Assembly
        print("\n[TASK 7] Assembly Code Generation")
        asm = AsmGenerator().translate(opt)
        self._write(base_path.with_suffix(".asm"), "\n".join(asm))
        print("\nDone.\n")

# ----------------------------------- CLI -------------------------------------

EXAMPLE_1 = """\
int main() {
    int a; int b;
    a = 2 + 3 * 4;
    b = a - 5;
    if (a > b) {
        print(a);
    } else {
        print(b);
    }
    while (b < 20) {
        b = b + 2;
    }
    return b;
}
"""

EXAMPLE_2 = """\
def sum2(x, y) {
    int s;
    s = x + y;
    return s;
}

def main() {
    int r;
    r = sum2(10, 32);
    print(r);
    return r;
}
"""

def main():
    ap = argparse.ArgumentParser(description="Mini Compiler (Tasks 1..7, fixed redeclaration)")
    ap.add_argument("-i","--input", nargs="*", help="One or more TinyLang source files")
    ap.add_argument("-s","--source", help="Compile source code from a string")
    ap.add_argument("--examples", action="store_true", help="Print example programs and exit")
    args = ap.parse_args()

    if args.examples:
        print("--- Example 1 ---"); print(EXAMPLE_1)
        print("--- Example 2 ---"); print(EXAMPLE_2)
        return

    sources: List[Tuple[str,str]] = []
    if args.source: sources.append(("<stdin>", args.source))
    if args.input:
        for p in args.input:
            txt = pathlib.Path(p).read_text(encoding="utf-8"); sources.append((p, txt))

    if not sources:
        print("No input provided. Use -i or -s. Try --examples."); sys.exit(1)

    comp = Compiler()
    for name, src in sources:
        try:
            comp.compile(src, name)
        except (LexError, ParseError, SemanticError) as e:
            print(f"\nCompilation failed for {name}: {e}")
            sys.exit(2)

if __name__ == "__main__":
    main()
