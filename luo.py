# Luo, Huang, Huang (2010) - Edge Adaptive Image Steganography Based on LSB Matching Revisited
# LSBMR tylko na parach o |x1 - x2| >= T, prog T dobierany do dlugosci wiadomosci
import numpy as np
from utils import int_to_bits, bits_to_int, bits_to_bytes, pixel_order, HEADER_BITS

NAME = "Luo, Huang, Huang 2010 (Edge Adaptive LSBMR)"
BZ_SET = (1, 4, 8, 12)      # mozliwe rozmiary blokow
SIDE_BITS = 7               # 2 bity na Bz + 5 bitow na T


def f(a, b):
    return (a // 2 + b) % 2


def side_pixels(shape):
    # ostatnie 7 pikseli obrazu - tu zapisujemy Bz i T (nie sa uzywane do ukrywania)
    return np.arange(shape[0] * shape[1] - SIDE_BITS, shape[0] * shape[1])


def units(shape, bz, key):
    # Step 1: bloki Bz x Bz obrocone o 0/90/180/270 stopni, potem pary kolejnych pikseli
    h, w = shape
    idx = np.arange(h * w).reshape(h, w)
    if bz > 1:                  # dla Bz = 1 obrot nic nie zmienia
        rot = np.random.default_rng(key).integers(0, 4, (h // bz) * (w // bz))
        n = 0
        for r in range(0, h // bz * bz, bz):
            for c in range(0, w // bz * bz, bz):
                idx[r:r + bz, c:c + bz] = np.rot90(idx[r:r + bz, c:c + bz], rot[n])
                n += 1
    v = idx.flatten()
    pairs = v[:len(v) // 2 * 2].reshape(-1, 2)
    side = np.isin(pairs, side_pixels(shape)).any(axis=1)
    return pairs[~side]


def edge_units(pixels, pairs, t, key):
    # Step 3: tylko pary z |x1 - x2| >= T, w kolejnosci z klucza
    v = pixels[pairs]
    pairs = pairs[np.abs(v[:, 0] - v[:, 1]) >= t]
    return pairs[pixel_order(len(pairs), key)]


def choose_t(pixels, pairs, n_bits):
    # Step 2: najwiekszy T z {0..31}, dla ktorego 2 * |EU(T)| >= |M|
    d = np.abs(pixels[pairs[:, 0]] - pixels[pairs[:, 1]])
    for t in range(31, -1, -1):
        if 2 * np.sum(d >= t) >= n_bits:
            return t
    return None


def choose_bz(key):
    # Bz losowe z {1, 4, 8, 12} (bez klucza: 1, czyli bez obracania)
    return int(np.random.default_rng(key).choice(BZ_SET)) if key is not None else 1


def capacity_bits(cover, key=None, **_):
    return 2 * len(units(cover.shape, choose_bz(key), key))


def readjust(x1, x2, y1, y2, t):
    # wzor (*): y1 + 4*k1, y2 + 2*k2 nie zmienia odczytanych bitow;
    # szukamy pary najblizszej oryginalowi, w zakresie [0, 255] i z roznica >= T
    best = None
    for k1 in (0, 1, -1, 2, -2, 3, -3):
        for k2 in (0, 1, -1, 2, -2, 3, -3):
            e1, e2 = y1 + 4 * k1, y2 + 2 * k2
            if 0 <= e1 <= 255 and 0 <= e2 <= 255 and abs(e1 - e2) >= t:
                cost = abs(e1 - x1) + abs(e2 - x2)
                if best is None or cost < best[0]:
                    best = (cost, e1, e2)
    return best[1], best[2]


def embed(cover, bits, key=None, **_):
    pixels = cover.flatten().astype(np.int32)
    bits = np.concatenate([bits, np.zeros(len(bits) % 2, dtype=np.uint8)]).tolist()
    rng = np.random.default_rng(key)
    bz = choose_bz(key)

    pairs = units(cover.shape, bz, key)
    t = choose_t(pixels, pairs, len(bits))
    if t is None:
        raise ValueError(f"Wiadomosc za dluga ({len(bits)} b, pojemnosc {2 * len(pairs)} b)")
    pairs = edge_units(pixels, pairs, t, key)

    p = pixels.tolist()
    for i in range(len(bits) // 2):
        a, b = pairs[i]
        x1, x2 = p[a], p[b]
        m1, m2 = bits[2 * i], bits[2 * i + 1]

        if x1 % 2 == m1 and f(x1, x2) == m2:               # Case 1
            y1, y2 = x1, x2
        elif x1 % 2 == m1:                                 # Case 2
            y1, y2 = x1, x2 + int(rng.choice([-1, 1]))
        elif f(x1 - 1, x2) == m2:                          # Case 3
            y1, y2 = x1 - 1, x2
        else:                                              # Case 4
            y1, y2 = x1 + 1, x2

        if not (0 <= y1 <= 255 and 0 <= y2 <= 255) or abs(y1 - y2) < t:
            y1, y2 = readjust(x1, x2, y1, y2, t)
        p[a], p[b] = y1, y2

    # Step 4: Bz i T w LSB ostatnich 7 pikseli
    side = np.concatenate([int_to_bits(BZ_SET.index(bz), 2), int_to_bits(t, 5)])
    for j, s in zip(side_pixels(cover.shape), side):
        p[j] = p[j] - p[j] % 2 + int(s)

    stego = np.array(p, dtype=np.uint8).reshape(cover.shape)
    return stego, {"used_pixels": len(bits), "T": t, "Bz": bz}


def extract(stego, key=None, **_):
    pixels = stego.flatten().astype(np.int32)
    side = pixels[side_pixels(stego.shape)] % 2
    bz = BZ_SET[bits_to_int(side[:2])]
    t = bits_to_int(side[2:])

    pairs = edge_units(pixels, units(stego.shape, bz, key), t, key)
    v = pixels[pairs]
    bits = np.stack([v[:, 0] % 2, f(v[:, 0], v[:, 1])], axis=1).flatten()

    length = bits_to_int(bits[:HEADER_BITS])
    total = HEADER_BITS + 8 * length
    if total > len(bits):
        raise ValueError("Bledny naglowek (zly klucz albo brak wiadomosci)")
    return bits_to_bytes(bits[HEADER_BITS:total])
