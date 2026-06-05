# -*- coding: utf-8 -*-
"""
Eksplorator korelacji: ekonomia × teksty piosenek Billboard 1960–2019

Uruchomienie lokalnie:
    streamlit run app.py

Dane wejściowe:
1. Excel z wynikami korelacji, np. wielki_skan_korelacji_wszystko_ze_wszystkim.xlsx
2. Opcjonalnie CSV z danymi rocznymi do trendów, generowany przez export_dane_do_apki.py
"""

import io
import os
import re
import textwrap
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------
# KONFIGURACJA STRONY
# ------------------------------------------------------------

st.set_page_config(
    page_title="Eksplorator korelacji Billboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------
# STAŁE I SŁOWNIKI
# ------------------------------------------------------------

WYMAGANE_KOLUMNY_KORELACJI = [
    "poziom",
    "zakres_bazy",
    "grupa_ekonomiczna",
    "gatunek",
    "dekada",
    "zmienna_ekonomiczna",
    "zmienna_tekstowa",
    "n_lat",
    "pearson_r",
    "pearson_p_fdr",
    "pearson_istotne_fdr_0_05",
    "spearman_rho",
    "spearman_p_fdr",
    "spearman_istotne_fdr_0_05",
    "ten_sam_kierunek",
    "abs_pearson",
    "abs_spearman",
]

ETYKIETY_ZMIENNYCH = {
    # ekonomia — cała populacja
    "bezrobocie_proc": "bezrobocie",
    "ubóstwo_proc": "ubóstwo",
    "realny_pkb_per_capita": "realny PKB per capita",
    "oczekiwana_długość_życia": "oczekiwana długość życia",
    "umieralność_niemowląt": "umieralność niemowląt",
    "dzietność": "dzietność",
    "populacja_miejska_proc": "udział populacji miejskiej",
    # ekonomia — biali
    "bezrobocie_white": "bezrobocie — biała populacja",
    "ubóstwo_white": "ubóstwo — biała populacja",
    "długość_życia_white": "długość życia — biała populacja",
    "umieralność_niemowląt_white": "umieralność niemowląt — biała populacja",
    # ekonomia — czarni
    "bezrobocie_black": "bezrobocie — czarna populacja",
    "ubóstwo_black": "ubóstwo — czarna populacja",
    "długość_życia_black": "długość życia — czarna populacja",
    "umieralność_niemowląt_black": "umieralność niemowląt — czarna populacja",
    # różnice rasowe
    "bezrobocie_różnica_black_minus_white": "różnica bezrobocia Black–White",
    "ubóstwo_różnica_black_minus_white": "różnica ubóstwa Black–White",
    "długość_życia_różnica_white_minus_black": "różnica długości życia White–Black",
    "umieralność_niemowląt_różnica_black_minus_white": "różnica umieralności niemowląt Black–White",
    # VADER
    "vader_wynik": "ogólny sentyment VADER",
    "vader_negatywny": "negatywny sentyment VADER",
    "vader_neutralny": "neutralny sentyment VADER",
    "vader_pozytywny": "pozytywny sentyment VADER",
    # NRC
    "nrc_pozytywne_udzial": "udział słów pozytywnych NRC",
    "nrc_negatywne_udzial": "udział słów negatywnych NRC",
    "nrc_radość_udzial": "udział słów radości NRC",
    "nrc_smutek_udzial": "udział słów smutku NRC",
    "nrc_strach_udzial": "udział słów strachu NRC",
    "nrc_złość_udzial": "udział słów złości NRC",
    "nrc_wstręt_udzial": "udział słów wstrętu NRC",
    "nrc_zaskoczenie_udzial": "udział słów zaskoczenia NRC",
    "nrc_zaufanie_udzial": "udział słów zaufania NRC",
    "nrc_oczekiwanie_udzial": "udział słów oczekiwania NRC",
    # Empath
    "empath_pieniądze": "temat pieniędzy",
    "empath_praca": "temat pracy",
    "empath_biznes": "temat biznesu",
    "empath_przemoc": "temat przemocy",
    "empath_śmierć": "temat śmierci",
    "empath_miłość": "temat miłości",
    "empath_osiągnięcia": "temat osiągnięć",
    "empath_smutek": "temat smutku",
    "empath_radość": "temat radości",
    "empath_strach": "temat strachu",
    "empath_złość": "temat złości",
    "empath_wojna": "temat wojny",
    "empath_zdrowie": "temat zdrowia",
    "empath_muzyka": "temat muzyki",
    # słownik historyczny
    "hist_narkotyki_przestepczosc_i_war_on_drugs_obecne": "narkotyki, przestępczość i War on Drugs",
    "hist_bieda_praca_nierownosci_i_bezrobocie_obecne": "bieda, praca, nierówności i bezrobocie",
    "hist_miasto_getto_i_ulica_obecne": "miasto, getto i ulica",
    "hist_policja_wiezienie_i_kontrola_panstwa_obecne": "policja, więzienie i kontrola państwa",
    "hist_ruch_praw_obywatelskich_rasa_i_black_power_obecne": "prawa obywatelskie, rasa i Black Power",
    "hist_wojna_wojsko_pobor_i_zimna_wojna_obecne": "wojna, wojsko, pobór i zimna wojna",
    "hist_protest_bunt_i_ruchy_spoleczne_obecne": "protest, bunt i ruchy społeczne",
    "hist_9_11_terroryzm_i_war_on_terror_obecne": "9/11, terroryzm i War on Terror",
    "hist_feminizm_i_role_plciowe_obecne": "feminizm i role płciowe",
}

KONTEKST_DEKAD = pd.DataFrame(
    [
        {
            "dekada": "1960s",
            "kontekst_historyczny": "Ruch praw obywatelskich, protesty społeczne, wojna w Wietnamie, kontrkultura.",
            "kontekst_muzyczny": "Motown, soul, folk protest song, rock i silna rola muzyki jako komentarza społecznego.",
        },
        {
            "dekada": "1970s",
            "kontekst_historyczny": "Stagflacja, kryzys naftowy, skutki wojny w Wietnamie, napięcia społeczne i miejskie.",
            "kontekst_muzyczny": "Disco, funk, soul, singer-songwriterzy, rozwój tematów miejskich i społecznych.",
        },
        {
            "dekada": "1980s",
            "kontekst_historyczny": "Reaganomics, War on Drugs, wzrost nierówności, debaty o przestępczości i polityce miejskiej.",
            "kontekst_muzyczny": "MTV, pop, rock, R&B oraz początki komercyjnej widoczności hip-hopu.",
        },
        {
            "dekada": "1990s",
            "kontekst_historyczny": "Mainstreamizacja hip-hopu, debaty o przestępczości, welfare reform, napięcia rasowe i miejskie.",
            "kontekst_muzyczny": "Hip-hop i R&B wchodzą do mainstreamu; silniejsze narracje ulicy, statusu, pieniędzy i przemocy.",
        },
        {
            "dekada": "2000s",
            "kontekst_historyczny": "9/11, War on Terror, cyfryzacja, kryzys finansowy 2008, zmiany rynku muzycznego.",
            "kontekst_muzyczny": "Dominacja popu, R&B, hip-hopu i cyfrowej dystrybucji; zmiana języka hitów.",
        },
        {
            "dekada": "2010s",
            "kontekst_historyczny": "Streaming, Black Lives Matter, skutki kryzysu 2008, wzrost widoczności nierówności społecznych.",
            "kontekst_muzyczny": "Trap i hip-hop silnie wpływają na mainstream; wzrost tematów tożsamości, statusu i konfliktów społecznych.",
        },
    ]
)

# ------------------------------------------------------------
# FUNKCJE POMOCNICZE
# ------------------------------------------------------------


def etykieta_zmiennej(zmienna: str) -> str:
    return ETYKIETY_ZMIENNYCH.get(str(zmienna), str(zmienna).replace("_", " "))


def typ_zmiennej_tekstowej(zmienna: str) -> str:
    z = str(zmienna)
    if z.startswith("vader"):
        return "VADER"
    if z.startswith("nrc"):
        return "NRC"
    if z.startswith("empath"):
        return "Empath"
    if z.startswith("hist"):
        return "słownik historyczny"
    return "inne"


def typ_zmiennej_ekonomicznej(zmienna: str) -> str:
    z = str(zmienna).lower()
    if "bezroboc" in z:
        return "bezrobocie"
    if "ubóst" in z or "ubost" in z or "poverty" in z:
        return "ubóstwo"
    if "pkb" in z or "gdp" in z:
        return "PKB"
    if "długość" in z or "dlugosc" in z or "life" in z:
        return "długość życia"
    if "niemowl" in z or "infant" in z:
        return "umieralność niemowląt"
    if "miejska" in z or "urban" in z:
        return "urbanizacja"
    if "dziet" in z or "fertility" in z:
        return "dzietność"
    if "różnica" in z or "roznica" in z or "minus" in z:
        return "różnice rasowe"
    return "inne"


def klasyfikuj_sile(r: float) -> str:
    if pd.isna(r):
        return "brak danych"
    r_abs = abs(float(r))
    if r_abs >= 0.70:
        return "bardzo silna"
    if r_abs >= 0.50:
        return "silna"
    if r_abs >= 0.30:
        return "umiarkowana"
    if r_abs >= 0.10:
        return "słaba"
    return "bardzo słaba"


def formatuj_p(p: float) -> str:
    if pd.isna(p):
        return "brak danych"
    if p < 0.001:
        return "< 0.001"
    return f"{p:.4f}"


def z_score(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    std = s.std()
    if pd.isna(std) or std == 0:
        return s * 0
    return (s - s.mean()) / std


def normalizuj_bool(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.upper().isin(["TRUE", "1", "TAK", "YES"])


def przygotuj_korelacje(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()

    for col in WYMAGANE_KOLUMNY_KORELACJI:
        if col not in df.columns:
            # brakujące kolumny nie zawsze blokują aplikację, ale ważne statusy tak
            if col in ["pearson_istotne_fdr_0_05", "spearman_istotne_fdr_0_05", "ten_sam_kierunek"]:
                df[col] = False
            else:
                df[col] = np.nan

    bool_cols = [
        "pearson_istotne_fdr_0_05",
        "spearman_istotne_fdr_0_05",
        "ten_sam_kierunek",
        "pearson_silny_lub_bardzo_silny",
        "spearman_silny_lub_bardzo_silny",
    ]
    for col in bool_cols:
        if col in df.columns:
            df[col] = normalizuj_bool(df[col])

    num_cols = [
        "n_lat",
        "pearson_r",
        "pearson_p",
        "pearson_p_fdr",
        "spearman_rho",
        "spearman_p",
        "spearman_p_fdr",
        "abs_pearson",
        "abs_spearman",
    ]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "abs_pearson" not in df.columns or df["abs_pearson"].isna().all():
        df["abs_pearson"] = df["pearson_r"].abs()
    if "abs_spearman" not in df.columns or df["abs_spearman"].isna().all():
        df["abs_spearman"] = df["spearman_rho"].abs()

    df["najwieksza_sila"] = df[["abs_pearson", "abs_spearman"]].max(axis=1)
    df["typ_tekstowy"] = df["zmienna_tekstowa"].apply(typ_zmiennej_tekstowej)
    df["typ_ekonomiczny"] = df["zmienna_ekonomiczna"].apply(typ_zmiennej_ekonomicznej)
    df["zmienna_ekonomiczna_label"] = df["zmienna_ekonomiczna"].apply(etykieta_zmiennej)
    df["zmienna_tekstowa_label"] = df["zmienna_tekstowa"].apply(etykieta_zmiennej)

    df["status_statystyczny"] = df.apply(status_statystyczny, axis=1)
    df["uzasadnienie_statystyczne"] = df.apply(uzasadnienie_statystyczne, axis=1)
    df["uzasadnienie_merytoryczne"] = df.apply(uzasadnienie_merytoryczne, axis=1)
    return df


def status_statystyczny(row: pd.Series) -> str:
    pearson_ok = bool(row.get("pearson_istotne_fdr_0_05", False))
    spearman_ok = bool(row.get("spearman_istotne_fdr_0_05", False))
    same_dir = bool(row.get("ten_sam_kierunek", False))
    p_strong = abs(row.get("pearson_r", np.nan)) >= 0.50
    s_strong = abs(row.get("spearman_rho", np.nan)) >= 0.50
    n = row.get("n_lat", np.nan)

    if pearson_ok and spearman_ok and same_dir and p_strong and s_strong and n >= 10:
        return "mocny statystycznie"
    if (pearson_ok or spearman_ok) and same_dir and (p_strong or s_strong):
        return "ciekawy, ale ostrożnie"
    if n < 10 or not same_dir:
        return "niestabilny / eksploracyjny"
    return "słaby statystycznie"


def uzasadnienie_statystyczne(row: pd.Series) -> str:
    elementy = []
    if bool(row.get("pearson_istotne_fdr_0_05", False)):
        elementy.append("Pearson jest istotny po korekcie FDR")
    else:
        elementy.append("Pearson nie jest istotny po korekcie FDR")

    if bool(row.get("spearman_istotne_fdr_0_05", False)):
        elementy.append("Spearman jest istotny po korekcie FDR")
    else:
        elementy.append("Spearman nie jest istotny po korekcie FDR")

    if bool(row.get("ten_sam_kierunek", False)):
        elementy.append("obie metody wskazują ten sam kierunek zależności")
    else:
        elementy.append("Pearson i Spearman nie wskazują spójnego kierunku")

    p_strength = klasyfikuj_sile(row.get("pearson_r", np.nan))
    s_strength = klasyfikuj_sile(row.get("spearman_rho", np.nan))
    elementy.append(f"siła Pearsona: {p_strength}, siła Spearmana: {s_strength}")

    if row.get("poziom") == "per_dekada":
        elementy.append("wynik per dekada należy traktować eksploracyjnie, bo liczba lat jest ograniczona")

    return "; ".join(elementy) + "."


def uzasadnienie_merytoryczne(row: pd.Series) -> str:
    econ = str(row.get("zmienna_ekonomiczna", "")).lower()
    text = str(row.get("zmienna_tekstowa", "")).lower()
    gatunek = str(row.get("gatunek", "")).lower()
    group = str(row.get("grupa_ekonomiczna", "")).lower()

    if any(k in econ for k in ["ubóst", "ubost", "bezroboc"]):
        if any(k in text for k in ["pienią", "pieniad", "praca", "bieda", "nierown", "nierówn", "smutek", "złość", "zlosc", "negatyw"]):
            return (
                "Połączenie jest merytorycznie uzasadnione, bo wskaźnik ekonomiczny dotyczy sytuacji materialnej, "
                "a metryka tekstowa odnosi się do pracy, pieniędzy, trudności społecznych albo negatywnych emocji."
            )

    if any(k in econ for k in ["miejska", "urban"]):
        if any(k in text for k in ["miasto", "getto", "ulica", "narkotyki", "przestep", "przestęp", "policja", "wiezienie", "więzienie", "przemoc"]):
            return (
                "Połączenie ma wysoką wartość interpretacyjną, bo urbanizacja może współwystępować z tematami miasta, "
                "ulicy, przestępczości, policji i kontroli społecznej w tekstach."
            )

    if "hip" in gatunek and any(k in text for k in ["narkotyki", "przestep", "przestęp", "policja", "wiezienie", "więzienie", "miasto", "getto", "ulica", "war_on_drugs", "war on drugs"]):
        return (
            "Wynik jest merytorycznie istotny dla hip-hopu, ponieważ wybrana metryka tekstowa odnosi się do tematów "
            "silnie osadzonych w historii gatunku i kontekście społecznym USA."
        )

    if any(k in econ for k in ["pkb", "gdp", "długość", "dlugosc", "niemowl", "life", "infant"]):
        if any(k in text for k in ["radość", "radosc", "pozytyw", "miłość", "milosc", "zaskoczenie"]):
            return (
                "Wynik może być statystycznie silny, ale merytorycznie wymaga ostrożności. Taka para może odzwierciedlać "
                "długookresową zmianę epoki, języka i gatunków muzycznych, a nie bezpośredni związek przyczynowy."
            )

    if row.get("poziom") == "per_dekada":
        return (
            "Wynik może wskazywać ciekawy trop dla konkretnej dekady, ale jego znaczenie merytoryczne jest ograniczone przez małą liczbę lat."
        )

    return (
        "Interpretacja wymaga sprawdzenia kontekstu. Jeżeli para zmiennych nie ma jasnego związku teoretycznego, "
        "wynik należy traktować jako eksploracyjny."
    )


def kierunek_opis(row: pd.Series) -> str:
    r = row.get("spearman_rho", np.nan)
    if pd.isna(r):
        r = row.get("pearson_r", np.nan)
    if pd.isna(r):
        return "Brak danych o kierunku."
    if r > 0:
        return "Gdy wskaźnik ekonomiczny rośnie, metryka tekstowa zwykle również rośnie."
    if r < 0:
        return "Gdy wskaźnik ekonomiczny rośnie, metryka tekstowa zwykle spada."
    return "Nie widać kierunku zależności."


def znajdz_wiersze_trendu(trendy: pd.DataFrame, row: pd.Series) -> pd.DataFrame:
    if trendy is None or len(trendy) == 0:
        return pd.DataFrame()
    dane = trendy.copy()

    # Najważniejsze filtry zgodne z tabelą korelacji.
    for col in ["zakres_bazy", "grupa_ekonomiczna", "gatunek"]:
        if col in dane.columns and col in row.index:
            dane = dane[dane[col].astype(str) == str(row[col])]

    if row.get("poziom") == "per_dekada" and "dekada" in dane.columns:
        dane = dane[dane["dekada"].astype(str) == str(row.get("dekada"))]

    return dane


def wczytaj_domyslny_excel() -> Optional[bytes]:
    for candidate in [
        "example_data/wielki_skan_korelacji_wszystko_ze_wszystkim.xlsx",
        "wielki_skan_korelacji_wszystko_ze_wszystkim.xlsx",
    ]:
        if os.path.exists(candidate):
            with open(candidate, "rb") as f:
                return f.read()
    return None


@st.cache_data(show_spinner=False)
def load_excel(file_bytes: bytes, sheet_name: str = "wszystkie_korelacje") -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name)


@st.cache_data(show_spinner=False)
def load_trends_csv(file_bytes: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(file_bytes))


# ------------------------------------------------------------
# SIDEBAR: WCZYTYWANIE DANYCH
# ------------------------------------------------------------

st.title("Eksplorator korelacji: ekonomia × teksty piosenek")
st.caption("Narzędzie do eksploracji korelacji między wskaźnikami ekonomiczno-społecznymi a metrykami tekstów piosenek Billboard 1960–2019.")

with st.sidebar:
    st.header("Dane")
    uploaded_excel = st.file_uploader(
        "Excel z wynikami korelacji",
        type=["xlsx"],
        help="Najlepiej: wielki_skan_korelacji_wszystko_ze_wszystkim.xlsx",
    )

    sheet_name = st.selectbox(
        "Arkusz z korelacjami",
        ["wszystkie_korelacje", "final_2x_true_silne", "top_100", "calosc_okresu", "per_dekada", "top_gatunki_osobno"],
        index=0,
    )

    uploaded_trends = st.file_uploader(
        "Opcjonalnie: CSV z danymi rocznymi do wykresów trendu",
        type=["csv"],
        help="Plik generowany przez export_dane_do_apki.py. Bez niego aplikacja pokaże ranking, heatmapę i ocenę wyników, ale nie pełne trendy.",
    )

# Wczytanie Excela
if uploaded_excel is not None:
    excel_bytes = uploaded_excel.read()
else:
    excel_bytes = wczytaj_domyslny_excel()

if excel_bytes is None:
    st.info("Wgraj plik Excel z korelacjami, żeby rozpocząć analizę.")
    st.stop()

try:
    korelacje = przygotuj_korelacje(load_excel(excel_bytes, sheet_name=sheet_name))
except Exception as e:
    st.error(f"Nie udało się wczytać arkusza `{sheet_name}`. Szczegóły: {e}")
    st.stop()

# Wczytanie trendów
trendy = None
if uploaded_trends is not None:
    try:
        trendy = load_trends_csv(uploaded_trends.read())
        trendy.columns = trendy.columns.astype(str).str.strip()
    except Exception as e:
        st.warning(f"Nie udało się wczytać CSV z trendami: {e}")

# ------------------------------------------------------------
# FILTRY
# ------------------------------------------------------------

with st.sidebar:
    st.header("Filtry")

    poziomy = sorted(korelacje["poziom"].dropna().astype(str).unique().tolist())
    zakresy = sorted(korelacje["zakres_bazy"].dropna().astype(str).unique().tolist())
    grupy = sorted(korelacje["grupa_ekonomiczna"].dropna().astype(str).unique().tolist())
    gatunki = sorted(korelacje["gatunek"].dropna().astype(str).unique().tolist())
    dekady = sorted(korelacje["dekada"].dropna().astype(str).unique().tolist())

    wybrane_poziomy = st.multiselect("Poziom analizy", poziomy, default=poziomy)
    wybrane_zakresy = st.multiselect("Zakres bazy", zakresy, default=zakresy)
    wybrane_grupy = st.multiselect("Grupa ekonomiczna", grupy, default=grupy)
    wybrane_gatunki = st.multiselect("Gatunek", gatunki, default=gatunki)
    wybrane_dekady = st.multiselect("Dekada", dekady, default=dekady)

    typy_eko = sorted(korelacje["typ_ekonomiczny"].dropna().unique().tolist())
    typy_txt = sorted(korelacje["typ_tekstowy"].dropna().unique().tolist())
    wybrane_typy_eko = st.multiselect("Typ czynnika ekonomicznego", typy_eko, default=typy_eko)
    wybrane_typy_txt = st.multiselect("Typ metryki tekstowej", typy_txt, default=typy_txt)

    st.header("Jakość wyniku")
    tylko_pearson_true = st.checkbox("Pearson istotny po FDR", value=False)
    tylko_spearman_true = st.checkbox("Spearman istotny po FDR", value=False)
    tylko_2x_true = st.checkbox("Pearson i Spearman istotne po FDR", value=True)
    tylko_ten_sam_kierunek = st.checkbox("Pearson i Spearman mają ten sam kierunek", value=True)
    prog_sily = st.slider("Minimalna siła korelacji", 0.0, 1.0, 0.50, 0.05)
    min_n = st.slider("Minimalna liczba lat", 3, 60, 10, 1)

    metryka_rankingu = st.radio("Metryka rankingu", ["najwieksza_sila", "abs_spearman", "abs_pearson"], index=0)

# Filtrowanie
f = korelacje.copy()
f = f[f["poziom"].astype(str).isin(wybrane_poziomy)]
f = f[f["zakres_bazy"].astype(str).isin(wybrane_zakresy)]
f = f[f["grupa_ekonomiczna"].astype(str).isin(wybrane_grupy)]
f = f[f["gatunek"].astype(str).isin(wybrane_gatunki)]
f = f[f["dekada"].astype(str).isin(wybrane_dekady)]
f = f[f["typ_ekonomiczny"].isin(wybrane_typy_eko)]
f = f[f["typ_tekstowy"].isin(wybrane_typy_txt)]
f = f[f["n_lat"].fillna(0) >= min_n]

if tylko_2x_true:
    f = f[(f["pearson_istotne_fdr_0_05"]) & (f["spearman_istotne_fdr_0_05"])]
else:
    if tylko_pearson_true:
        f = f[f["pearson_istotne_fdr_0_05"]]
    if tylko_spearman_true:
        f = f[f["spearman_istotne_fdr_0_05"]]

if tylko_ten_sam_kierunek:
    f = f[f["ten_sam_kierunek"]]

f = f[(f["abs_pearson"] >= prog_sily) | (f["abs_spearman"] >= prog_sily)]
f = f.sort_values(metryka_rankingu, ascending=False).reset_index(drop=True)

# ------------------------------------------------------------
# GÓRNE METRYKI
# ------------------------------------------------------------

m1, m2, m3, m4 = st.columns(4)
m1.metric("Wyniki po filtrach", len(f))
m2.metric("Wyniki mocne statystycznie", int((f["status_statystyczny"] == "mocny statystycznie").sum()))
m3.metric("Średnia największa siła", f["najwieksza_sila"].mean().round(3) if len(f) else 0)
m4.metric("Maksymalna korelacja", f["najwieksza_sila"].max().round(3) if len(f) else 0)

if len(f) == 0:
    st.warning("Brak wyników po zastosowaniu filtrów. Poluzuj próg siły korelacji, istotność FDR albo minimalną liczbę lat.")
    st.stop()

# ------------------------------------------------------------
# UKŁAD GŁÓWNY
# ------------------------------------------------------------

tab_ranking, tab_matrix, tab_detail, tab_timeline = st.tabs(
    ["Ranking wyników", "Macierz korelacji", "Szczegóły wybranej pary", "Kontekst historyczny"]
)

# ------------------------------------------------------------
# TAB 1: RANKING
# ------------------------------------------------------------

with tab_ranking:
    st.subheader("Ranking korelacji po filtrach")
    st.write(
        "Tabela pokazuje pary zmiennych spełniające aktualne filtry. Przy wielu wybranych czynnikach aplikacja tworzy wszystkie pary ekonomia × tekst i porządkuje je według siły korelacji."
    )

    pokaz = f.copy()
    pokaz["para"] = pokaz["zmienna_ekonomiczna_label"] + " ↔ " + pokaz["zmienna_tekstowa_label"]
    kolumny_pokaz = [
        "poziom",
        "zakres_bazy",
        "grupa_ekonomiczna",
        "gatunek",
        "dekada",
        "para",
        "n_lat",
        "pearson_r",
        "pearson_p_fdr",
        "spearman_rho",
        "spearman_p_fdr",
        "ten_sam_kierunek",
        "status_statystyczny",
        "typ_ekonomiczny",
        "typ_tekstowy",
    ]
    st.dataframe(
        pokaz[kolumny_pokaz].head(500),
        use_container_width=True,
        hide_index=True,
    )

    csv = pokaz.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Pobierz przefiltrowane wyniki CSV",
        data=csv,
        file_name="przefiltrowane_korelacje.csv",
        mime="text/csv",
    )

# ------------------------------------------------------------
# TAB 2: MACIERZ
# ------------------------------------------------------------

with tab_matrix:
    st.subheader("Macierz korelacji dla aktualnego wyboru")
    st.write("Macierz jest najlepszym widokiem, gdy wybierasz wiele czynników naraz. Kliknięcie konkretnej pary analizuj w zakładce szczegółów.")

    metric = st.selectbox("Wartość w macierzy", ["spearman_rho", "pearson_r", "najwieksza_sila"], index=0)
    top_n_matrix = st.slider("Maksymalna liczba par w macierzy", 5, 60, 30, 5)

    matrix_data = f.head(top_n_matrix).copy()
    matrix_data["ekonomia"] = matrix_data["zmienna_ekonomiczna_label"]
    matrix_data["tekst"] = matrix_data["zmienna_tekstowa_label"]

    pivot = matrix_data.pivot_table(
        index="ekonomia",
        columns="tekst",
        values=metric,
        aggfunc="mean",
    )

    fig = px.imshow(
        pivot,
        color_continuous_scale="RdBu_r",
        zmin=-1 if metric != "najwieksza_sila" else 0,
        zmax=1,
        aspect="auto",
        labels={"color": metric},
        title="Macierz korelacji dla wybranych filtrów",
    )
    fig.update_layout(height=650, margin=dict(l=20, r=20, t=60, b=20))
    st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------
# TAB 3: SZCZEGÓŁY
# ------------------------------------------------------------

with tab_detail:
    st.subheader("Szczegóły wybranej pary")

    selectable = f.copy()
    selectable["label"] = selectable.apply(
        lambda r: f"{r['poziom']} | {r['zakres_bazy']} | {r['grupa_ekonomiczna']} | {r['gatunek']} | {r['dekada']} | {r['zmienna_ekonomiczna_label']} ↔ {r['zmienna_tekstowa_label']}",
        axis=1,
    )

    selected_label = st.selectbox("Wybierz parę do interpretacji", selectable["label"].tolist())
    row = selectable[selectable["label"] == selected_label].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pearson r", f"{row['pearson_r']:.3f}", f"FDR {formatuj_p(row['pearson_p_fdr'])}")
    c2.metric("Spearman rho", f"{row['spearman_rho']:.3f}", f"FDR {formatuj_p(row['spearman_p_fdr'])}")
    c3.metric("Liczba lat", int(row["n_lat"]))
    c4.metric("Status", row["status_statystyczny"])

    st.markdown("### Interpretacja")
    st.write(kierunek_opis(row))

    with st.expander("Uzasadnienie statystyczne", expanded=True):
        st.write(row["uzasadnienie_statystyczne"])

    with st.expander("Uzasadnienie merytoryczne", expanded=True):
        st.write(row["uzasadnienie_merytoryczne"])

    st.caption("Korelacja oznacza współzmienność. Nie jest dowodem wpływu jednej zmiennej na drugą.")

    # Wykres trendu, jeśli są dane roczne
    if trendy is not None and len(trendy) > 0:
        trend_rows = znajdz_wiersze_trendu(trendy, row)
        x = row["zmienna_ekonomiczna"]
        y = row["zmienna_tekstowa"]

        if len(trend_rows) > 0 and x in trend_rows.columns and y in trend_rows.columns:
            st.markdown("### Trend roczny")
            tryb = st.radio("Sposób prezentacji trendu", ["dwie osie z-score", "dwa osobne panele", "scatterplot"], horizontal=True)
            plot_df = trend_rows[["rok", "dekada", x, y]].dropna().copy()

            if tryb == "dwie osie z-score":
                plot_df[etykieta_zmiennej(x)] = z_score(plot_df[x])
                plot_df[etykieta_zmiennej(y)] = z_score(plot_df[y])
                long = plot_df.melt(
                    id_vars=["rok", "dekada"],
                    value_vars=[etykieta_zmiennej(x), etykieta_zmiennej(y)],
                    var_name="zmienna",
                    value_name="z-score",
                )
                fig = px.line(
                    long,
                    x="rok",
                    y="z-score",
                    color="zmienna",
                    markers=True,
                    title=f"Trend: {etykieta_zmiennej(x)} ↔ {etykieta_zmiennej(y)}",
                )
                fig.add_hline(y=0, line_dash="dash", line_color="gray")
                fig.update_xaxes(rangeslider_visible=True)
                fig.update_layout(height=550)
                st.plotly_chart(fig, use_container_width=True)

            elif tryb == "dwa osobne panele":
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=plot_df["rok"], y=plot_df[x], mode="lines+markers", name=etykieta_zmiennej(x), yaxis="y1"))
                fig.add_trace(go.Scatter(x=plot_df["rok"], y=plot_df[y], mode="lines+markers", name=etykieta_zmiennej(y), yaxis="y2"))
                fig.update_layout(
                    title=f"Trend roczny z osobnymi skalami: {etykieta_zmiennej(x)} i {etykieta_zmiennej(y)}",
                    xaxis=dict(title="Rok", rangeslider=dict(visible=True)),
                    yaxis=dict(title=etykieta_zmiennej(x)),
                    yaxis2=dict(title=etykieta_zmiennej(y), overlaying="y", side="right"),
                    height=550,
                )
                st.plotly_chart(fig, use_container_width=True)

            else:
                fig = px.scatter(
                    plot_df,
                    x=x,
                    y=y,
                    hover_data=["rok", "dekada"],
                    trendline="ols",
                    title=f"Relacja punktowa: {etykieta_zmiennej(x)} ↔ {etykieta_zmiennej(y)}",
                    labels={x: etykieta_zmiennej(x), y: etykieta_zmiennej(y)},
                )
                fig.update_layout(height=550)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Nie znaleziono danych rocznych dla tej pary. Wgraj CSV trendów albo sprawdź, czy plik trendów ma zgodne kolumny.")
    else:
        st.info("Wgraj CSV z danymi rocznymi, żeby zobaczyć wykres trendu i scatterplot.")

# ------------------------------------------------------------
# TAB 4: TIMELINE
# ------------------------------------------------------------

with tab_timeline:
    st.subheader("Kontekst historyczny według dekad")
    st.write(
        "Ta oś czasu pomaga interpretować korelacje jako element szerszych przemian społecznych, historycznych i gatunkowych."
    )

    for _, r in KONTEKST_DEKAD.iterrows():
        with st.expander(r["dekada"], expanded=False):
            st.markdown(f"**Kontekst historyczny:** {r['kontekst_historyczny']}")
            st.markdown(f"**Kontekst muzyczny:** {r['kontekst_muzyczny']}")

    st.markdown("### Jak używać kontekstu")
    st.write(
        "Jeżeli wynik dotyczy całego okresu, kontekst dekad pomaga sprawdzić, czy korelacja nie jest głównie efektem czasu. "
        "Jeżeli wynik dotyczy jednego gatunku, np. hip-hopu, warto zestawić go z momentem wejścia tego gatunku do mainstreamu. "
        "Wyniki per dekada należy traktować jako eksploracyjne, szczególnie gdy liczba lat jest mała."
    )
