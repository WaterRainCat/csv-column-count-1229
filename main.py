"""CSV column count by the brief's scanner.

For each input line (lines end at LF only), count the fields: a
double-quote toggles the in-quotes flag wherever it stands, except
that a double-quote immediately followed by another double-quote
while inside quotes consumes both as one literal quote and leaves
the flag on.  A comma while the flag is off ends the current field.
Only U+002C and U+0022 mean anything, so the work is done on raw
bytes: in valid UTF-8 those two characters are the single bytes
0x2C and 0x22 and no other character contains either byte, so a
byte-order mark, NULs, other scripts' commas and quotation marks
and every separator character pass through without effect.

A quoted stretch, as the scanner walks it, is an opening quote,
then any run of non-quote bytes and doubled quotes, then either a
closing quote or the end of the line (a quote never closed keeps
the flag on to the end of its line).  Removing every such stretch
from a line therefore leaves exactly the commas that stand outside
quotes, and the field count is one more than their number.  The
regular expression below matches one stretch; its pieces are runs
of non-quote bytes, so it scans a line in one pass in C and never
backtracks over more than a doubled quote at a stretch's end.
Lines with no comma have one field, and lines with no quote have
one field more than their commas; both are settled with C-level
byte searches before the expression is needed.
"""

import os
import re

# One quoted stretch: opening quote, non-quote bytes and doubled
# quotes inside, then a closing quote or the end of the line.
_QUOTED = re.compile(rb'"[^"]*(?:""[^"]*)*(?:"|$)')

_COMMA = b","
_QUOTE = b'"'

# Field counts as ready-made output lines, for the counts that
# short lines produce again and again.
_SMALL = [str(i).encode("ascii") for i in range(1024)]


def count_fields(line):
    """Field count of one line (without its LF) by the scanner."""
    if _COMMA not in line:
        return 1
    if _QUOTE not in line:
        return line.count(_COMMA) + 1
    outside = _QUOTED.sub(b"", line)
    return outside.count(_COMMA) + 1


def solve(data):
    """Answer bytes for a whole input file's bytes.

    Lines end at LF and nowhere else.  Every line ends with an LF,
    the last one too, so splitting on LF leaves one empty piece
    after the final LF that is not a line; an empty last line ends
    the file in two LFs and survives as an empty piece before it.
    """
    if not data:
        return b""
    lines = data.split(b"\n")
    if lines[-1] == b"":
        # The piece after the trailing LF is not a line.  (A file
        # not ending in LF keeps its last piece as a line.)
        lines.pop()
    small = _SMALL
    comma = _COMMA
    quote = _QUOTE
    quoted_sub = _QUOTED.sub
    out = []
    append = out.append
    for line in lines:
        # The two C-level searches settle most lines; only a line
        # holding both a comma and a quote needs the scanner.
        if comma not in line:
            append(small[1])
        elif quote not in line:
            count = line.count(comma) + 1
            if count < 1024:
                append(small[count])
            else:
                append(str(count).encode("ascii"))
        else:
            # Comma and quote are both known present here, so go
            # straight to removing the quoted stretches instead of
            # repeating count_fields' two searches on every such
            # line (the 500,000-line file is mostly these).
            count = quoted_sub(b"", line).count(comma) + 1
            if count < 1024:
                append(small[count])
            else:
                append(str(count).encode("ascii"))
    return b"\n".join(out) + b"\n"


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in sorted(os.listdir(input_dir)):
        # The input is the only file in the directory; requiring a
        # regular file keeps a stray directory named *.in from
        # being picked over it.
        if entry.endswith(".in") and os.path.isfile(
            os.path.join(input_dir, entry)
        ):
            name = entry
            break
    if name is None:
        raise FileNotFoundError("no .in file in %r" % (input_dir,))
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read()
    answer = solve(data)
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, name[:-3] + ".out"), "wb") as handle:
        handle.write(answer)


if __name__ == "__main__":
    main()
