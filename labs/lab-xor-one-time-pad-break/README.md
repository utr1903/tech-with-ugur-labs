# Cryptography from zero, part 2: the one-time pad, proved and broken

In this lab I build an XOR one-time pad and show by exact counting why a pad
used once leaks nothing about the message. Then I break it twice, when the
pad is restarted for a second message and when a short key is cycled, on a
tapped network and an encrypted disk image, all in containers on your own
machine.

```sh
make up      # build the lab image and start bob and the wire
make test    # run the quality gate
make clean   # stop the lab and delete its volumes, output and images
```
