from __future__ import annotations

from .globals import CompilerGlobals, CompilerTarget
from .lexer import Lexer
from .parser_match import Pattern

from time import time

if __name__ == "__main__":
    CompilerGlobals(CompilerTarget("dummy", ("dummy","dummy","dummy"), 64, 64))
    lex = Lexer("foo, foo, foo")
    lex.analyse()
    print(lex.tokens)

    number = Pattern(":,'foo'")
    print(number)

    start = time()
    match = number.match(lex)
    end = time()
    print(f"{match} in {end-start:g} seconds.")
