"""Lecture step: polynomials over F_2, the arithmetic of the LFSR.

A polynomial is a Python int whose bit j is the coefficient of X^j.
Adding two polynomials is XOR; multiplying shifts and XORs.
"""

from __future__ import annotations

from app.errors import CipherError


def degree(p: int) -> int:
    """Returns the degree of p, and -1 for the zero polynomial."""
    # The highest set bit is the highest power of X present.
    return p.bit_length() - 1


def poly_mod(p: int, modulus: int) -> int:
    """Returns the remainder of p divided by `modulus` over F_2."""
    if modulus == 0:
        raise CipherError("cannot divide a polynomial by zero")
    d = degree(modulus)
    # Cancel the leading term of p with a shifted copy of the modulus
    # until p is shorter than the modulus.
    while degree(p) >= d:
        p ^= modulus << (degree(p) - d)
    return p


def poly_mulmod(p: int, q: int, modulus: int) -> int:
    """Returns p * q mod `modulus` over F_2."""
    p = poly_mod(p, modulus)
    result = 0
    # Schoolbook product: for every set bit j of q add X^j * p, reducing
    # as we go so the numbers never grow past the modulus.
    while q:
        if q & 1:
            result ^= p
        q >>= 1
        p = poly_mod(p << 1, modulus)
    return result


def poly_gcd(p: int, q: int) -> int:
    """Returns the greatest common divisor of p and q over F_2."""
    # Euclid: gcd(p, q) = gcd(q, p mod q) until the remainder is zero.
    while q:
        p, q = q, poly_mod(p, q)
    return p


def _prime_factors(n: int) -> list[int]:
    """Returns the distinct primes dividing n."""
    primes: list[int] = []
    p = 2
    while p * p <= n:
        if n % p == 0:
            primes.append(p)
            while n % p == 0:
                n //= p
        p += 1
    if n > 1:
        primes.append(n)
    return primes


def _x_power_2k_mod(k: int, p: int) -> int:
    """Returns X^(2^k) mod p by squaring X, k times."""
    x = poly_mod(0b10, p)
    for _ in range(k):
        x = poly_mulmod(x, x, p)
    return x


def is_irreducible(p: int) -> bool:
    """Rabin's test: True if p of degree n >= 1 has no proper factor over F_2.

    p is irreducible exactly when X^(2^n) = X (mod p) and, for every
    prime q dividing n, gcd(X^(2^(n/q)) - X, p) = 1.
    """
    n = degree(p)
    if n < 1:
        raise CipherError("irreducibility needs a polynomial of degree 1 or more")
    # Condition one: X^(2^n) = X (mod p); subtracting is XOR.
    if _x_power_2k_mod(n, p) != poly_mod(0b10, p):
        return False
    # Condition two: no factor of degree dividing n / q for a prime q.
    for q in _prime_factors(n):
        h = _x_power_2k_mod(n // q, p) ^ 0b10
        if degree(poly_gcd(p, h)) > 0:
            return False
    return True
