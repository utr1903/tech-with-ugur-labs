# Cryptography from zero, part 3: stream ciphers from an LCG and an LFSR, rebuilt from known bytes

This is part 3 of "Cryptography from zero", a nine-part series that builds
modern cryptography up one idea at a time. [Part 2](../lab-xor-one-time-pad-break/)
showed that the one-time pad is perfectly secret but needs a key as long as
everything it protects. This lab replaces that key with a short one that a
generator stretches into a keystream, first a linear congruential generator and
then a linear feedback shift register, and shows how a few known bytes of
plaintext let an attacker rebuild either generator and read everything else.
