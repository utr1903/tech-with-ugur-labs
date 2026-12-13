# Where the text comes from

Both files in this folder, and `sample-folder/letters.txt`, are the text of
*Pride and Prejudice* by Jane Austen, first published in 1813. The novel is in
the public domain.

The text was split into three files at two points in the book, so that no
sentence appears in more than one:

- `statistics.txt` holds the first part, about four fifths of the novel, from
  the opening chapter to part-way through the eighth chapter of the third
  volume. It is the attacker's knowledge of English: the byte frequencies and
  the byte n-gram scores are learned from it. It is the only text copied into
  the container image.
- `messages.txt` holds the next part, from that point to a paragraph near the
  end of the novel. Alice cuts the messages she encrypts from it, and the
  verifier reads it to judge the breaks. It never enters the image and is never
  mounted into the attacker's container, so Eve's statistics come from text
  she is never asked to decrypt.
- `sample-folder/letters.txt` holds the tail, from that paragraph to the end
  of the novel. It is one of the files the vault seals into the disk image, so
  the image carries real English prose. Like `messages.txt`, it never enters
  the image the lab is built into and is never mounted into the attacker's
  container.

No other material is included.
