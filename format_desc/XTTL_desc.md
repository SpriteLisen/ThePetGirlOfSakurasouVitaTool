## GXTTL format

### The GXTTL (.gxttl) format consists of:

|  File layout   |
|:--------------:|
|  GXTTL Header  |
|   GXT Tile 1   |
|   GXT Tile 2   |
|   GXT Tile 3   |
|      ...       |

-------------------------

### For a single texture group:

#### GXTTL header:

| Offset (h) | Size (h)  |  Example (h)   | Value (conversion) |                 Notes                  |
|:----------:|:---------:|:--------------:|:------------------:|:--------------------------------------:|
|    0x00    |   0x04    |  58 54 54 4C   |     "XTTL"         |                 Magic                  |
|    0x04    | 0x04 | 21 E1 F0 00 |   2220528 bytes    |         GXTTL file total bytes         |
|    0x08    | 0x04 | C0 03 00 00 |       960 px       |            Image width (px)            |
|    0x0C    | 0x04 | 20 02 00 00 |       544 px       |           Image height (px)            |
|    0x10    | 0x04 | 40 00 00 00 |        0x40        |   Per tile data offset, always 0x40    |
|    0x14    | 0x04 | 40 00 00 00 |        0x40        | Per tile header byte size, always 0x40 |
|    0x18    | 0x04 | 0F 00 00 00 |       15 px        |            Tile width (px)             |
|    0x1C    | 0x04 | 09 00 00 00 |        9 px        |            Tile height (px)            |
|    0x20    | 0x04 | 30 00 00 00 |        0x30        |         Unknown, always 0x30?          |
|    0x24    | 0x04 | 40 40 00 00 |    16448 bytes     |        Per tile GXT data bytes         |
|    0x28    | 0x04 | 00 00 00 00 |        0x00        |         Unknown, always 0x00?          |
|    0x2C    | 0x04 | 00 00 00 00 |        0x00        |         Unknown, always 0x00?          |



#### [GXT format desc](https://www.psdevwiki.com/vita/index.php?title=GXT)