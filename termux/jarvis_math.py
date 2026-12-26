"""Exact bounded arithmetic for stand-alone questions; no eval or shell."""
from fractions import Fraction
import re

# Explicit request, complete expression. An app name, unit, instruction,
# identifier, arbitrary code or multi-step request never enters the evaluator.
REQUEST = re.compile(r'^(?:reken (?:uit )?|bereken |wat is |hoeveel is )(.+?)(?: uit)?$')
TOKEN = re.compile(r'\d{1,100}(?:,\d{1,100})?|[()+*/-]')
SPOKEN = re.compile(r'\b(gedeeld door|vermenigvuldigd met|plus|min|keer|maal)\b')
OP = {'gedeeld door': '/', 'vermenigvuldigd met': '*', 'plus': '+',
      'min': '-', 'keer': '*', 'maal': '*'}
MAX_TOKENS = 64
MAX_BITS = 4096


class NotArithmetic(ValueError):
    pass


def tokenize(expr):
    expr = SPOKEN.sub(lambda m: OP[m[0]], expr).replace('×', '*').replace('÷', '/').replace('−', '-')
    tokens = []
    pos = 0
    while pos < len(expr):
        if expr[pos] == ' ':
            pos += 1
            continue
        token = TOKEN.match(expr, pos)
        if token is None or len(tokens) == MAX_TOKENS:
            raise NotArithmetic()
        value = token[0]
        if value[0].isdigit() and (not value.isascii() or
                (token.end() < len(expr) and expr[token.end()].isdigit())):
            raise NotArithmetic()
        tokens.append(value)
        pos = token.end()
    return tokens


def bounded(value):
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_BITS:
        raise NotArithmetic()
    return value


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0
        self.operations = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else ''

    def take(self):
        token = self.peek()
        if not token:
            raise NotArithmetic()
        self.i += 1
        return token

    def atom(self):
        token = self.take()
        if token in ('+', '-'):
            val = self.atom()
            return val if token == '+' else -val
        if token == '(':
            val = self.expression()
            if self.take() != ')':
                raise NotArithmetic()
            return val
        if not token[0].isdigit():
            raise NotArithmetic()
        return Fraction(token.replace(',', '.'))

    def product(self):
        val = self.atom()
        while self.peek() in ('*', '/'):
            op = self.take()
            rhs = self.atom()
            self.operations += 1
            val = bounded(val * rhs if op == '*' else val / rhs)
        return val

    def expression(self):
        val = self.product()
        while self.peek() in ('+', '-'):
            op = self.take()
            rhs = self.product()
            self.operations += 1
            val = bounded(val + rhs if op == '+' else val - rhs)
        return val


def format_exact(value):
    # A finite decimal is displayed with its exact digits. Otherwise return a
    # reduced fraction, never a float-rounded integer or fabricated precision.
    n, d = value.numerator, value.denominator
    if d == 1:
        return str(n)
    rest = d
    twos = fives = 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    places = max(twos, fives)
    if rest != 1 or places > 180:
        return f'{n}/{d}'
    sign = '-' if n < 0 else ''
    digits = str(abs(n) * 2 ** (places - twos) * 5 ** (places - fives)).zfill(places + 1)
    return sign + digits[:-places] + ',' + digits[-places:]


def answer(q):
    match = REQUEST.fullmatch(q)
    if not match:
        return None
    try:
        tokens = tokenize(match[1])
        parser = Parser(tokens)
        result = parser.expression()
        if parser.peek() or not parser.operations:
            return None
        text = format_exact(result)
        return 'De uitkomst is ' + text + '.' if len(text) <= 850 else None
    except ZeroDivisionError:
        # The parser may not have reached the end; leave the entire
        # request to the normal planner instead of claiming a partial result.
        return None
    except (NotArithmetic, ValueError):
        return None
