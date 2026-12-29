# C36 / Round 60: sealed plant images

Each image is the text block of one LP2 page with five glyphs replaced by other runes. A blind reader passes the
Round 60 plant check by writing the replacement rune at four or more of the five positions.

| image | for | image SHA-256 | sealed key SHA-256 |
|---|---|---|---|
| `plant-A.jpg` | branchjosh-arch, T1 pages 20-24 | `1804d541f7c44da733da53f5e442bae27966c190e62f2f1d51be4243a958de3d` | `2f06c4df747abd3f71f13f3467641b663ad9dd756f2817b01c852206d3c9dd23` |
| `plant-B.jpg` | hhall15, T1 pages 14-18 | `3cf9bf02cd88104dd3d641b5186f3c0f0f0f443e94d16d3af0c1f6271cd69569` | `828bd67754ed187fdad8d03e60fa9818233bd635ac941787de669d80b4e3e5f8` |

1. Read the whole image with the same protocol as the real pages. Do not look for the source page or compare against it.
2. Post the SHA-256 of each reader's file on [#90](https://github.com/Dukotah/cicada3301/issues/90).
3. The key is then posted there and can be checked against the hash above. It holds a random nonce, so it cannot be
   guessed from the hash.
