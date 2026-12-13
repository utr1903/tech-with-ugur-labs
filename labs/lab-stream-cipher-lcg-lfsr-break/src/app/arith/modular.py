"""Lecture step: the integer arithmetic behind breaking the LCG.

Euclid's algorithm, modular inverses and linear congruences are what
let Eve solve rho_{i+1} = (alpha * rho_i + beta) mod mu for the secret
alpha and beta from a few known outputs.
"""

from __future__ import annotations

from app.errors import CipherError


def egcd(a: int, b: int) -> tuple[int, int, int]:
    """Returns (g, s, t) with s*a + t*b = g = gcd(a, b) and g >= 0."""
    # Invariant of every round: old_r = old_s*a + old_t*b and
    # r = s*a + t*b; the remainders shrink until r is zero.
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        q = old_r // r
        # (old_r, r) = (r, old_r - q*r), and the same for the cofactors.
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    # gcd is defined as non-negative; flip all three signs together.
    if old_r < 0:
        return -old_r, -old_s, -old_t
    return old_r, old_s, old_t


def inverse(a: int, modulus: int) -> int:
    """Returns x in [0, modulus) with a*x = 1 (mod modulus)."""
    # Modulo 1 everything is 0, so there is no meaningful inverse.
    if modulus < 2:
        raise CipherError(f"the modulus must be at least 2, not {modulus}")
    # s*a + t*modulus = g, so when g = 1: s*a = 1 (mod modulus).
    g, s, _ = egcd(a % modulus, modulus)
    if g != 1:
        raise CipherError(f"{a} has no inverse modulo {modulus}: gcd is {g}")
    return s % modulus


def solve_congruence(a: int, b: int, modulus: int) -> tuple[int, int] | None:
    """Solves a*x = b (mod modulus).

    Returns (x0, step) with 0 <= x0 < step = modulus // gcd(a, modulus):
    the solutions are exactly x0 + j*step. Returns None if there is none.
    """
    if modulus < 1:
        raise CipherError(f"the modulus must be at least 1, not {modulus}")
    # g = gcd(a, modulus) divides a*x - k*modulus, so it must divide b.
    g = egcd(a % modulus, modulus)[0]
    if b % g != 0:
        return None
    # Divide everything by g: (a/g)*x = (b/g) (mod modulus/g), and now
    # a/g is invertible modulo the smaller modulus.
    step = modulus // g
    if step == 1:
        return 0, 1
    x0 = ((b // g) * inverse(a // g, step)) % step
    return x0, step


def euler_phi(a: int) -> int:
    """Counts the numbers in 1..a that share no factor with a (trial division)."""
    if a < 1:
        raise CipherError(f"phi is defined for a >= 1, not {a}")
    # phi(a) = a * product over primes p | a of (1 - 1/p).
    result = a
    rest = a
    p = 2
    while p * p <= rest:
        if rest % p == 0:
            # Remove the prime completely, then apply (1 - 1/p) exactly.
            while rest % p == 0:
                rest //= p
            result -= result // p
        p += 1
    # What is left over is one prime larger than the square root.
    if rest > 1:
        result -= result // rest
    return result
