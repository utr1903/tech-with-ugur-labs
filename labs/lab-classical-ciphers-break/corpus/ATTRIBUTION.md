# Where the text comes from

Both files in this folder are the text of *Pride and Prejudice* by Jane Austen,
first published in 1813. The novel is in the public domain.

The text was split into two files at one point in the book, so that no
sentence appears in both:

- `statistics.txt` holds the first part, about four fifths of the novel, from
  the opening chapter to part-way through the eighth chapter of the third
  volume. It is the attacker's knowledge of English: the letter frequencies,
  the quadgram scores and the index of coincidence are learned from it. It is
  the only text copied into the container image.
- `messages.txt` holds the rest, from that point to the end of the novel.
  Alice cuts the messages she encrypts from it, and the verifier reads it to
  judge the breaks. It never enters the image and is never mounted into the
  attacker's container, so Eve's statistics come from text she is never asked
  to decrypt.

No other material is included.
