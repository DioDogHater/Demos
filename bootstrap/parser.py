from __future__ import annotations

from .ast_nodes import *
from .lexer import *
from .parser_match import *

"""
This module will convert the stream of tokens provided by the lexer into an
ordered AST Node structure.
"""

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
