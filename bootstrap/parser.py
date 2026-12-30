from __future__ import annotations

from .ast_nodes import *
from .lexer import *
from .parser_match import *

"""
This module will convert the stream of tokens provided by the lexer into an
ordered AST Node structure.
"""

class ExprMatcher:
    NUMBER = TypePattern((TkType.INT, TkType.FLOAT))
    ADD, SUB, MUL, DIV, FLOOR_DIV, MOD = (None for _ in range(6))

    @classmethod
    def register_predefs(cls) -> None:
        for i in ("NUMBER", "ADD", "SUB", "MUL", "DIV", "FLOOR", "MOD"):
            Pattern.predef_patterns.setdefault(i, getattr(cls, i))

    @classmethod
    def parse_term(cls, lexer : Lexer) -> Expr | None:
        return None

    @classmethod
    def parse(cls, lexer : Lexer) -> Expr | None:
        return None

class TranslationUnit:
    def __init__(self, source : str, name : str = "unknown") -> None:
        self.__lex = Lexer(source, name)
        self.__AST : ASTNode | None = None

    @property
    def source(self) -> str:
        return self.__lex.source

    @property
    def name(self) -> str:
        return self.__lex.name

    def parse_term_expr(self) -> Expr | None:
        return ExprMatcher.parse_term(self.__lex)

    def parse_expr(self) -> Expr | None:
        return ExprMatcher.parse(self.__lex)
