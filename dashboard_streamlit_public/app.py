
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import seaborn as sns
from pathlib import Path

# ============================================
# KONFIGURACJA STRONY
# ============================================

st.set_page_config(
    page_title="Billboard, teksty piosenek i warunki ekonomiczne",
    page_icon="🎧",
    layout="wide"
)

# ============================================
# WCZYTANIE DANYCH
# ============================================

@st.cache_data
def wczytaj_dane():
    folder = Path(__file__).parent / "data"

    piosenki = pd.read_csv(folder / "piosenki_z_wynikami.csv")
    ekonomia = pd.read_csv(folder / "ekonomia.csv")

    piosenki.columns = piosenki.columns.astype(str).str.strip()
    ekonomia.columns = ekonomia.columns.astype(str).str.strip()

    piosenki["year"] = pd.to_numeric(piosenki["year"], errors="coerce")
    ekonomia["year"] = pd.to_numeric(ekonomia["year"], errors="coerce")

    piosenki = piosenki.dropna(subset=["year"]).copy()
    ekonomia = ekonomia.dropna(subset=["year"]).copy()

    piosenki["year"] = piosenki["year"].astype(int)
    ekonomia["year"] = ekonomia["year"].astype(int)

    piosenki["dekada"] = (piosenki["year"] // 10 * 10).astype(str) + "s"
    ekonomia["dekada"] = (ekonomia["year"] // 10 * 10).astype(str) + "s"

    if "genre" in piosenki.columns:
        piosenki["gatunek"] = (
            piosenki["genre"]
            .fillna("unknown")
            .astype(str)
            .str.lower()
            .str.strip()
            .str.replace(" ", "_", regex=False)
        )
    else:
        piosenki["gatunek"] = "unknown"

    return piosenki, ekonomia


df_piosenki, df_ekonomia = wczytaj_dane()

# ============================================
# SŁOWNIKI ETYKIET
# ============================================

ETYKIETY = {
    "year": "Rok",
    "dekada": "Dekada",

    "unemployment_rate": "Bezrobocie",
    "poverty_rate": "Ubóstwo",
    "real_gdp_per_capita": "Realne PKB per capita",
    "life_expectancy": "Oczekiwana długość życia",
    "infant_mortality_rate": "Umieralność niemowląt",
    "fertility_rate": "Dzietność",
    "urban_population_pct": "Populacja miejska",

    "vader_compound": "VADER: sentyment ogólny",
    "vader_neg": "VADER: negatywność",
    "vader_neu": "VADER: neutralność",
    "vader_pos": "VADER: pozytywność",

    "nrc_positive_ratio": "NRC: pozytywność",
    "nrc_negative_ratio": "NRC: negatywność",
    "nrc_joy_ratio": "NRC: radość",
    "nrc_sadness_ratio": "NRC: smutek",
    "nrc_fear_ratio": "NRC: strach",
    "nrc_anger_ratio": "NRC: złość",
    "nrc_disgust_ratio": "NRC: wstręt",
    "nrc_trust_ratio": "NRC: zaufanie",
    "nrc_surprise_ratio": "NRC: zaskoczenie",
    "nrc_anticipation_ratio": "NRC: oczekiwanie",

    "empath_money": "Empath: pieniądze",
    "empath_work": "Empath: praca",
    "empath_business": "Empath: biznes",
    "empath_achievement": "Empath: osiągnięcia",
    "empath_violence": "Empath: przemoc",
    "empath_death": "Empath: śmierć",
    "empath_war": "Empath: wojna",
    "empath_sadness": "Empath: smutek",
    "empath_joy": "Empath: radość",
    "empath_fear": "Empath: strach",
    "empath_anger": "Empath: złość",
    "empath_love": "Empath: miłość",
    "empath_party": "Empath: impreza",
    "empath_music": "Empath: muzyka",
    "empath_dance": "Empath: taniec",
    "empath_optimism": "Empath: optymizm",
    "empath_pain": "Empath: ból",
    "empath_health": "Empath: zdrowie",
}


def etykieta_zmiennej(kolumna):
    if kolumna in ETYKIETY:
        return ETYKIETY[kolumna]

    if kolumna.startswith("genre_share_"):
        nazwa = kolumna.replace("genre_share_", "").replace("_", " ")
        return f"Udział gatunku: {nazwa}"

    return kolumna.replace("_", " ")


# ============================================
# LISTY ZMIENNYCH
# ============================================

zmienne_ekonomiczne = [
    col for col in [
        "unemployment_rate",
        "poverty_rate",
        "real_gdp_per_capita",
        "life_expectancy",
        "infant_mortality_rate",
        "fertility_rate",
        "urban_population_pct",
    ]
    if col in df_ekonomia.columns
]

zmienne_vader = [
    col for col in df_piosenki.columns
    if col.startswith("vader_") and col != "vader_label"
]

zmienne_nrc = [
    col for col in df_piosenki.columns
    if col.startswith("nrc_") and col.endswith("_ratio")
]

zmienne_empath = [
    col for col in df_piosenki.columns
    if col.startswith("empath_")
]

wszystkie_gatunki = sorted(df_piosenki["gatunek"].dropna().unique())
zmienne_gatunki = [f"genre_share_{g}" for g in wszystkie_gatunki]

# ============================================
# FUNKCJE POMOCNICZE
# ============================================

def zscore(seria):
    std = seria.std()
    if std == 0 or pd.isna(std):
        return seria * 0
    return (seria - seria.mean()) / std


def sortuj_czas(df, kolumna_czasu):
    if kolumna_czasu == "dekada":
        df["_sort"] = df[kolumna_czasu].astype(str).str[:4].astype(int)
        df = df.sort_values("_sort").drop(columns="_sort")
    else:
        df = df.sort_values(kolumna_czasu)
    return df


def agreguj_dane(piosenki, ekonomia, poziom_czasu, gatunki_wybrane):
    if len(gatunki_wybrane) > 0:
        piosenki = piosenki[piosenki["gatunek"].isin(gatunki_wybrane)].copy()

    kolumna_czasu = "dekada" if poziom_czasu == "Dekady" else "year"

    metryki_tekstowe = zmienne_vader + zmienne_nrc + zmienne_empath
    metryki_tekstowe = [c for c in metryki_tekstowe if c in piosenki.columns]

    tekst_agregacja = (
        piosenki
        .groupby(kolumna_czasu)
        .agg(
            liczba_piosenek=("song_title", "count"),
            **{col: (col, "mean") for col in metryki_tekstowe}
        )
        .reset_index()
    )

    # udział gatunków
    gatunek_counts = (
        piosenki
        .groupby([kolumna_czasu, "gatunek"])
        .size()
        .reset_index(name="liczba")
    )

    if len(gatunek_counts) > 0:
        gatunek_pivot = gatunek_counts.pivot(
            index=kolumna_czasu,
            columns="gatunek",
            values="liczba"
        ).fillna(0)

        gatunek_share = gatunek_pivot.div(gatunek_pivot.sum(axis=1), axis=0)
        gatunek_share.columns = [f"genre_share_{c}" for c in gatunek_share.columns]
        gatunek_share = gatunek_share.reset_index()
    else:
        gatunek_share = pd.DataFrame({kolumna_czasu: []})

    # ekonomia
    ekonomia_num = ekonomia.copy()
    kolumny_num = [
        c for c in zmienne_ekonomiczne
        if c in ekonomia_num.columns
    ]

    ekonomia_agregacja = (
        ekonomia_num
        .groupby(kolumna_czasu)[kolumny_num]
        .mean()
        .reset_index()
    )

    wynik = (
        tekst_agregacja
        .merge(gatunek_share, on=kolumna_czasu, how="left")
        .merge(ekonomia_agregacja, on=kolumna_czasu, how="left")
    )

    # uzupełniamy brakujące kolumny udziału gatunków zerami
    for col in zmienne_gatunki:
        if col not in wynik.columns:
            wynik[col] = 0

    wynik = sortuj_czas(wynik, kolumna_czasu)
    return wynik, kolumna_czasu


def przygotuj_dane_do_wykresu(df, kolumna_czasu, zmienne, normalizuj):
    dane = df[[kolumna_czasu] + zmienne].copy()

    for col in zmienne:
        dane[col] = pd.to_numeric(dane[col], errors="coerce")

    if normalizuj:
        for col in zmienne:
            dane[col] = zscore(dane[col])

    dane_long = dane.melt(
        id_vars=[kolumna_czasu],
        value_vars=zmienne,
        var_name="zmienna",
        value_name="wartość"
    )

    dane_long["etykieta"] = dane_long["zmienna"].apply(etykieta_zmiennej)
    return dane_long


def mapa_kolorow(zmienne):
    etykiety = [etykieta_zmiennej(z) for z in zmienne]
    paleta = sns.color_palette("coolwarm", n_colors=max(len(etykiety), 3)).as_hex()
    return dict(zip(etykiety, paleta[:len(etykiety)]))


# ============================================
# SIDEBAR
# ============================================

st.sidebar.title("Filtry")

poziom_czasu = st.sidebar.radio(
    "Poziom czasu",
    ["Dekady", "Lata"],
    index=0
)

min_rok = int(df_piosenki["year"].min())
max_rok = int(df_piosenki["year"].max())

zakres_lat = st.sidebar.slider(
    "Zakres lat",
    min_value=min_rok,
    max_value=max_rok,
    value=(min_rok, max_rok),
    step=1
)

gatunki_wybrane = st.sidebar.multiselect(
    "Gatunki muzyczne",
    options=wszystkie_gatunki,
    default=wszystkie_gatunki
)

st.sidebar.markdown("---")
st.sidebar.subheader("Typy zmiennych")

pokaz_ekonomie = st.sidebar.checkbox("Wskaźniki ekonomiczne", value=True)
pokaz_vader = st.sidebar.checkbox("VADER", value=True)
pokaz_nrc = st.sidebar.checkbox("NRC", value=True)
pokaz_empath = st.sidebar.checkbox("Empath", value=True)
pokaz_gatunki = st.sidebar.checkbox("Udział gatunków", value=False)

zmienne_do_wyboru = []

if pokaz_ekonomie:
    zmienne_do_wyboru += zmienne_ekonomiczne
if pokaz_vader:
    zmienne_do_wyboru += zmienne_vader
if pokaz_nrc:
    zmienne_do_wyboru += zmienne_nrc
if pokaz_empath:
    zmienne_do_wyboru += zmienne_empath
if pokaz_gatunki:
    zmienne_do_wyboru += zmienne_gatunki

domyslne = [
    z for z in [
        "unemployment_rate",
        "poverty_rate",
        "vader_compound",
        "nrc_sadness_ratio",
        "empath_money"
    ]
    if z in zmienne_do_wyboru
]

zmienne_wybrane = st.sidebar.multiselect(
    "Wybierz zmienne do trendu",
    options=zmienne_do_wyboru,
    default=domyslne,
    format_func=etykieta_zmiennej
)

normalizuj = st.sidebar.checkbox(
    "Normalizuj wartości do z-score",
    value=True,
    help="Wartości mają różne skale, dlatego domyślnie pokazujemy je jako z-score."
)

pokaz_tabele = st.sidebar.checkbox("Pokaż tabelę danych", value=False)

# ============================================
# FILTROWANIE DANYCH
# ============================================

df_piosenki_filtr = df_piosenki[
    (df_piosenki["year"] >= zakres_lat[0]) &
    (df_piosenki["year"] <= zakres_lat[1])
].copy()

df_ekonomia_filtr = df_ekonomia[
    (df_ekonomia["year"] >= zakres_lat[0]) &
    (df_ekonomia["year"] <= zakres_lat[1])
].copy()

dane_agregowane, kolumna_czasu = agreguj_dane(
    df_piosenki_filtr,
    df_ekonomia_filtr,
    poziom_czasu,
    gatunki_wybrane
)

# ============================================
# GŁÓWNY WIDOK
# ============================================

st.title("Billboard, teksty piosenek i warunki ekonomiczne USA")
st.caption(
    "Interaktywny dashboard do eksploracji trendów w tekstach piosenek Billboard "
    "oraz wskaźników ekonomicznych w czasie."
)

kol1, kol2, kol3, kol4 = st.columns(4)

kol1.metric("Liczba piosenek", int(dane_agregowane["liczba_piosenek"].sum()))
kol2.metric("Zakres lat", f"{zakres_lat[0]}–{zakres_lat[1]}")
kol3.metric("Liczba gatunków", len(gatunki_wybrane))
kol4.metric("Wybrane zmienne", len(zmienne_wybrane))

st.markdown("### Trendy w czasie")

if len(zmienne_wybrane) == 0:
    st.warning("Wybierz przynajmniej jedną zmienną w panelu po lewej.")
else:
    dane_wykres = przygotuj_dane_do_wykresu(
        dane_agregowane,
        kolumna_czasu,
        zmienne_wybrane,
        normalizuj
    )

    fig = px.line(
        dane_wykres,
        x=kolumna_czasu,
        y="wartość",
        color="etykieta",
        markers=True,
        color_discrete_map=mapa_kolorow(zmienne_wybrane),
        labels={
            kolumna_czasu: "Dekada" if kolumna_czasu == "dekada" else "Rok",
            "wartość": "Z-score" if normalizuj else "Wartość",
            "etykieta": "Zmienna"
        },
        title="Porównanie trendów"
    )

    fig.update_layout(
        height=560,
        legend_title_text="Zmienna",
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)

# ============================================
# PORÓWNANIE DWÓCH ZMIENNYCH
# ============================================

st.markdown("### Porównanie dwóch zmiennych")

kol_a, kol_b = st.columns(2)

wszystkie_zmienne = zmienne_ekonomiczne + zmienne_vader + zmienne_nrc + zmienne_empath + zmienne_gatunki
wszystkie_zmienne = [z for z in wszystkie_zmienne if z in dane_agregowane.columns]

zmienna_x = kol_a.selectbox(
    "Zmienna 1",
    options=wszystkie_zmienne,
    index=0,
    format_func=etykieta_zmiennej
)

domyslny_y = 1 if len(wszystkie_zmienne) > 1 else 0

zmienna_y = kol_b.selectbox(
    "Zmienna 2",
    options=wszystkie_zmienne,
    index=domyslny_y,
    format_func=etykieta_zmiennej
)

tmp = dane_agregowane[[kolumna_czasu, zmienna_x, zmienna_y]].dropna().copy()

if len(tmp) >= 3:
    pearson = tmp[zmienna_x].corr(tmp[zmienna_y], method="pearson")
    spearman = tmp[zmienna_x].corr(tmp[zmienna_y], method="spearman")

    met1, met2, met3 = st.columns(3)
    met1.metric("Pearson", f"{pearson:.3f}")
    met2.metric("Spearman", f"{spearman:.3f}")
    met3.metric("Liczba punktów", len(tmp))

    fig_scatter = px.scatter(
        tmp,
        x=zmienna_x,
        y=zmienna_y,
        hover_data=[kolumna_czasu],
        trendline="ols",
        labels={
            zmienna_x: etykieta_zmiennej(zmienna_x),
            zmienna_y: etykieta_zmiennej(zmienna_y),
        },
        title="Zależność między dwiema wybranymi zmiennymi"
    )

    fig_scatter.update_layout(height=500)
    st.plotly_chart(fig_scatter, use_container_width=True)
else:
    st.info("Za mało danych do obliczenia korelacji.")

# ============================================
# TABELA DANYCH
# ============================================

if pokaz_tabele:
    st.markdown("### Dane po filtrach")
    st.dataframe(dane_agregowane, use_container_width=True)

    csv = dane_agregowane.to_csv(index=False, encoding="utf-8-sig")
    st.download_button(
        "Pobierz dane po filtrach jako CSV",
        data=csv,
        file_name="dane_dashboard.csv",
        mime="text/csv"
    )

# ============================================
# NOTA METODOLOGICZNA
# ============================================

st.markdown("---")
st.caption(
    "Uwaga: dashboard pokazuje współzmienność i trendy. Korelacje nie oznaczają związku przyczynowego. "
    "Przy porównaniu dekad liczba punktów jest mała, dlatego wykresy należy traktować jako eksploracyjne."
)
