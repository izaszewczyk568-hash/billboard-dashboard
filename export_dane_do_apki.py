# -*- coding: utf-8 -*-
"""
Eksport danych rocznych do aplikacji Streamlit.

Wklej / uruchom ten skrypt w Colab PO wykonaniu analiz, kiedy w pamięci istnieją:
- baza_wszystkie_cala_populacja
- baza_wszystkie_rasa
- baza_top_gatunki_cala_populacja
- baza_top_gatunki_rasa

Jeżeli masz inne nazwy ramek, zmień je w sekcji RAMKI_DO_EKSPORTU.
"""

import os
import pandas as pd

FOLDER_PRACY = "/content/drive/MyDrive/Analityk danych /studia Ug/Semestr 2/Praca sem2"
OUTPUT_DIR = f"{FOLDER_PRACY}/Analiza_IZA_4_06/17_wielki_skan_korelacji_wszystko_ze_wszystkim"
os.makedirs(OUTPUT_DIR, exist_ok=True)

RAMKI_DO_EKSPORTU = []

# Wszystkie gatunki razem — cała populacja
if "baza_wszystkie_cala_populacja" in globals():
    tmp = baza_wszystkie_cala_populacja.copy()
    tmp["zakres_bazy"] = "wszystkie_gatunki_razem"
    tmp["grupa_ekonomiczna"] = "cała_populacja"
    tmp["gatunek"] = "wszystkie"
    RAMKI_DO_EKSPORTU.append(tmp)

# Wszystkie gatunki razem — dane rasowe
if "baza_wszystkie_rasa" in globals():
    for grupa in ["biali", "czarni"]:
        tmp = baza_wszystkie_rasa.copy()
        tmp["zakres_bazy"] = "wszystkie_gatunki_razem"
        tmp["grupa_ekonomiczna"] = grupa
        tmp["gatunek"] = "wszystkie"
        RAMKI_DO_EKSPORTU.append(tmp)

# Top gatunki osobno — cała populacja
if "baza_top_gatunki_cala_populacja" in globals():
    tmp = baza_top_gatunki_cala_populacja.copy()
    tmp["zakres_bazy"] = "top_gatunki_osobno"
    tmp["grupa_ekonomiczna"] = "cała_populacja"
    if "gatunek_czysty" in tmp.columns:
        tmp["gatunek"] = tmp["gatunek_czysty"]
    RAMKI_DO_EKSPORTU.append(tmp)

# Top gatunki osobno — dane rasowe
if "baza_top_gatunki_rasa" in globals():
    for grupa in ["biali", "czarni"]:
        tmp = baza_top_gatunki_rasa.copy()
        tmp["zakres_bazy"] = "top_gatunki_osobno"
        tmp["grupa_ekonomiczna"] = grupa
        if "gatunek_czysty" in tmp.columns:
            tmp["gatunek"] = tmp["gatunek_czysty"]
        RAMKI_DO_EKSPORTU.append(tmp)

if len(RAMKI_DO_EKSPORTU) == 0:
    raise ValueError(
        "Nie znaleziono ramek do eksportu. Uruchom najpierw blok wielkiego skanu korelacji albo dopasuj nazwy ramek w RAMKI_DO_EKSPORTU."
    )

# Łączymy z zachowaniem wszystkich kolumn.
dane_do_apki = pd.concat(RAMKI_DO_EKSPORTU, ignore_index=True, sort=False)

# Porządkujemy podstawowe kolumny na początek.
kolumny_pierwsze = [c for c in ["zakres_bazy", "grupa_ekonomiczna", "gatunek", "rok", "dekada", "liczba_piosenek"] if c in dane_do_apki.columns]
pozostale = [c for c in dane_do_apki.columns if c not in kolumny_pierwsze]
dane_do_apki = dane_do_apki[kolumny_pierwsze + pozostale]

OUT_CSV = f"{OUTPUT_DIR}/dane_roczne_do_apki_streamlit.csv"
dane_do_apki.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

print("Zapisano dane roczne do aplikacji:")
print(OUT_CSV)
print("Liczba wierszy:", len(dane_do_apki))
print("Liczba kolumn:", len(dane_do_apki.columns))
