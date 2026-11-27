# Wu, Tsai (2003) - A steganographic method for images by pixel-value differencing (PVD)
# para sasiednich pikseli: roznica d -> przedzial [l, u] -> n = log2(u - l + 1) bitow
import numpy as np
from utils import int_to_bits, bits_to_int, bits_to_bytes, pixel_order, HEADER_BITS

NAME = "Wu & Tsai 2003 (PVD)"
WIDTHS = (8, 8, 16, 32, 64, 128)                              # szerokosci przedzialow (eksperyment 1)
WIDTHS_FINE = (2, 2, 4, 4, 4, 8, 8, 16, 16, 32, 32, 64, 64)    # drugi zestaw z artykulu


def f(g1, g2, m, d):
    # wzor (2): zmiana roznicy o m rozlozona po polowie na oba piksele
    floor_m = m // 2
    ceil_m = -((-m) // 2)
    odd = d % 2 == 1
    return np.where(odd, g1 - ceil_m, g1 - floor_m), np.where(odd, g2 + floor_m, g2 + ceil_m)


def zigzag_blocks(shape):
    # pary kolejnych pikseli, wiersze czytane zygzakiem (Fig. 2)
    h, w = shape
    idx = np.arange(h * w).reshape(h, w)
    idx[1::2] = idx[1::2, ::-1]
    flat = idx.flatten()
    return flat[:len(flat) // 2 * 2].reshape(-1, 2)


def block_info(pixels, blocks, widths):
    g1 = pixels[blocks[:, 0]]
    g2 = pixels[blocks[:, 1]]
    d = g2 - g1
    upper = np.cumsum(widths) - 1
    lower = upper - np.array(widths) + 1
    k = np.searchsorted(upper, np.abs(d))                   # numer przedzialu dla |d|
    l, u = lower[k], upper[k]
    n = np.log2(np.array(widths)[k]).astype(int)            # ile bitow w tej parze

    # sprawdzenie wyjscia poza [0, 255] dla najwiekszej roznicy w przedziale
    d_max = np.where(d >= 0, u, -u)
    a, b = f(g1, g2, d_max - d, d)
    ok = (a >= 0) & (a <= 255) & (b >= 0) & (b <= 255)
    return g1, g2, l, n, ok


def capacity_bits(cover, widths=WIDTHS, **_):
    pixels = cover.flatten().astype(np.int32)
    _, _, _, n, ok = block_info(pixels, zigzag_blocks(cover.shape), widths)
    return int(n[ok].sum())


def embed(cover, bits, key=None, widths=WIDTHS, **_):
    if len(bits) > capacity_bits(cover, widths):
        raise ValueError(f"Wiadomosc za dluga ({len(bits)} b, pojemnosc {capacity_bits(cover, widths)} b)")

    pixels = cover.flatten().astype(np.int32)
    blocks = zigzag_blocks(cover.shape)
    blocks = blocks[pixel_order(len(blocks), key)]           # kolejnosc par wg klucza
    g1, g2, l, n, ok = block_info(pixels, blocks, widths)
    bits = list(bits)

    pos = 0
    used = 0
    for i in np.flatnonzero(ok):
        if pos >= len(bits):
            break
        chunk = bits[pos:pos + n[i]]
        chunk += [0] * (n[i] - len(chunk))                   # dopelnienie ostatniej pary zerami
        pos += n[i]

        d = g2[i] - g1[i]
        b = bits_to_int(chunk)
        d_new = l[i] + b if d >= 0 else -(l[i] + b)          # wzor (1)
        y1, y2 = f(g1[i], g2[i], d_new - d, d)               # wzor (2)
        pixels[blocks[i, 0]], pixels[blocks[i, 1]] = y1, y2
        used += 1

    stego = pixels.reshape(cover.shape).astype(np.uint8)
    return stego, {"used_pixels": 2 * used}


def extract(stego, key=None, widths=WIDTHS, **_):
    pixels = stego.flatten().astype(np.int32)
    blocks = zigzag_blocks(stego.shape)
    blocks = blocks[pixel_order(len(blocks), key)]
    g1, g2, l, n, ok = block_info(pixels, blocks, widths)

    bits = []
    total = None
    for i in np.flatnonzero(ok):
        b = abs(g2[i] - g1[i]) - l[i]                        # wzor (6)
        bits.extend(int_to_bits(b, n[i]).tolist())
        if total is None and len(bits) >= HEADER_BITS:
            total = HEADER_BITS + 8 * bits_to_int(bits[:HEADER_BITS])
        if total is not None and len(bits) >= total:
            return bits_to_bytes(bits[HEADER_BITS:total])
    raise ValueError("Bledny naglowek (zly klucz albo brak wiadomosci)")
