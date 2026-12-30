from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from .ast_nodes import *
from .globals import *
from .lexer import *

"""
This module takes care of pattern matching for parsing purposes.

Parsing rules:

'txt' -> Match text
.INT. -> Match type of token
'txt1' 'txt2' -> Match text 1 and text2 (space not actually needed in code)

'txt1'|'txt2' -> Match either
(pattern1|pattern2 'test') -> Match all inside
$PATTERN$ -> Match from pre-defined pattern
$EXPR$ -> Match from parser function, returns the parsed result
?'txt' -> Optionally match
*'txt' -> Match as many times as possible
*n'txt' -> Match n times exactly
+'txt' -> Match at least 1 time
+n'txt' -> Match at least n times
,0'txt' -> Match as many times as possible, separated by comma
,'txt' -> Match at least 1 time, next separated by comma
,n'txt' -> Match at least n times, separated by comma
,n,'txt' -> Match n times, separated by comma
:'txt' -> Save match in current bin
:n'txt' -> Save match in bin n
"""

type MatchSlice = list[Token | Expr | ASTNode]

class Match:
    """Holds a pattern match's values. Values are stored in bins where multiple MatchSlices can be stored in succession."""

    def __init__(self) -> None:
        self.__bins : list[list[MatchSlice]] = []

    def __clean_slices(self, slice : MatchSlice) -> list[MatchSlice]:
        slices : list[MatchSlice] = [[]]
        for t in slice:
            if isinstance(t, VirtualToken): slices.append([])
            else: slices[-1].append(t)
        return slices

    def add_bin(self, slice : MatchSlice) -> int:
        self.__bins.append(self.__clean_slices(slice))
        return len(self.__bins) - 1

    def add_slice(self, i : int, slice : MatchSlice) -> None:
        if len(self.__bins) <= i: self.__bins.extend([[] for _ in range(i - len(self.__bins) + 1)])
        self.__bins[i].extend(self.__clean_slices(slice))

    @property
    def bins(self) -> int:
        return len(self.__bins)

    def bin(self, i : int) -> list[MatchSlice]:
        return self.__bins[i]

    def pop(self, i : int) -> MatchSlice:
        return self.__bins[i].pop(0)

    def __repr__(self) -> str:
        return f"Match{{{",\n".join([str(b) for b in self.__bins])}}}"

class BasicPattern(ABC):
    """Consists of the building block used to create complex pattern structures."""

    @abstractmethod
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        """Returns all matched tokens, expressions or statements or None if nothing was matched."""

class ValuePattern(BasicPattern):
    """Matches for a specific value or range of values."""

    def __init__(self, value : str | tuple[str, ...]) -> None:
        self.__value : str | tuple[str, ...] = value

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        v = lexer.consume(value=self.__value)
        return [v] if v else None

    def __repr__(self) -> str:
        return f"Value('{self.__value if isinstance(self.__value, str) else " | ".join([v for v in self.__value])}')"

class TypePattern(BasicPattern):
    """Matches for a specific token type or range of token types."""

    def __init__(self, type : TkType | tuple[TkType,...]) -> None:
        self.__type : TkType | tuple[TkType,...] = type

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        t = lexer.consume(type=self.__type)
        return [t] if t else None

    def __repr__(self) -> str:
        return f"Type({self.__type.name if isinstance(self.__type, TkType) else " | ".join([t.name for t in self.__type])})"

class AndPattern(BasicPattern):
    """Matches for a set of consecutive patterns."""

    def __init__(self, all : list[BasicPattern]) -> None:
        self.__all : list[BasicPattern] = all

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        i = lexer.cursor
        tks : MatchSlice = []
        for pat in self.__all:
            if (match := pat.match(lexer, m)) is not None:
                tks.extend(match)
            else:
                lexer.rewind(i)
                return None
        return tks

    def __repr__(self) -> str:
        return f"And({", ".join([str(p) for p in self.__all])})"

class OrPattern(BasicPattern):
    """Matches for any of a set of patterns possible. Keeps the longest match."""

    def __init__(self, all : list[BasicPattern]) -> None:
        self.__all : list[BasicPattern] = all

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        i = lexer.cursor
        tks : list[MatchSlice] = []
        for pat in self.__all:
            if (match := pat.match(lexer, m)) is not None:
                tks.append(match)
                lexer.rewind(i)
        result = max(tks, key=lambda x: len(x))
        if result: lexer.consume(n=len(result))
        return result

    def __repr__(self) -> str:
        return f"Or({", ".join([str(p) for p in self.__all])})"

class OptionalPattern(BasicPattern):
    """Matches for a pattern that can be absent."""

    def __init__(self, pattern : BasicPattern) -> None:
        self.__pattern : BasicPattern = pattern

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        if (match := self.__pattern.match(lexer, m)) is not None:
            return match
        return []

    def __repr__(self) -> str:
        return f"Optional({self.__pattern})"

class RepeatPattern(BasicPattern):
    """Matches for a repeated pattern."""

    def __init__(self, pattern : BasicPattern, min : int, max : bool = False) -> None:
        """Builds the RepeatPattern.

        Args:
            pattern (BasicPattern) : The repeated pattern.
            min (int) : The minimum number of repeats needed.
            max (bool) : If True, min becomes the exact number of repeats needed."""
        self.__pattern : BasicPattern = pattern
        self.__min : int = min
        self.__max : bool = max

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        i_init : int = lexer.cursor
        i : int = i_init
        slice : MatchSlice = []
        n : int = 0
        while (n < self.__min or (n >= self.__min and not self.__max)) and (match := self.__pattern.match(lexer, m)) is not None:
            if slice: slice.append(VirtualToken(""))
            slice.extend(match)
            n += 1
            i = lexer.cursor
        if n < self.__min or (n > self.__min and self.__max):
            lexer.rewind(i_init)
            return None
        lexer.rewind(i)
        return slice

    def __repr__(self) -> str:
        return f"Repeat({self.__pattern})"

class ArgPattern(BasicPattern):
    """Matches for a repeated pattern separated by commas."""

    def __init__(self, pattern : BasicPattern, min : int, max : bool = False) -> None:
        """Builds the ArgPattern.
        Args:
            pattern (BasicPattern) : The repeated pattern.
            min (int) : The minimum amount of repeats needed.
            max (bool) : If True, min becomes the exact number of repeats needed."""
        self.__pattern : BasicPattern = pattern
        self.__min : int = min
        self.__max : bool = max

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        i_init : int = lexer.cursor
        i : int = i_init
        slice : MatchSlice = []
        n : int = 0
        while (n < self.__min or (n >= self.__min and not self.__max)) and (n == 0 or lexer.consume(value=",")) and (match := self.__pattern.match(lexer, m)) is not None:
            if slice: slice.append(VirtualToken(""))
            slice.extend(match)
            n += 1
            i = lexer.cursor
        if n < self.__min or (n > self.__min and self.__max):
            lexer.rewind(i_init)
            return None
        lexer.rewind(i)
        return slice

    def __repr__(self) -> str:
        return f"Arg({self.__pattern})"

class SavePattern(BasicPattern):
    """Saves the underlying BasicPattern's match into a bin."""

    def __init__(self, pattern : BasicPattern, n : int = -1):
        self.__pattern : BasicPattern = pattern
        self.__n : int = n

    @override
    def match(self, lexer: Lexer, m: Match) -> MatchSlice | None:
        match = self.__pattern.match(lexer, m)
        if match is not None:
            if self.__n == -1:
                m.add_bin(match)
            else:
                m.add_slice(self.__n, match)
        return match

    def __repr__(self) -> str:
        return f"Save({self.__pattern})"

from .parser import ExprMatcher

class ExprPattern(BasicPattern):
    """Uses the expression matcher to get a fully parsed Expr AST node."""

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        match = ExprMatcher.parse(lexer)
        return [match] if match else None

class TermExprPattern(BasicPattern):
    """Uses the expression matcher to get a fully parsed term Expr AST node. (A term expression is a single unary value)"""

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        match = ExprMatcher.parse_term(lexer)
        return [match] if match else None

class StmtPattern(BasicPattern):
    """Uses the statement matcher to get fully parsed statement ASTNode."""

    @override
    def match(self, lexer : Lexer, m : Match) -> MatchSlice | None:
        pass

class PatternCompiler:
    """A class with the sole task of compiling pattern code in BasicPatterns."""

    def __init__(self, pattern : str) -> None:
        """Builds a PatternCompiler that will compile the provided pattern."""
        self.__original : str = pattern
        self.__pattern : str = pattern

    def pop(self) -> str:
        c = self.__pattern[0]
        self.__pattern = self.__pattern[1:]
        return c

    def peek(self) -> str:
        return self.__pattern[0] if len(self.__pattern) > 0 else ""

    @property
    def ended(self) -> bool:
        return len(self.__pattern) == 0

    def parse_value(self) -> ValuePattern:
        self.pop()
        value, _, rest = self.__pattern.partition("'")
        self.__pattern = rest
        return ValuePattern(value)

    def parse_type(self) -> TypePattern:
        self.pop()
        type, _, rest = self.__pattern.partition(".")
        self.__pattern = rest
        if not (type in TkType.__members__): raise KeyError(f"Type \"{type}\" does not exist in TkType{{{",".join([n for n in TkType.__members__])}}}.\nFrom \"{self.__original}\"")
        return TypePattern(TkType[type])

    def parse_parentheses(self) -> BasicPattern:
        self.pop()
        p = self.parse()
        if p is None: raise ValueError(f"Expected pattern inside parentheses at \"{self.__pattern}\".\nFrom: \"{self.__original}\"")
        if self.pop() != ")": raise ValueError(f"In pattern compilation, missing closing parentheses at \"{self.__pattern}\".\nFrom: \"{self.__original}\"")
        return p

    def parse_and(self, initial : BasicPattern) -> BasicPattern:
        pats : list[BasicPattern] = [initial]
        while self.peek() == " ":
            self.pop()
            p = self.parse_term()
            if p is None: break
            pats.append(p)
        if len(pats) == 1:
            return pats[0]
        return AndPattern(pats)

    def parse_or(self, initial : BasicPattern) -> BasicPattern:
        pats : list[BasicPattern] = [initial]
        while self.peek() == "|":
            self.pop()
            p = self.parse_term()
            if p is None: break
            pats.append(p)
        if len(pats) == 1:
            return pats[0]
        return OrPattern(pats)

    def parse_save(self) -> BasicPattern:
        self.pop()
        n : int = -1
        if self.peek().isdecimal():
            n = int(self.pop())
        p = self.parse_term()
        if p is None: raise ValueError(f"Expected pattern in save :\"{self.__pattern}\".\nFrom \"{self.__original}\"")
        return SavePattern(p, n)

    def parse_optional(self) -> BasicPattern:
        self.pop()
        p = self.parse_term()
        if p is None: raise ValueError(f"Expected pattern in optional ?\"{self.__pattern}\".\nFrom \"{self.__original}\"")
        return OptionalPattern(p)

    def parse_repeat(self) -> BasicPattern:
        max : bool = False
        min : int = 0 if self.pop() == "*" else 1
        if self.peek().isdecimal():
            if min == 0: max = True
            min = int(self.pop())
        p = self.parse_term()
        if p is None: raise ValueError(f"Expected pattern in repeat *()\"{self.__pattern}\".\nFrom \"{self.__original}\"")
        return RepeatPattern(p, min, max)

    def parse_arg(self) -> BasicPattern:
        max : bool = False
        min : int = 1
        self.pop()
        if self.peek().isdecimal():
            min = int(self.pop())
            if self.peek() == ",":
                max = True
                self.pop()
        p = self.parse_term()
        if p is None: raise ValueError(f"Expected pattern in argument ,(,)\"{self.__pattern}\".\nFrom \"{self.__original}\"")
        return ArgPattern(p, min, max)

    def parse_term(self) -> BasicPattern | None:
        if self.ended: return None

        p : BasicPattern | None = None
        if self.peek() == "'":
            p = self.parse_value()
        elif self.peek() == ".":
            p = self.parse_type()
        elif self.peek() == "(":
            p = self.parse_parentheses()
        elif self.peek() == ":":
            p = self.parse_save()
        elif self.peek() == "?":
            p = self.parse_optional()
        elif self.peek() in ("*", "+"):
            p = self.parse_repeat()
        elif self.peek() == ",":
            p = self.parse_arg()

        return p

    def parse(self) -> BasicPattern | None:
        p = self.parse_term()
        if p is None or self.ended:
            return p

        if self.peek() == " ":
            return self.parse_and(p)
        elif self.peek() == "|":
            return self.parse_or(p)

        return p

    def compile(self) -> BasicPattern:
        """Compiles the pattern it was given into a BasicPattern structure, or fails."""
        p = self.parse()
        if p is None: raise ValueError(f"Failed to compile pattern \"{self.__original}\"")
        return p

class Pattern:
    """General pattern to check if tokens match."""

    predef_patterns : ClassVar[dict[str, BasicPattern]] = {
        "EXPR" : ExprPattern(),
        "TERM" : TermExprPattern(),
        "STMT" : StmtPattern()
    }
    """Predefined basic patterns used as macros in pattern writing."""

    def __init__(self, pattern : str) -> None:
        """Compiles the pattern into a BasicPattern structure in the background.

        Args:
            pattern (str) : The 'code' compiled into BasicPatterns."""
        self.__pattern : str = pattern
        self.__compiled : BasicPattern = PatternCompiler(pattern).compile()

    @property
    def pattern(self) -> str:
        """The original pattern code."""
        return self.__pattern

    def match(self, lexer : Lexer) -> Match | None:
        """Match following tokens against compiled pattern."""
        m : Match = Match()
        result = self.__compiled.match(lexer, m)
        if result is None: return None
        return m

    def __repr__(self) -> str:
        return f"{self.__pattern} => {self.__compiled}"
