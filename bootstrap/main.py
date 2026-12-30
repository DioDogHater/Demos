from __future__ import annotations

from .globals import CompilerGlobals, CompilerTarget
from .lexer import Lexer
from .parser_match import Pattern
from .parser import TranslationUnit

from time import time

if __name__ == "__main__":
    CompilerGlobals(CompilerTarget("dummy", ("dummy","dummy","dummy"), 64, 64))
    lex = Lexer("fn test()")
    lex.analyse()
    print(lex.tokens)

    func_def = Pattern("'fn' :0.NAME. '(' ,0(:1.NAME. ?(':' :2.NAME.)) ')'")

    start = time()
    match = func_def.match(lex)
    end = time()
    print(f"{match} in {end-start:.6f} seconds.")
