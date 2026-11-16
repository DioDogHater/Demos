from __future__ import annotations

from abc import ABC, abstractmethod

from ast_nodes import *
from globals import *
from lexer import *

"""
This module takes care of pattern matching for parsing purposes.

Parsing rules:

"txt" -> match text
"txt1" "txt2" -> match text 1 and text2 (space not actually needed in code)

"txt1"|"txt2" -> Match either
(pattern1|pattern2 "test") -> Match all inside
NUMBER -> Match from pre-defined pattern
EXPR -> Match from parser function, returns the parsed result
?"txt" -> Optionally match
*"txt" -> Match as many times as possible
+"txt" -> Match at least 1 time
+5"txt" -> Match at least 5 times
5"txt" -> Match 5 times
,"txt" -> Match as many times as possible, separated by comma
,+"txt" -> Match at least 1 time, next separated by comma
,n"txt" -> Match n times, separated by comma
:"txt" -> Save match in current bin
;"txt" -> Save match in last bin
.INT -> Match type of token
"""

type MatchSlice = list[Token | Expr | ASTNode]

class Match:
    def __init__(self) -> None:
        self.__bins : list[list[MatchSlice]] = []

    def add_slice(self, i : int, slice : MatchSlice) -> None:
        self.__bins[i].append([t for t in slice if not isinstance(t, VirtualToken)])

    def bin(self, i : int) -> list[MatchSlice]:
        return self.__bins[i]

    def pop(self, i : int) -> MatchSlice:
        return self.__bins[i].pop(0)

class PatternCompiler:
    def __init__(self, pattern : str) -> None:
        self.__pattern : str = pattern

    def compile(self) -> BasicPattern:
        pass

class Pattern(ABC):
    expr_patterns : list[ExprPattern]
    stmt_patterns : list[StmtPattern]

    def __init__(self, pattern : str) -> None:
        if not Pattern.expr_patterns:
            Pattern.expr_patterns = []
            Pattern.stmt_patterns = []
        self.__pattern : str = pattern

    @property
    def pattern(self) -> str:
        return self.__pattern

    def match(self, lexer : Lexer) -> Match | None:
        pass

    @abstractmethod
    def parse(self, lexer : Lexer) -> Any | None:
        pass

class ExprPattern(Pattern):
    def __init__(self, pattern : str) -> None:
        pass

class StmtPattern(Pattern):
    def __init__(self, pattern : str) -> None:
        pass

class BasicPattern(ABC):
    @abstractmethod
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        pass

class ValuePattern(BasicPattern):
    def __init__(self, value : str) -> None:
        self.__value : str = value

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        v = lexer.consume(value=self.__value)
        return [v] if v else None

class AndPattern(BasicPattern):
    def __init__(self, all : list[BasicPattern]) -> None:
        self.__all : list[BasicPattern] = all

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        i = lexer.cursor
        tks : MatchSlice = []
        for pat in self.__all:
            if match := pat.match(lexer, m):
                tks.extend(match)
            else:
                lexer.rewind(i)
                return None
        return tks

class OrPattern(BasicPattern):
    def __init__(self, all : list[BasicPattern]) -> None:
        self.__all : list[BasicPattern] = all

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        i = lexer.cursor
        tks : list[MatchSlice] = []
        for pat in self.__all:
            if match := pat.match(lexer, m):
                tks.append(match)
                lexer.rewind(i)
        result = max(tks, key=lambda x: len(x))
        if result: lexer.consume(n=len(result))
        return result

class OptionalPattern(BasicPattern):
    def __init__(self, pattern : BasicPattern) -> None:
        self.__pattern : BasicPattern = pattern

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        if match := self.__pattern.match(lexer, m):
            return match
        return [VirtualToken("")]

class CallExprPattern(BasicPattern):
    pass
    # @override
    # def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
    #     for pat in Pattern.expr_patterns:
    #         if pat.parse(lexer):
    #
