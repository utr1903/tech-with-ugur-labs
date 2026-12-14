"""The network of steps 1 to 3 and 6: the sessions the wire carries.

Each session is one run of messages under one generator: the LCG with
the public modulus, the LCG with a secret modulus, the LFSR, and the
control. The names are public; they travel in every hello.
"""

from __future__ import annotations

# The wire sessions, in lecture order; a hello naming anything else is refused.
SESSIONS = ("lcg", "lcg-secret", "lfsr", "control")
