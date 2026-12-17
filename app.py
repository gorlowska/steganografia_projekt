# aplikacja okienkowa dla wszystkich algorytmow: python app.py  (wymaga: pip install customtkinter)
import os
import time
import numpy as np
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
from utils import load_image, save_image, read_file, write_file, message_to_bits, psnr, mse, HEADER_BITS
import chan_cheng
import mielikainen
import pvd
import luo

# (nazwa, modul, stale parametry, krotki opis); k ustawia sie w oknie tylko dla Chan i Cheng
ALGS = [("Chan i Cheng 2004: LSB", chan_cheng, {"use_opap": False},
         "k najmłodszych bitów piksela zastępuje się bitami wiadomości."),
        ("Chan i Cheng 2004: LSB + OPAP", chan_cheng, {"use_opap": True},
         "Podstawienie LSB, a potem przesunięcie piksela o 2^k, jeśli zmniejsza to błąd."),
        ("Mielikäinen 2006: LSB Matching", mielikainen, {"revisited": False},
         "Piksel o złej parzystości zmienia się losowo o +1 lub -1."),
        ("Mielikäinen 2006: LSBMR", mielikainen, {"revisited": True},
         "Para pikseli przenosi 2 bity, zmienia się najwyżej jeden piksel o 1."),
        ("Wu i Tsai 2003: PVD (6 przedziałów)", pvd, {"widths": pvd.WIDTHS},
         "Bity w różnicy dwóch sąsiednich pikseli. Na krawędziach więcej bitów."),
        ("Wu i Tsai 2003: PVD (13 przedziałów)", pvd, {"widths": pvd.WIDTHS_FINE},
         "PVD z węższymi przedziałami: mniejsza pojemność, mniejsze zmiany."),
        ("Luo i in. 2010: Edge Adaptive LSBMR", luo, {},
         "LSBMR tylko na krawędziach. Próg T dobierany do długości wiadomości.")]

PREVIEW = 250
ACCENT = "#1F6AA5"
BG = ("#eef1f5", "#16181d")
CARD = ("#ffffff", "#22252b")
MUTED = ("gray40", "gray65")

HELP = """STEGANOGRAFIA W OBRAZACH - POMOC

Program ukrywa wiadomość (tekst lub dowolny plik) w obrazie w skali szarości i odczytuje ją z powrotem. \
Wszystkie zaimplementowane algorytmy są dostępne w jednym oknie.

1. PANEL PO LEWEJ (ustawienia)
- Algorytm: lista wszystkich metod z projektu. Pod listą jest krótki opis wybranej metody.
- Liczba bitów k (1-4): tylko dla metod Chan i Cheng, dla pozostałych pole jest nieaktywne.
- Klucz: liczba całkowita. Ustala kolejność pikseli lub par (a w metodzie Luo także obroty bloków). \
Puste pole oznacza brak klucza (kolejność po wierszach). Przy odczycie trzeba podać ten sam klucz i ten sam \
algorytm co przy ukrywaniu.
- Tryb ciemny: przełącza wygląd aplikacji.

2. ZAKŁADKA "UKRYWANIE"
- "Wczytaj obraz...": obraz nośnik w formacie PNG, BMP, TIFF, JPG itp., kolorowy lub szary. \
Obraz kolorowy jest zamieniany na skalę szarości. Gotowe obrazy testowe: folder data/covers (32 pliki).
- Wiadomość: tekst można wpisać lub zmienić bezpośrednio w polu tekstowym. "Wczytaj plik..." wczytuje \
dowolny plik. Plik tekstowy (UTF-8) trafia do pola i można go edytować, plik binarny (np. obraz, PDF) \
jest ukrywany w całości bez edycji. "Wyczyść" usuwa wiadomość. Gotowe wiadomości testowe: folder \
data/messages (30 plików, od 10 B do 200 kB).
- Pasek pod polem pokazuje, jaką część pojemności obrazu zajmie wiadomość. Czerwony pasek oznacza, \
że wiadomość się nie mieści.
- "Ukryj": osadza wiadomość. Wyświetlane są: obraz oryginalny, obraz stego, mapa zmienionych pikseli \
(niebieskie punkty) oraz liczba zmienionych pikseli, największa zmiana, MSE i PSNR.
- "Zapisz obraz stego...": zapis wyniku. Obraz stego zapisywany jest zawsze jako PNG, ponieważ \
kompresja stratna (JPG) niszczy ukrytą wiadomość.

3. ZAKŁADKA "ODCZYT"
- "Wczytaj obraz stego...": obraz PNG z ukrytą wiadomością. "Użyj obrazu z ukrywania" bierze wynik \
z pierwszej zakładki.
- "Odczytaj": odczyt wybranym algorytmem z podanym kluczem. Tekst UTF-8 pojawia się w polu, \
inne dane można zapisać przyciskiem "Zapisz do pliku...".
- Zły algorytm lub zły klucz dają komunikat o błędzie albo przypadkowe dane.

4. ZAKŁADKA "PORÓWNANIE"
- "Porównaj wszystkie": ukrywa bieżącą wiadomość w bieżącym obrazie każdą metodą (z bieżącym k i kluczem) \
i pokazuje w tabeli pojemność, liczbę zmienionych pikseli, największą zmianę, PSNR oraz poprawność odczytu. \
Najwyższy PSNR jest wyróżniony, pasek pokazuje PSNR na skali od 30 dB do najlepszego wyniku. Metody, w których wiadomość się nie mieści, są oznaczone.

5. ZAKŁADKA "TEST NA ZBIORZE"
- "Uruchom test": wybrany algorytm (z bieżącym k i kluczem) ukrywa i odczytuje każdą wiadomość z folderu wiadomości w każdym obrazie z folderu obrazów. Domyślnie są to dane testowe projektu: 32 obrazy i 30 wiadomości, czyli 960 przypadków. Foldery można zmienić przyciskami "Zmień...".
- Kafelki pokazują liczbę przypadków, ile wiadomości się zmieściło, ile odczytano poprawnie, średni PSNR i czas. Tabela pokazuje wyniki dla każdego obrazu: rozmiar, pojemność, liczbę zmieszczonych wiadomości, poprawne odczyty oraz średni i najmniejszy PSNR.
- "Zatrzymaj" przerywa test. Cały zbiór liczy się od kilkunastu sekund (LSB) do około 1 minuty (LSBMR, Luo) \
i 2-3 minut (PVD).

6. ALGORYTMY
- Chan i Cheng 2004, LSB: k najmłodszych bitów piksela zastępuje się bitami wiadomości. \
Pojemność: k bitów na piksel.
- Chan i Cheng 2004, LSB + OPAP: po podstawieniu piksel jest przesuwany o 2^k, jeśli to zmniejsza błąd. \
Ta sama pojemność, mniejsze zniekształcenie.
- Mielikäinen 2006, LSB Matching: piksel o złej parzystości zmienia się losowo o +1 lub -1 (1 bit na piksel).
- Mielikäinen 2006, LSBMR: para pikseli przenosi 2 bity, zmienia się najwyżej jeden piksel o 1. \
Pary z pikselem 0 lub 255 są pomijane.
- Wu i Tsai 2003, PVD: bity zapisuje się w różnicy dwóch sąsiednich pikseli. Na krawędziach (duża różnica) \
para przenosi więcej bitów (3 do 7). Pojemność zależy od obrazu.
- Luo, Huang, Huang 2010, Edge Adaptive LSBMR: LSBMR tylko na parach o różnicy co najmniej T. \
Próg T dobierany jest do długości wiadomości, więc zmiany trafiają na krawędzie.

7. OGRANICZENIA
- Wiadomość musi zmieścić się w obrazie. Do wiadomości dodawany jest 4-bajtowy nagłówek z jej długością.
- Obraz stego nie może być skalowany, obracany ani zapisany jako JPG, inaczej wiadomość zostanie utracona.
- Duże obrazy i metody z pętlą po parach (LSBMR, Luo) mogą liczyć się kilka sekund.
"""


def fit(img, size=PREVIEW, resample=Image.LANCZOS, dark=None):
    w, h = img.size
    s = size / max(w, h)
    new = (max(1, int(w * s)), max(1, int(h * s)))
    img = img.resize(new, resample)
    dark = img if dark is None else dark.resize(new, resample)
    return ctk.CTkImage(light_image=img, dark_image=dark, size=new)


def blank():
    return ctk.CTkImage(light_image=Image.new("RGB", (PREVIEW, PREVIEW), "#e6e9ee"),
                        dark_image=Image.new("RGB", (PREVIEW, PREVIEW), "#2b2f36"), size=(PREVIEW, PREVIEW))


def card(master, **kw):
    return ctk.CTkFrame(master, fg_color=CARD, corner_radius=12, **kw)


def section(master, text):
    return ctk.CTkLabel(master, text=text, font=ctk.CTkFont(size=12, weight="bold"), text_color=MUTED)


class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title("Steganografia w obrazach")
        self.geometry("1320x820")
        self.minsize(1300, 760)
        self.cover = None
        self.stego = None
        self.binary = None          # bajty wczytanego pliku binarnego
        self.read_stego = None
        self.read_data = None
        self.cover_dir = "data/covers"
        self.msg_dir = "data/messages"
        self.stop = False

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.build_sidebar()

        self.tabs = ctk.CTkTabview(self, fg_color=BG, segmented_button_selected_color=ACCENT,
                                   segmented_button_font=ctk.CTkFont(size=14, weight="bold"))
        self.tabs.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=(4, 0))
        self.build_embed(self.tabs.add("Ukrywanie"))
        self.build_extract(self.tabs.add("Odczyt"))
        self.build_compare(self.tabs.add("Porównanie"))
        self.build_batch(self.tabs.add("Test na zbiorze"))

        self.status = ctk.CTkLabel(self, text="Wczytaj obraz i wiadomość. F1 - pomoc.", anchor="w",
                                   text_color=MUTED)
        self.status.grid(row=1, column=1, sticky="ew", padx=24, pady=(0, 8))
        self.bind("<F1>", lambda e: self.show_help())
        self.update_options()

    # ---------- panel z ustawieniami ----------
    def build_sidebar(self):
        side = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, width=330)
        side.grid(row=0, column=0, rowspan=2, sticky="ns")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(side, text="Steganografia", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=20, pady=(24, 0))
        ctk.CTkLabel(side, text="ukrywanie informacji w obrazach", text_color=MUTED).grid(
            row=1, column=0, sticky="w", padx=20, pady=(0, 20))

        section(side, "ALGORYTM").grid(row=2, column=0, sticky="w", padx=20)
        self.alg = ctk.CTkOptionMenu(side, values=[a[0] for a in ALGS], width=290, dynamic_resizing=False,
                                     fg_color=ACCENT, command=lambda v: self.update_options())
        self.alg.set(ALGS[3][0])
        self.alg.grid(row=3, column=0, sticky="w", padx=20, pady=(4, 6))
        self.desc = ctk.CTkLabel(side, text="", wraplength=285, justify="left", anchor="w", text_color=MUTED)
        self.desc.grid(row=4, column=0, sticky="w", padx=20, pady=(0, 18))

        section(side, "LICZBA BITÓW k").grid(row=5, column=0, sticky="w", padx=20)
        self.k = ctk.CTkSegmentedButton(side, values=["1", "2", "3", "4"], width=290,
                                        selected_color=ACCENT, command=lambda v: self.update_info())
        self.k.set("2")
        self.k.grid(row=6, column=0, sticky="w", padx=20, pady=(4, 2))
        self.k_note = ctk.CTkLabel(side, text="", text_color=MUTED, font=ctk.CTkFont(size=11))
        self.k_note.grid(row=7, column=0, sticky="w", padx=20, pady=(0, 14))

        section(side, "KLUCZ").grid(row=8, column=0, sticky="w", padx=20)
        self.key = ctk.CTkEntry(side, width=290, placeholder_text="brak klucza")
        self.key.insert(0, "42")
        self.key.grid(row=9, column=0, sticky="w", padx=20, pady=(4, 2))
        self.key.bind("<KeyRelease>", lambda e: self.update_info())
        ctk.CTkLabel(side, text="ten sam klucz jest potrzebny do odczytu", text_color=MUTED,
                     font=ctk.CTkFont(size=11)).grid(row=10, column=0, sticky="w", padx=20)

        side.grid_rowconfigure(11, weight=1)
        self.dark = ctk.CTkSwitch(side, text="Tryb ciemny", progress_color=ACCENT,
                                  command=lambda: ctk.set_appearance_mode("dark" if self.dark.get() else "light"))
        self.dark.grid(row=12, column=0, sticky="w", padx=20, pady=(0, 12))
        ctk.CTkButton(side, text="Pomoc (F1)", width=290, fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=self.show_help).grid(
            row=13, column=0, sticky="w", padx=20, pady=(0, 20))

    # ---------- zakladka ukrywanie ----------
    def build_embed(self, tab):
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        left = card(tab, width=380)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(4, weight=1)
        section(left, "1. OBRAZ NOŚNIK").grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))
        ctk.CTkButton(left, text="Wczytaj obraz...", command=self.open_cover).grid(
            row=1, column=0, sticky="ew", padx=16)
        self.cover_info = ctk.CTkLabel(left, text="brak obrazu", text_color=MUTED, anchor="w")
        self.cover_info.grid(row=2, column=0, sticky="w", padx=16, pady=(2, 10))

        section(left, "2. WIADOMOŚĆ (można pisać i edytować)").grid(row=3, column=0, sticky="w", padx=16)
        self.msg = ctk.CTkTextbox(left, width=348, wrap="word", border_width=1)
        self.msg.grid(row=4, column=0, sticky="nsew", padx=16, pady=4)
        self.msg.bind("<KeyRelease>", lambda e: self.update_info())
        row = ctk.CTkFrame(left, fg_color="transparent")
        row.grid(row=5, column=0, sticky="ew", padx=16, pady=4)
        ctk.CTkButton(row, text="Wczytaj plik...", width=150, command=self.open_message).pack(side="left")
        ctk.CTkButton(row, text="Wyczyść", width=100, fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=self.clear_message).pack(side="left", padx=8)

        self.msg_info = ctk.CTkLabel(left, text="", anchor="w")
        self.msg_info.grid(row=6, column=0, sticky="w", padx=16, pady=(8, 0))
        self.cap_bar = ctk.CTkProgressBar(left, progress_color=ACCENT)
        self.cap_bar.set(0)
        self.cap_bar.grid(row=7, column=0, sticky="ew", padx=16, pady=(4, 14))

        ctk.CTkButton(left, text="Ukryj wiadomość", height=40, font=ctk.CTkFont(size=15, weight="bold"),
                      fg_color=ACCENT, command=self.embed).grid(row=8, column=0, sticky="ew", padx=16)
        ctk.CTkButton(left, text="Zapisz obraz stego...", fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=self.save_stego).grid(
            row=9, column=0, sticky="ew", padx=16, pady=(8, 16))

        right = ctk.CTkFrame(tab, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=4)
        metrics = ctk.CTkFrame(right, fg_color="transparent")
        metrics.pack(fill="x")
        self.metric = {}
        for i, (name, title) in enumerate([("changed", "Zmienione piksele"), ("maxd", "Największa zmiana"),
                                           ("mse", "MSE"), ("psnr", "PSNR [dB]")]):
            metrics.grid_columnconfigure(i, weight=1)
            box = card(metrics)
            box.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            ctk.CTkLabel(box, text=title, text_color=MUTED, font=ctk.CTkFont(size=12)).pack(
                anchor="w", padx=14, pady=(10, 0))
            val = ctk.CTkLabel(box, text="-", font=ctk.CTkFont(size=24, weight="bold"))
            val.pack(anchor="w", padx=14, pady=(0, 10))
            self.metric[name] = val
        self.extra = ctk.CTkLabel(right, text="", text_color=MUTED, anchor="w", justify="left", wraplength=560)
        self.extra.pack(fill="x", padx=4, pady=(6, 0))

        views = ctk.CTkFrame(right, fg_color="transparent")
        views.pack(fill="both", expand=True, pady=(6, 0))
        self.views = {}
        for i, (name, title) in enumerate([("cover", "Obraz oryginalny"), ("stego", "Obraz stego"),
                                           ("diff", "Zmienione piksele")]):
            views.grid_columnconfigure(i, weight=1)
            box = card(views)
            box.grid(row=0, column=i, sticky="n", padx=(0 if i == 0 else 6, 0))
            ctk.CTkLabel(box, text=title, font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(10, 4))
            lab = ctk.CTkLabel(box, text="brak obrazu", text_color=MUTED, image=blank(), compound="center")
            lab.pack(padx=12, pady=(0, 12))
            self.views[name] = lab

    def open_cover(self):
        path = filedialog.askopenfilename(initialdir="data/covers", title="Obraz nośnik",
                                          filetypes=[("Obrazy", "*.png *.bmp *.tif *.tiff *.jpg *.jpeg"),
                                                     ("Wszystkie pliki", "*.*")])
        if not path:
            return
        try:
            self.cover = load_image(path)
        except Exception as e:
            messagebox.showerror("Błąd", f"Nie można wczytać obrazu:\n{e}")
            return
        self.stego = None
        h, w = self.cover.shape
        self.cover_info.configure(text=f"{os.path.basename(path)}  ({w} x {h})")
        self.show("cover", self.cover)
        self.show("stego", None)
        self.show("diff", None)
        self.clear_metrics()
        self.update_info()

    def open_message(self):
        path = filedialog.askopenfilename(initialdir="data/messages", title="Wiadomość")
        if not path:
            return
        data = read_file(path)
        self.msg.configure(state="normal")
        self.msg.delete("1.0", "end")
        try:
            self.msg.insert("1.0", data.decode("utf-8"))
            self.binary = None
        except UnicodeDecodeError:
            self.binary = data
            self.msg.insert("1.0", f"[plik binarny: {os.path.basename(path)}, {len(data)} B]")
            self.msg.configure(state="disabled")
        self.update_info()

    def clear_message(self):
        self.binary = None
        self.msg.configure(state="normal")
        self.msg.delete("1.0", "end")
        self.update_info()

    def message(self):
        if self.binary is not None:
            return self.binary
        return self.msg.get("1.0", "end-1c").encode("utf-8")

    def current(self):
        names = [a[0] for a in ALGS]
        return ALGS[names.index(self.alg.get())]

    def params(self, fixed):
        key = self.key.get().strip()
        p = dict(fixed)
        p["key"] = int(key) if key else None
        p["k"] = int(self.k.get())
        return p

    def update_options(self):
        name, module, fixed, desc = self.current()
        self.desc.configure(text=desc)
        uses_k = module is chan_cheng
        self.k.configure(state="normal" if uses_k else "disabled")
        self.k_note.configure(text="" if uses_k else "nie dotyczy tej metody")
        self.update_info()

    def capacity(self, module, p):
        return max(0, (module.capacity_bits(self.cover, **p) - HEADER_BITS) // 8)

    def update_info(self):
        n = len(self.message())
        if self.cover is None:
            self.msg_info.configure(text=f"Wiadomość: {n} B  (wczytaj obraz, aby zobaczyć pojemność)")
            self.cap_bar.set(0)
            return
        try:
            name, module, fixed, _ = self.current()
            cap = self.capacity(module, self.params(fixed))
        except ValueError:
            self.msg_info.configure(text="Klucz musi być liczbą całkowitą")
            return
        fits = n <= cap
        self.msg_info.configure(text=f"Wiadomość: {n} B  z  {cap} B pojemności"
                                     + ("" if fits else "  (nie mieści się)"),
                                text_color=("gray10", "gray90") if fits else "#d9534f")
        self.cap_bar.configure(progress_color=ACCENT if fits else "#d9534f")
        self.cap_bar.set(min(1, n / cap) if cap else 1)

    def clear_metrics(self):
        for lab in self.metric.values():
            lab.configure(text="-")
        self.extra.configure(text="")

    def embed(self):
        if self.cover is None:
            messagebox.showwarning("Brak obrazu", "Najpierw wczytaj obraz.")
            return
        data = self.message()
        if not data:
            messagebox.showwarning("Brak wiadomości", "Wpisz tekst albo wczytaj plik.")
            return
        name, module, fixed, _ = self.current()
        try:
            p = self.params(fixed)
            cap = self.capacity(module, p)
            if len(data) > cap:
                messagebox.showerror("Za długa wiadomość", f"Wiadomość ma {len(data)} B, a pojemność obrazu "
                                                           f"dla tego algorytmu to {cap} B.")
                return
            self.busy("Ukrywanie...")
            stego, stats = module.embed(self.cover, message_to_bits(data), **p)
        except ValueError as e:
            self.busy(None)
            messagebox.showerror("Błąd", str(e))
            return
        self.busy(None)
        self.stego = stego
        diff = np.abs(stego.astype(int) - self.cover.astype(int))
        self.metric["changed"].configure(text=f"{int((diff > 0).sum()):,}".replace(",", " "))
        self.metric["maxd"].configure(text=str(int(diff.max())))
        self.metric["mse"].configure(text=f"{mse(self.cover, stego):.4f}")
        self.metric["psnr"].configure(text=f"{psnr(self.cover, stego):.2f}")
        extra = f"Ukryto {len(data)} B, zmieniono {(diff > 0).mean() * 100:.2f}% pikseli."
        if "T" in stats:
            extra += f"  Próg T = {stats['T']}, Bz = {stats['Bz']}."
        self.extra.configure(text=extra)
        self.show("stego", stego)
        ch = diff > 0
        ch = ch | np.roll(ch, 1, 0) | np.roll(ch, 1, 1)          # pogrubienie punktow na podgladzie
        light = np.full(ch.shape + (3,), 255, dtype=np.uint8)
        light[ch] = (31, 106, 165)
        dark = np.full(ch.shape + (3,), (43, 47, 54), dtype=np.uint8)
        dark[ch] = (90, 169, 230)
        self.views["diff"].configure(image=fit(Image.fromarray(light), resample=Image.BOX,
                                               dark=Image.fromarray(dark)), text="")
        self.status.configure(text=f"Gotowe: {name}")

    def save_stego(self):
        if self.stego is None:
            messagebox.showwarning("Brak wyniku", "Najpierw ukryj wiadomość.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile="stego.png",
                                            filetypes=[("PNG", "*.png")])
        if path:
            if not path.lower().endswith(".png"):
                path += ".png"
            save_image(self.stego, path)
            self.status.configure(text=f"Zapisano {path}")

    # ---------- zakladka odczyt ----------
    def build_extract(self, tab):
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        left = card(tab)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        section(left, "OBRAZ STEGO").pack(anchor="w", padx=16, pady=(14, 4))
        ctk.CTkButton(left, text="Wczytaj obraz stego...", command=self.open_stego).pack(fill="x", padx=16)
        ctk.CTkButton(left, text="Użyj obrazu z ukrywania", fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=self.use_last_stego).pack(fill="x", padx=16, pady=6)
        self.stego_info = ctk.CTkLabel(left, text="brak obrazu", text_color=MUTED)
        self.stego_info.pack(anchor="w", padx=16)
        self.read_view = ctk.CTkLabel(left, text="brak obrazu", text_color=MUTED, image=blank(), compound="center")
        self.read_view.pack(padx=16, pady=8)
        ctk.CTkButton(left, text="Odczytaj wiadomość", height=40, font=ctk.CTkFont(size=15, weight="bold"),
                      fg_color=ACCENT, command=self.extract).pack(fill="x", padx=16, pady=(4, 16))

        right = card(tab)
        right.grid(row=0, column=1, sticky="nsew", pady=4)
        section(right, "ODCZYTANA WIADOMOŚĆ").pack(anchor="w", padx=16, pady=(14, 4))
        self.out = ctk.CTkTextbox(right, wrap="word", border_width=1)
        self.out.pack(fill="both", expand=True, padx=16)
        bottom = ctk.CTkFrame(right, fg_color="transparent")
        bottom.pack(fill="x", padx=16, pady=12)
        self.read_info = ctk.CTkLabel(bottom, text="", text_color=MUTED)
        self.read_info.pack(side="left")
        ctk.CTkButton(bottom, text="Zapisz do pliku...", command=self.save_read).pack(side="right")

    def set_read_image(self, img, name):
        self.read_stego = img
        h, w = img.shape
        self.stego_info.configure(text=f"{name}  ({w} x {h})")
        self.read_view.configure(image=fit(Image.fromarray(img)), text="")

    def open_stego(self):
        path = filedialog.askopenfilename(title="Obraz stego", filetypes=[("PNG", "*.png"),
                                                                          ("Wszystkie pliki", "*.*")])
        if path:
            try:
                self.set_read_image(load_image(path), os.path.basename(path))
            except Exception as e:
                messagebox.showerror("Błąd", f"Nie można wczytać obrazu:\n{e}")

    def use_last_stego(self):
        if self.stego is None:
            messagebox.showwarning("Brak wyniku", "W zakładce Ukrywanie nie ma jeszcze obrazu stego.")
        else:
            self.set_read_image(self.stego, "wynik z zakładki Ukrywanie")

    def extract(self):
        if self.read_stego is None:
            messagebox.showwarning("Brak obrazu", "Najpierw wczytaj obraz stego.")
            return
        self.out.delete("1.0", "end")
        self.read_data = None
        name, module, fixed, _ = self.current()
        try:
            p = self.params(fixed)
            self.busy("Odczyt...")
            data = module.extract(self.read_stego, **p)
        except Exception:
            self.busy(None)
            self.read_info.configure(text="")
            messagebox.showerror("Błąd odczytu", "Nie udało się odczytać wiadomości.\n"
                                                  "Sprawdź algorytm, k i klucz.")
            return
        self.busy(None)
        self.read_data = data
        try:
            self.out.insert("1.0", data.decode("utf-8"))
            self.read_info.configure(text=f"Odczytano {len(data)} B (tekst UTF-8)")
        except UnicodeDecodeError:
            self.out.insert("1.0", f"[dane binarne, {len(data)} B - zapisz je do pliku]")
            self.read_info.configure(text=f"Odczytano {len(data)} B (dane binarne albo zły klucz)")
        self.status.configure(text=f"Odczyt gotowy: {name}")

    def save_read(self):
        if self.read_data is None:
            messagebox.showwarning("Brak danych", "Najpierw odczytaj wiadomość.")
            return
        path = filedialog.asksaveasfilename(initialfile="odczyt.txt")
        if path:
            write_file(path, self.read_data)
            self.status.configure(text=f"Zapisano {path}")

    # ---------- zakladka porownanie ----------
    def build_compare(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", pady=(4, 10))
        ctk.CTkLabel(top, text="Bieżący obraz i wiadomość ukryte każdą metodą (z bieżącym k i kluczem).",
                     text_color=MUTED).pack(side="left")
        ctk.CTkButton(top, text="Porównaj wszystkie", height=36, font=ctk.CTkFont(size=14, weight="bold"),
                      fg_color=ACCENT, command=self.compare).pack(side="right")
        self.table = card(tab)
        self.table.pack(fill="both", expand=True)
        self.fill_table([])

    def fill_table(self, rows):
        for w in self.table.winfo_children():
            w.destroy()
        self.table.grid_columnconfigure(0, weight=1)
        heads = ["Algorytm", "Pojemność [B]", "Zmienione piksele", "Najw. zmiana", "PSNR [dB]", "", "Odczyt"]
        widths = [300, 95, 120, 90, 70, 80, 90]
        for j, (h, w) in enumerate(zip(heads, widths)):
            ctk.CTkLabel(self.table, text=h, width=w, anchor="w" if j in (0, 5) else "e",
                         font=ctk.CTkFont(size=13, weight="bold"), text_color=MUTED).grid(
                row=0, column=j, sticky="w" if j == 0 else "", padx=(16 if j == 0 else 6, 16 if j == 6 else 6),
                pady=(14, 6))
        if not rows:
            ctk.CTkLabel(self.table, text="Kliknij \"Porównaj wszystkie\".", text_color=MUTED).grid(
                row=1, column=0, columnspan=7, pady=30)
            return
        psnrs = [r[4] for r in rows if r[4] is not None]
        best = max(psnrs) if psnrs else None
        for i, (name, cap, changed, maxd, ps, ok) in enumerate(rows, start=1):
            bold = ps is not None and ps == best
            vals = [name, f"{cap:,}".replace(",", " "),
                    "-" if changed is None else f"{changed:,}".replace(",", " "),
                    "-" if maxd is None else str(maxd), "-" if ps is None else f"{ps:.2f}"]
            for j, v in enumerate(vals):
                ctk.CTkLabel(self.table, text=v, width=widths[j], anchor="w" if j == 0 else "e",
                             font=ctk.CTkFont(size=13, weight="bold" if bold and j in (0, 4) else "normal"),
                             text_color=ACCENT if bold and j == 4 else ("gray10", "gray90")).grid(
                    row=i, column=j, sticky="w" if j == 0 else "", padx=(16 if j == 0 else 6, 6), pady=5)
            bar = ctk.CTkProgressBar(self.table, width=widths[5], progress_color=ACCENT)
            bar.set(0 if ps is None else max(0, ps - 30) / max(1, best - 30))      # pasek od 30 dB
            bar.grid(row=i, column=5, padx=6)
            color = "#2e9d5b" if ok == "tak" else "#d9534f"
            ctk.CTkLabel(self.table, text=ok, width=widths[6], anchor="e", text_color=color,
                         font=ctk.CTkFont(size=13, weight="bold")).grid(row=i, column=6, padx=(6, 16), pady=5)

    def compare(self):
        if self.cover is None or not self.message():
            messagebox.showwarning("Brak danych", "Wczytaj obraz i wiadomość w zakładce Ukrywanie.")
            return
        data = self.message()
        bits = message_to_bits(data)
        rows = []
        for name, module, fixed, _ in ALGS:
            try:
                p = self.params(fixed)
            except ValueError:
                messagebox.showerror("Błąd", "Klucz musi być liczbą całkowitą.")
                return
            self.busy(f"Porównanie: {name}...")
            cap = self.capacity(module, p)
            if len(data) > cap:
                rows.append((name, cap, None, None, None, "nie mieści się"))
                continue
            stego, _ = module.embed(self.cover, bits, **p)
            ok = module.extract(stego, **p) == data
            d = np.abs(stego.astype(int) - self.cover.astype(int))
            rows.append((name, cap, int((d > 0).sum()), int(d.max()), psnr(self.cover, stego),
                         "tak" if ok else "NIE"))
        self.busy(None)
        self.fill_table(rows)
        self.status.configure(text=f"Porównanie gotowe ({len(data)} B)")

    # ---------- zakladka test na zbiorze ----------
    def build_batch(self, tab):
        top = card(tab)
        top.pack(fill="x", pady=(4, 8))
        top.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(top, text="Wybrany algorytm (panel po lewej) na wszystkich obrazach i wszystkich wiadomościach "
                               "z folderów. Każda wiadomość jest ukrywana i odczytywana z powrotem.",
                     text_color=MUTED, wraplength=640, justify="left").grid(
            row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 8))
        self.dir_labels = {}
        for i, (kind, title) in enumerate([("cover", "Obrazy"), ("msg", "Wiadomości")], start=1):
            section(top, title.upper()).grid(row=i, column=0, sticky="w", padx=16, pady=2)
            lab = ctk.CTkLabel(top, text="", anchor="w")
            lab.grid(row=i, column=1, sticky="w", padx=8)
            ctk.CTkButton(top, text="Zmień...", width=90, fg_color="transparent", border_width=1,
                          text_color=("gray10", "gray90"), command=lambda k=kind: self.choose_dir(k)).grid(
                row=i, column=2, padx=16, pady=2)
            self.dir_labels[kind] = lab
        row = ctk.CTkFrame(top, fg_color="transparent")
        row.grid(row=3, column=0, columnspan=3, sticky="ew", padx=16, pady=(10, 14))
        self.run_btn = ctk.CTkButton(row, text="Uruchom test", height=36, fg_color=ACCENT,
                                     font=ctk.CTkFont(size=14, weight="bold"), command=self.run_batch)
        self.run_btn.pack(side="left")
        ctk.CTkButton(row, text="Zatrzymaj", height=36, width=100, fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=self.stop_batch).pack(side="left", padx=8)
        self.batch_bar = ctk.CTkProgressBar(row, progress_color=ACCENT)
        self.batch_bar.set(0)
        self.batch_bar.pack(side="left", fill="x", expand=True, padx=(12, 8))
        self.batch_info = ctk.CTkLabel(row, text="", text_color=MUTED, width=120, anchor="e")
        self.batch_info.pack(side="left")
        self.update_dirs()

        metrics = ctk.CTkFrame(tab, fg_color="transparent")
        metrics.pack(fill="x")
        self.bmetric = {}
        for i, (name, title) in enumerate([("all", "Przypadki"), ("fits", "Zmieściło się"),
                                           ("ok", "Poprawny odczyt"), ("psnr", "Średni PSNR [dB]"),
                                           ("time", "Czas [s]")]):
            metrics.grid_columnconfigure(i, weight=1)
            box = card(metrics)
            box.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            ctk.CTkLabel(box, text=title, text_color=MUTED, font=ctk.CTkFont(size=12)).pack(
                anchor="w", padx=14, pady=(10, 0))
            val = ctk.CTkLabel(box, text="-", font=ctk.CTkFont(size=24, weight="bold"))
            val.pack(anchor="w", padx=14, pady=(0, 10))
            self.bmetric[name] = val

        self.btable = ctk.CTkScrollableFrame(tab, fg_color=CARD, corner_radius=12)
        self.btable.pack(fill="both", expand=True, pady=(8, 0))
        self.fill_batch([])

    def image_files(self, folder):
        ext = (".png", ".bmp", ".tif", ".tiff", ".jpg", ".jpeg")
        return [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.lower().endswith(ext)]

    def message_files(self, folder):
        return [os.path.join(folder, f) for f in sorted(os.listdir(folder))
                if os.path.isfile(os.path.join(folder, f))]

    def update_dirs(self):
        for kind, folder, files in [("cover", self.cover_dir, self.image_files),
                                    ("msg", self.msg_dir, self.message_files)]:
            n = len(files(folder)) if os.path.isdir(folder) else 0
            self.dir_labels[kind].configure(text=f"{folder}  ({n} plików)")

    def choose_dir(self, kind):
        folder = filedialog.askdirectory(initialdir=self.cover_dir if kind == "cover" else self.msg_dir)
        if folder:
            if kind == "cover":
                self.cover_dir = folder
            else:
                self.msg_dir = folder
            self.update_dirs()

    def stop_batch(self):
        self.stop = True

    def fill_batch(self, rows):
        for w in self.btable.winfo_children():
            w.destroy()
        heads = ["Obraz", "Rozmiar", "Pojemność [B]", "Zmieściło się", "Poprawny odczyt", "Średni PSNR",
                 "Min. PSNR"]
        widths = [220, 85, 100, 100, 115, 95, 80]
        for j, (h, w) in enumerate(zip(heads, widths)):
            ctk.CTkLabel(self.btable, text=h, width=w, anchor="w" if j == 0 else "e", text_color=MUTED,
                         font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=j, padx=6, pady=(10, 4))
        if not rows:
            ctk.CTkLabel(self.btable, text="Kliknij \"Uruchom test\".", text_color=MUTED).grid(
                row=1, column=0, columnspan=7, pady=30)
            return
        for i, r in enumerate(rows, start=1):
            for j, v in enumerate(r):
                color = ("gray10", "gray90")
                if j == 4:
                    color = "#2e9d5b" if v.split(" / ")[0] == v.split(" / ")[1] else "#d9534f"
                ctk.CTkLabel(self.btable, text=v, width=widths[j], anchor="w" if j == 0 else "e",
                             text_color=color).grid(row=i, column=j, padx=6, pady=3)

    def run_batch(self):
        if not os.path.isdir(self.cover_dir) or not os.path.isdir(self.msg_dir):
            messagebox.showwarning("Brak danych", "Wybierz istniejące foldery z obrazami i wiadomościami.")
            return
        covers = self.image_files(self.cover_dir)
        messages = [read_file(f) for f in self.message_files(self.msg_dir)]
        if not covers or not messages:
            messagebox.showwarning("Brak danych", "Foldery nie zawierają obrazów lub wiadomości.")
            return
        name, module, fixed, _ = self.current()
        try:
            p = self.params(fixed)
        except ValueError:
            messagebox.showerror("Błąd", "Klucz musi być liczbą całkowitą.")
            return

        self.stop = False
        self.run_btn.configure(state="disabled")
        total = len(covers) * len(messages)
        done, fits, ok, psnrs, rows = 0, 0, 0, [], []
        start = time.time()
        for path in covers:
            cover = load_image(path)
            cap = module.capacity_bits(cover, **p)
            img_fits, img_ok, img_psnr = 0, 0, []
            for data in messages:
                if self.stop:
                    break
                bits = message_to_bits(data)
                if len(bits) <= cap:
                    img_fits += 1
                    stego, _ = module.embed(cover, bits, **p)
                    if module.extract(stego, **p) == data:
                        img_ok += 1
                    img_psnr.append(psnr(cover, stego))
                done += 1
                self.batch_bar.set(done / total)
                self.batch_info.configure(text=f"{done} / {total}")
                self.update()
            h, w = cover.shape
            rows.append((os.path.basename(path), f"{w} x {h}", f"{max(0, (cap - HEADER_BITS) // 8):,}".replace(",", " "),
                         f"{img_fits} / {len(messages)}", f"{img_ok} / {img_fits}",
                         f"{np.mean(img_psnr):.2f}" if img_psnr else "-",
                         f"{min(img_psnr):.2f}" if img_psnr else "-"))
            fits += img_fits
            ok += img_ok
            psnrs += [x for x in img_psnr if np.isfinite(x)]
            if self.stop:
                break

        self.run_btn.configure(state="normal")
        self.bmetric["all"].configure(text=str(done))
        self.bmetric["fits"].configure(text=str(fits))
        self.bmetric["ok"].configure(text=f"{ok} / {fits}", text_color="#2e9d5b" if ok == fits else "#d9534f")
        self.bmetric["psnr"].configure(text=f"{np.mean(psnrs):.2f}" if psnrs else "-")
        self.bmetric["time"].configure(text=f"{time.time() - start:.1f}")
        self.fill_batch(rows)
        self.status.configure(text=f"Test {'przerwany' if self.stop else 'zakończony'}: {name}, "
                                   f"{ok} z {fits} poprawnych odczytów")

    # ---------- pomocnicze ----------
    def show(self, name, img, resample=Image.LANCZOS):
        lab = self.views[name]
        if img is None:
            lab.configure(image=blank(), text="brak obrazu")
            return
        lab.configure(image=fit(Image.fromarray(img), resample=resample), text="")

    def busy(self, text):
        self.configure(cursor="watch" if text else "")
        if text:
            self.status.configure(text=text)
        self.update()

    def show_help(self):
        win = ctk.CTkToplevel(self)
        win.title("Pomoc")
        win.geometry("780x640")
        txt = ctk.CTkTextbox(win, wrap="word", font=ctk.CTkFont(size=14))
        txt.pack(fill="both", expand=True, padx=12, pady=12)
        txt.insert("1.0", HELP)
        txt.configure(state="disabled")
        win.after(200, win.lift)


if __name__ == "__main__":
    ctk.set_appearance_mode("light")
    App().mainloop()
