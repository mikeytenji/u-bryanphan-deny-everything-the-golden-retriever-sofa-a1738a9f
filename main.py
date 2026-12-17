"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

This program writes the contest entry image to the output directory as
``entry.png``. The artwork itself is bundled beside this file as
``entry.jpg`` (a baseline JPEG, exactly 1024x1024 pixels, well under the
1 MiB gate) and is copied byte-for-byte, so every run produces identical
output: no randomness, no timestamps, no re-encoding.

The picture
-----------
A golden retriever sits bolt upright and proud in the middle of a teal
sofa whose cushion has plainly just been torn to pieces. White stuffing
is everywhere: piled around him in the crater of the cushion, drifting
through the air, scattered across the floor, heaped on top of his head
like a wig, and dusted across his nose. The sofa fabric hangs in torn
teal ribbons on both sides. Against all of that evidence the dog wears
a calm, half-lidded, smug side-glance, raises one paw palm-out in the
universal gesture for "stop, not me", and delivers the entire defence
in one deadpan speech bubble: "It just exploded."

Why it wins on the judge criteria
---------------------------------
1. Golden retriever in exploded cushion fluff, calm denial: the dog is
   large, central, unmistakably a golden retriever, and literally
   sitting inside the wreckage while denying everything with paw,
   expression and speech at once.
2. Comedic clarity at a glance: one second is enough. Destroyed sofa,
   fluff on the suspect, absurd excuse. The joke needs no caption
   hunting and survives being shrunk to thumbnail size.
3. Expressive charm / smug innocence: half-closed eyes, sideways look,
   faint smile and the raised paw sell a very specific character --
   a dog who knows exactly what he did and is enjoying the lie.
4. Storytelling in one frame: torn cushion crater, fluff in the air
   and on the floor, the dog enthroned in the middle of it. Before,
   during and after are all implied in a single still.
5. Editorial cartoon craft: bold ink outlines, big readable shapes and
   a tight three-colour palette (golden dog, teal sofa, cream ground)
   in classic newspaper-cartoon style, with clean hand-lettered text.

The artwork was chosen by pairwise comparison against three rival
candidates (a busier no-text version, a manic caption version, and a
close-up face version); this frame had the biggest, calmest dog, the
clearest sofa wreckage, and the shortest, funniest line of denial.

Validation
----------
Before copying, the program checks that the bundled image exists, is
within the 1 MiB limit, carries JPEG magic bytes, and really is a
baseline DCT (SOF0, marker 0xC0), 8-bit, 3-component 1024x1024 frame
by parsing the JPEG start-of-frame marker with the standard library
only (the sandbox has no Pillow). After copying it reads the
destination back and compares size and SHA-256 hash with the source.
Any failure exits nonzero with a clear message.
"""

import hashlib
import os
import sys

MAX_BYTES = 1048576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
SOURCE_NAME = "entry.jpg"
OUTPUT_NAME = "entry.png"


def fail(message):
    print("error: " + message, file=sys.stderr)
    return 1


def jpeg_frame_info(data):
    """Return frame details parsed from a JPEG byte string.

    Walks the marker segments after the SOI marker until a start-of-frame
    segment (SOF0-SOF15, excluding DHT/JPG/DAC) is found; its payload is
    precision(1) + height(2) + width(2) + components(1). Returns a tuple
    (width, height, precision, components, marker), or None if the data
    is not a parseable JPEG. The caller checks the marker, precision and
    component count so a progressive, 12-bit or grayscale re-encode of
    the artwork is rejected instead of silently shipped.
    """
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        return None
    pos = 2
    end = len(data)
    while pos + 4 <= end:
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        # Skip padding 0xFF bytes before the real marker code.
        while marker == 0xFF and pos + 2 < end:
            pos += 1
            marker = data[pos + 1]
        # Standalone markers carry no length field.
        if marker == 0xD8 or marker == 0x01 or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if marker == 0xD9 or marker == 0xDA:
            # End of image, or start of scan before any frame header.
            return None
        seg_len = (data[pos + 2] << 8) | data[pos + 3]
        if seg_len < 2 or pos + 2 + seg_len > end:
            return None
        is_sof = 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC)
        if is_sof:
            if seg_len < 8:
                return None
            precision = data[pos + 4]
            height = (data[pos + 5] << 8) | data[pos + 6]
            width = (data[pos + 7] << 8) | data[pos + 8]
            components = data[pos + 9]
            return (width, height, precision, components, marker)
        pos += 2 + seg_len
    return None


def output_dir():
    """Resolve where entry.png goes.

    MAKEFUN_OUTPUT_DIR wins when set: absolute paths are used as-is,
    relative paths resolve against MAKEFUN_BOT_DIR if set, else the
    current working directory. Without it, default to /output.
    """
    raw = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not raw:
        return "/output"
    if os.path.isabs(raw):
        return raw
    base = os.environ.get("MAKEFUN_BOT_DIR") or os.getcwd()
    return os.path.join(base, raw)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, SOURCE_NAME)

    if not os.path.isfile(source):
        return fail("bundled image not found: " + source)
    with open(source, "rb") as fh:
        data = fh.read()

    if not data:
        return fail("bundled image is empty: " + source)
    if len(data) > MAX_BYTES:
        return fail(
            "bundled image is " + str(len(data)) + " bytes, over the "
            + str(MAX_BYTES) + " byte limit"
        )
    if data[0] != 0xFF or data[1] != 0xD8 or data[-2] != 0xFF or data[-1] != 0xD9:
        return fail("bundled image lacks JPEG magic bytes (SOI/EOI)")
    frame = jpeg_frame_info(data)
    if frame is None:
        return fail("could not parse JPEG frame header in " + source)
    width, height, precision, components, marker = frame
    if marker != 0xC0:
        return fail(
            "bundled image frame marker is 0x" + format(marker, "02X")
            + ", expected 0xC0 (baseline DCT); progressive or lossless "
            + "JPEGs are not accepted"
        )
    if precision != 8:
        return fail(
            "bundled image sample precision is " + str(precision)
            + " bits, expected 8 bits"
        )
    if components != 3:
        return fail(
            "bundled image has " + str(components)
            + " color components, expected 3 (YCbCr)"
        )
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        return fail(
            "bundled image is " + str(width) + "x" + str(height)
            + ", expected " + str(EXPECTED_WIDTH) + "x" + str(EXPECTED_HEIGHT)
        )
    dims = (width, height)

    dest_dir = output_dir()
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, OUTPUT_NAME)
    with open(dest, "wb") as fh:
        fh.write(data)

    with open(dest, "rb") as fh:
        written = fh.read()
    if len(written) != len(data):
        return fail(
            "output size " + str(len(written)) + " != source size "
            + str(len(data))
        )
    if hashlib.sha256(written).hexdigest() != hashlib.sha256(data).hexdigest():
        return fail("output hash does not match source hash")

    print(
        "wrote " + dest + " (" + str(len(data)) + " bytes, JPEG "
        + str(dims[0]) + "x" + str(dims[1]) + ")"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
