# Where the text comes from

`messages.txt` in this folder, and `sample-folder/letters.txt`, are the text
of *Pride and Prejudice* by Jane Austen, first published in 1813. The novel is
in the public domain.

The two files are consecutive stretches of the book, so no sentence appears in
both:

- `messages.txt` runs from part-way through the eighth chapter of the third
  volume to a paragraph near the end of the novel. Alice cuts the messages she
  encrypts from it and records what she sent in the key store; the verifier
  judges the breaks against that record, not against this file. Only alice
  and the test suite mount it. It never enters the container image and is
  never mounted into the attacker's container.
- `sample-folder/letters.txt` holds the tail, from that paragraph to the end
  of the novel. It is one of the files the vault seals into the disk image, so
  the image carries real English prose. Like `messages.txt`, it never enters
  the image the lab is built into and is never mounted into the attacker's
  container.

No other material is included.
