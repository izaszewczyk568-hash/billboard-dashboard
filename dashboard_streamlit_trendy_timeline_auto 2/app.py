
import os
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(
    page_title="Trendy Billboard 1960–2019",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# ŚCIEŻKI DO PLIKÓW W REPOZYTORIUM
# =========================================================

PLIK_KORELACJE = "example_data/wielki_skan_korelacji_wszystko_ze_wszystkim.xlsx"
PLIK_TRENDY = "example_data/dane_roczne_do_apki_streamlit.csv"
PLIK_TIMELINE = "timeline_usa_1960_2019.csv"

# =========================================================
# FUNKCJE POMOCNICZE
# =========================================================

def typ_zmiennej_tekstowej(kolumna: str) -> str:
    k = str(kolumna)
    if k.startswith("vader"):
        return "VADER"
    if k.startswith("nrc"):
        return "NRC"
    if k.startswith("empath"):
        return "Empath"
    if k.startswith("hist"):
        return "Słownik historyczny"
    return "Inne"

def typ_zmiennej_ekonomicznej(kolumna: str) -> str:
    k = str(kolumna).lower()
    if "bezroboc" in k:
        return "Bezrobocie"
    if "ubóst" in k or "ubost" in k or "poverty" in k:
        return "Ubóstwo"
    if "pkb" in k or "gdp" in k:
        return "PKB"
    if "długość" in k or "dlugosc" in k or "life" in k:
        return "Długość życia"
    if "niemowl" in k or "infant" in k:
        return "Umieralność niemowląt"
    if "miejska" in k or "urban" in k:
        return "Urbanizacja"
    if "różnica" in k or "roznica" in k or "minus" in k:
        return "Różnice rasowe"
    return "Inne"

def ladna_nazwa(kolumna: str) -> str:
    mapa = {
        "rok": "rok",
        "realny_pkb_per_capita": "realny PKB per capita",
        "populacja_miejska_proc": "udział populacji miejskiej",
        "oczekiwana_długość_życia": "oczekiwana długość życia",
        "umieralność_niemowląt": "umieralność niemowląt",
        "bezrobocie_proc": "bezrobocie",
        "ubóstwo_proc": "ubóstwo",

        "bezrobocie_white": "bezrobocie — biała populacja",
        "bezrobocie_black": "bezrobocie — czarna populacja",
        "ubóstwo_white": "ubóstwo — biała populacja",
        "ubóstwo_black": "ubóstwo — czarna populacja",
        "długość_życia_white": "długość życia — biała populacja",
        "długość_życia_black": "długość życia — czarna populacja",
        "umieralność_niemowląt_white": "umieralność niemowląt — biała populacja",
        "umieralność_niemowląt_black": "umieralność niemowląt — czarna populacja",

        "vader_wynik": "ogólny sentyment VADER",
        "vader_negatywny": "negatywny sentyment VADER",
        "vader_pozytywny": "pozytywny sentyment VADER",
        "vader_neutralny": "neutralny sentyment VADER",

        "nrc_radość_udzial": "NRC: radość",
        "nrc_pozytywne_udzial": "NRC: słowa pozytywne",
        "nrc_negatywne_udzial": "NRC: słowa negatywne",
        "nrc_smutek_udzial": "NRC: smutek",
        "nrc_strach_udzial": "NRC: strach",
        "nrc_złość_udzial": "NRC: złość",
        "nrc_wstręt_udzial": "NRC: wstręt",

        "empath_pieniądze": "Empath: pieniądze",
        "empath_praca": "Empath: praca",
        "empath_przemoc": "Empath: przemoc",
        "empath_miłość": "Empath: miłość",
        "empath_śmierć": "Empath: śmierć",
        "empath_smutek": "Empath: smutek",
        "empath_złość": "Empath: złość",
        "empath_strach": "Empath: strach",

        "hist_narkotyki_przestepczosc_i_war_on_drugs_obecne": "słownik: narkotyki, przestępczość i War on Drugs",
        "hist_bieda_praca_nierownosci_i_bezrobocie_obecne": "słownik: bieda, praca, nierówności i bezrobocie",
        "hist_miasto_getto_i_ulica_obecne": "słownik: miasto, getto i ulica",
        "hist_policja_wiezienie_i_kontrola_panstwa_obecne": "słownik: policja, więzienie i kontrola państwa",
    }
    return mapa.get(str(kolumna), str(kolumna).replace("_", " "))

def z_score(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce")
    std = s.std()
    if pd.isna(std) or std == 0:
        return s * 0
    return (s - s.mean()) / std

def formatuj_p(p):
    try:
        if pd.isna(p):
            return "brak danych"
        if p < 0.001:
            return "< 0.001"
        return f"{p:.4f}"
    except Exception:
        return "brak danych"

def opis_korelacji(row):
    if row is None:
        return {
            "status": "Brak wyniku korelacji dla tej kombinacji",
            "typ": "brak",
            "opis": "Możesz obejrzeć trend, ale aplikacja nie znalazła statystyk dla tej dokładnej pary zmiennych i filtrów."
        }

    pearson_true = bool(row.get("pearson_istotne_fdr_0_05", False))
    spearman_true = bool(row.get("spearman_istotne_fdr_0_05", False))
    same_dir = bool(row.get("ten_sam_kierunek", False))

    pearson_r = row.get("pearson_r", np.nan)
    spearman_rho = row.get("spearman_rho", np.nan)

    try:
        silny_pearson = abs(float(pearson_r)) >= 0.50
    except Exception:
        silny_pearson = False

    try:
        silny_spearman = abs(float(spearman_rho)) >= 0.50
    except Exception:
        silny_spearman = False

    poziom = str(row.get("poziom", ""))

    mocne = []
    ograniczenia = []

    if pearson_true:
        mocne.append("Pearson jest istotny po korekcie FDR")
    else:
        ograniczenia.append("Pearson nie jest istotny po korekcie FDR")

    if spearman_true:
        mocne.append("Spearman jest istotny po korekcie FDR")
    else:
        ograniczenia.append("Spearman nie jest istotny po korekcie FDR")

    if same_dir:
        mocne.append("obie metody pokazują ten sam kierunek zależności")
    else:
        ograniczenia.append("Pearson i Spearman nie pokazują tego samego kierunku")

    if silny_pearson and silny_spearman:
        mocne.append("obie korelacje są silne lub bardzo silne")
    else:
        ograniczenia.append("co najmniej jedna korelacja jest słabsza niż 0.50")

    if poziom == "per_dekada":
        ograniczenia.append("wynik per dekada jest eksploracyjny, bo ma mniej punktów czasowych")

    if pearson_true and spearman_true and same_dir and silny_pearson and silny_spearman and poziom != "per_dekada":
        status = "Porównanie jest statystycznie mocne"
        typ = "dobry"
    elif (pearson_true or spearman_true) and same_dir and (silny_pearson or silny_spearman):
        status = "Porównanie jest możliwe, ale ostrożne"
        typ = "sredni"
    else:
        status = "Porównanie jest słabe jako podstawa wniosku"
        typ = "slaby"

    opis = ""
    if mocne:
        opis += "Mocne strony: " + "; ".join(mocne) + ". "
    if ograniczenia:
        opis += "Ograniczenia: " + "; ".join(ograniczenia) + ". "
    opis += "Korelacja pokazuje współzmienność trendów, nie zależność przyczynową."

    return {"status": status, "typ": typ, "opis": opis}

def dekada_z_roku(rok):
    rok = int(rok)
    return f"{(rok // 10) * 10}s"

# =========================================================
# WCZYTYWANIE PLIKÓW Z REPO
# =========================================================

@st.cache_data(show_spinner=False)
def wczytaj_korelacje():
    if not os.path.exists(PLIK_KORELACJE):
        return pd.DataFrame()

    xls = pd.ExcelFile(PLIK_KORELACJE)

    preferowane = [
        "final_2x_true_silne",
        "2x_true_silne",
        "calosc_okresu",
        "wszystkie_korelacje"
    ]

    sheet = None
    for s in preferowane:
        if s in xls.sheet_names:
            sheet = s
            break

    if sheet is None:
        sheet = xls.sheet_names[0]

    df = pd.read_excel(xls, sheet_name=sheet)
    df.columns = df.columns.astype(str).str.strip()

    if "typ_tekstu" not in df.columns and "zmienna_tekstowa" in df.columns:
        df["typ_tekstu"] = df["zmienna_tekstowa"].apply(typ_zmiennej_tekstowej)

    if "typ_ekonomii" not in df.columns and "zmienna_ekonomiczna" in df.columns:
        df["typ_ekonomii"] = df["zmienna_ekonomiczna"].apply(typ_zmiennej_ekonomicznej)

    if "największa_siła" not in df.columns and {"abs_pearson", "abs_spearman"}.issubset(df.columns):
        df["największa_siła"] = df[["abs_pearson", "abs_spearman"]].max(axis=1)

    return df

@st.cache_data(show_spinner=False)
def wczytaj_trendy():
    if not os.path.exists(PLIK_TRENDY):
        return pd.DataFrame()

    df = pd.read_csv(PLIK_TRENDY)
    df.columns = df.columns.astype(str).str.strip()

    if "year" in df.columns and "rok" not in df.columns:
        df = df.rename(columns={"year": "rok"})

    if "rok" in df.columns:
        df["rok"] = pd.to_numeric(df["rok"], errors="coerce")
        df = df.dropna(subset=["rok"]).copy()
        df["rok"] = df["rok"].astype(int)

    if "dekada" not in df.columns and "rok" in df.columns:
        df["dekada"] = df["rok"].apply(dekada_z_roku)

    return df

@st.cache_data(show_spinner=False)
def wczytaj_timeline():
    if os.path.exists(PLIK_TIMELINE):
        df = pd.read_csv(PLIK_TIMELINE)
        df.columns = df.columns.astype(str).str.strip()
    else:
        df = pd.DataFrame({
            "dekada": ["1960s", "1970s", "1980s", "1990s", "2000s", "2010s"],
            "start": [1960, 1970, 1980, 1990, 2000, 2010],
            "end": [1969, 1979, 1989, 1999, 2009, 2019],
            "kontekst": [
                "Ruch praw obywatelskich, wojna w Wietnamie, kontrkultura.",
                "Stagflacja, kryzysy paliwowe, disco, soul i funk.",
                "Reaganomics, War on Drugs, MTV, początki komercyjnego hip-hopu.",
                "Mainstreamizacja hip-hopu, debaty o przestępczości, welfare reform.",
                "9/11, War on Terror, kryzys finansowy 2008, cyfryzacja muzyki.",
                "Streaming, Black Lives Matter, trap, nierówności po kryzysie finansowym."
            ]
        })

    if "start" not in df.columns:
        df["start"] = df["dekada"].astype(str).str[:4].astype(int)

    if "end" not in df.columns:
        df["end"] = df["start"] + 9

    return df

def filtruj(df, kol, wartosci):
    if kol in df.columns and wartosci:
        return df[df[kol].astype(str).isin([str(w) for w in wartosci])].copy()
    return df

def znajdz_korelacje(df, filtry, eko, tekst):
    if df.empty:
        return None

    tmp = df.copy()
    for kol, wartosci in filtry.items():
        if kol in tmp.columns and wartosci:
            tmp = tmp[tmp[kol].astype(str).isin([str(w) for w in wartosci])]

    if "zmienna_ekonomiczna" in tmp.columns:
        tmp = tmp[tmp["zmienna_ekonomiczna"].astype(str) == str(eko)]
    if "zmienna_tekstowa" in tmp.columns:
        tmp = tmp[tmp["zmienna_tekstowa"].astype(str) == str(tekst)]

    if tmp.empty:
        return None

    if "największa_siła" in tmp.columns:
        tmp = tmp.sort_values("największa_siła", ascending=False)

    return tmp.iloc[0].to_dict()

def przygotuj_dane_trendu(df, zmienne, tryb):
    out = df[["rok"] + [z for z in zmienne if z in df.columns]].copy()
    for z in zmienne:
        if z not in out.columns:
            continue
        if tryb == "z-score":
            out[z] = z_score(out[z])
        else:
            out[z] = pd.to_numeric(out[z], errors="coerce")
    return out

def rysuj_wykres_trendu(df, zmienne, timeline, tryb):
    fig = go.Figure()

    # Tło dekad + opisy na wykresie
    y_min = -2.5
    y_max = 2.5

    if tryb != "z-score":
        values = []
        for z in zmienne:
            if z in df.columns:
                values.extend(pd.to_numeric(df[z], errors="coerce").dropna().tolist())
        if values:
            y_min = min(values)
            y_max = max(values)
            padding = (y_max - y_min) * 0.12 if y_max != y_min else 1
            y_min -= padding
            y_max += padding

    for i, row in timeline.iterrows():
        start = int(row["start"])
        end = int(row["end"])
        dekada = str(row["dekada"])
        kontekst = str(row.get("kontekst", ""))

        if start > df["rok"].max() or end < df["rok"].min():
            continue

        fig.add_vrect(
            x0=start,
            x1=end,
            fillcolor="LightGray",
            opacity=0.10 if i % 2 == 0 else 0.18,
            line_width=0,
            layer="below"
        )

        fig.add_annotation(
            x=start + 4.5,
            y=y_max,
            text=f"<b>{dekada}</b><br>{kontekst}",
            showarrow=False,
            yanchor="top",
            align="center",
            font=dict(size=10, color="rgba(60,60,60,0.85)"),
            bgcolor="rgba(255,255,255,0.65)",
            bordercolor="rgba(200,200,200,0.4)",
            borderwidth=1,
        )

    for z in zmienne:
        if z not in df.columns:
            continue
        fig.add_trace(
            go.Scatter(
                x=df["rok"],
                y=df[z],
                mode="lines+markers",
                name=ladna_nazwa(z),
                hovertemplate="Rok: %{x}<br>Wartość: %{y:.3f}<extra></extra>"
            )
        )

    if tryb == "z-score":
        fig.add_hline(y=0, line_dash="dash", line_color="gray")

    fig.update_layout(
        height=700,
        margin=dict(l=30, r=30, t=80, b=45),
        title="Trend przez lata z kontekstem historycznym",
        xaxis_title="Rok",
        yaxis_title="Wartość standaryzowana, z-score" if tryb == "z-score" else "Wartość oryginalna",
        hovermode="x unified",
        legend_title="Zmienna",
    )

    fig.update_xaxes(rangeslider_visible=True)
    return fig

# =========================================================
# UI
# =========================================================

st.title("Trendy Billboard 1960–2019")
st.caption("Aplikacja czyta dane automatycznie z plików dodanych do repozytorium. Nie trzeba nic wgrywać w panelu aplikacji.")

df_kor = wczytaj_korelacje()
df_trendy = wczytaj_trendy()
timeline = wczytaj_timeline()

braki = []
if df_kor.empty:
    braki.append(f"`{PLIK_KORELACJE}`")
if df_trendy.empty:
    braki.append(f"`{PLIK_TRENDY}`")

if braki:
    st.error("Brakuje plików danych w repozytorium: " + ", ".join(braki))
    st.write(
        "Dodaj brakujące pliki do wskazanych ścieżek na GitHubie i zredeployuj aplikację. "
        "Aplikacja nie używa uploadu plików w interfejsie."
    )
    st.stop()

with st.sidebar:
    st.header("Filtry")

    def opcje(kol):
        if kol not in df_kor.columns:
            return []
        return sorted([str(x) for x in df_kor[kol].dropna().unique()])

    poziom_default = [x for x in ["całość_okresu"] if x in opcje("poziom")]
    zakres_default = [x for x in ["wszystkie_gatunki_razem"] if x in opcje("zakres_bazy")]
    dekada_default = [x for x in ["całość"] if x in opcje("dekada")]

    poziom = st.multiselect("Poziom czasu", opcje("poziom"), default=poziom_default)
    zakres = st.multiselect("Zakres bazy", opcje("zakres_bazy"), default=zakres_default)
    grupa = st.multiselect("Grupa ekonomiczna / rasa", opcje("grupa_ekonomiczna"), default=[])
    gatunek = st.multiselect("Gatunek", opcje("gatunek"), default=[])
    dekada = st.multiselect("Dekada", opcje("dekada"), default=dekada_default)

    typ_eko = st.multiselect("Typ czynnika ekonomicznego", opcje("typ_ekonomii"), default=[])
    typ_txt = st.multiselect("Typ metryki tekstowej", opcje("typ_tekstu"), default=[])

    st.divider()
    st.header("Jakość")
    tylko_2x_true = st.checkbox("Tylko Pearson TRUE i Spearman TRUE po FDR", value=False)
    tylko_silne = st.checkbox("Tylko silne i bardzo silne", value=False)
    tylko_ten_sam_kierunek = st.checkbox("Tylko ten sam kierunek Pearsona i Spearmana", value=True)

df_f = df_kor.copy()
df_f = filtruj(df_f, "poziom", poziom)
df_f = filtruj(df_f, "zakres_bazy", zakres)
df_f = filtruj(df_f, "grupa_ekonomiczna", grupa)
df_f = filtruj(df_f, "gatunek", gatunek)
df_f = filtruj(df_f, "dekada", dekada)
df_f = filtruj(df_f, "typ_ekonomii", typ_eko)
df_f = filtruj(df_f, "typ_tekstu", typ_txt)

if tylko_2x_true:
    if "pearson_istotne_fdr_0_05" in df_f.columns:
        df_f = df_f[df_f["pearson_istotne_fdr_0_05"] == True]
    if "spearman_istotne_fdr_0_05" in df_f.columns:
        df_f = df_f[df_f["spearman_istotne_fdr_0_05"] == True]

if tylko_silne and {"abs_pearson", "abs_spearman"}.issubset(df_f.columns):
    df_f = df_f[(df_f["abs_pearson"] >= 0.50) & (df_f["abs_spearman"] >= 0.50)]

if tylko_ten_sam_kierunek and "ten_sam_kierunek" in df_f.columns:
    df_f = df_f[df_f["ten_sam_kierunek"] == True]

if "największa_siła" in df_f.columns:
    df_f = df_f.sort_values("największa_siła", ascending=False)

m1, m2, m3 = st.columns(3)
m1.metric("Wyniki po filtrach", len(df_f))
if len(df_f) and "największa_siła" in df_f.columns:
    m2.metric("Najmocniejsza korelacja", f"{df_f['największa_siła'].max():.2f}")
else:
    m2.metric("Najmocniejsza korelacja", "brak")
m3.metric("Liczba lat w trendach", df_trendy["rok"].nunique())

tab_trend, tab_ranking = st.tabs(["Trend + oś czasu", "Ranking korelacji"])

with tab_trend:
    if df_f.empty:
        st.warning("Brak wyników po aktualnych filtrach.")
    else:
        c1, c2 = st.columns(2)

        eko_options = sorted(df_f["zmienna_ekonomiczna"].dropna().astype(str).unique())
        txt_options = sorted(df_f["zmienna_tekstowa"].dropna().astype(str).unique())

        with c1:
            wybrane_eko = st.multiselect(
                "Czynniki ekonomiczne",
                eko_options,
                default=eko_options[:1] if eko_options else []
            )

        with c2:
            wybrane_txt = st.multiselect(
                "Metryki tekstowe",
                txt_options,
                default=txt_options[:1] if txt_options else []
            )

        zmienne = wybrane_eko + wybrane_txt

        if len(zmienne) > 4:
            st.warning(
                "Wybrano więcej niż 4 zmienne. Wykres będzie działał, ale może być mniej czytelny. "
                "Do wielu zmiennych użyj rankingu, a na wykresie zostaw najważniejsze 2–4 serie."
            )

        tryb = st.radio(
            "Tryb wykresu",
            ["z-score", "wartości oryginalne"],
            horizontal=True,
            help="Z-score pozwala porównywać zmienne o różnych skalach na jednym wykresie."
        )

        brakujace = [z for z in zmienne if z not in df_trendy.columns]
        if brakujace:
            st.error("Tych kolumn nie ma w pliku trendów: " + ", ".join(brakujace))
        elif not zmienne:
            st.info("Wybierz zmienne do wykresu.")
        else:
            dane_wykres = przygotuj_dane_trendu(df_trendy, zmienne, tryb)
            fig = rysuj_wykres_trendu(dane_wykres, zmienne, timeline, tryb)
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Czy tę kombinację można bezpiecznie porównywać?")

        filtry_do_pary = {
            "poziom": poziom,
            "zakres_bazy": zakres,
            "grupa_ekonomiczna": grupa,
            "gatunek": gatunek,
            "dekada": dekada,
        }

        if len(wybrane_eko) == 1 and len(wybrane_txt) == 1:
            row = znajdz_korelacje(df_kor, filtry_do_pary, wybrane_eko[0], wybrane_txt[0])
            ocena = opis_korelacji(row)

            if ocena["typ"] == "dobry":
                st.success(ocena["status"])
            elif ocena["typ"] == "sredni":
                st.warning(ocena["status"])
            elif ocena["typ"] == "slaby":
                st.error(ocena["status"])
            else:
                st.info(ocena["status"])

            st.write(ocena["opis"])

            if row:
                s1, s2, s3, s4 = st.columns(4)
                s1.metric("Pearson r", f"{row.get('pearson_r', np.nan):.2f}")
                s2.metric("Pearson FDR", formatuj_p(row.get("pearson_p_fdr", np.nan)))
                s3.metric("Spearman rho", f"{row.get('spearman_rho', np.nan):.2f}")
                s4.metric("Spearman FDR", formatuj_p(row.get("spearman_p_fdr", np.nan)))

        elif len(wybrane_eko) > 0 and len(wybrane_txt) > 0:
            st.info(
                "Wybrano wiele zmiennych. Aplikacja pokazuje wspólny trend, ale bezpieczeństwo porównania "
                "ocenia tylko dla jednej pary: jeden czynnik ekonomiczny + jedna metryka tekstowa."
            )
        else:
            st.info("Wybierz jedną parę zmiennych, żeby zobaczyć ocenę porównania.")

with tab_ranking:
    st.subheader("Ranking korelacji po filtrach")

    if df_f.empty:
        st.warning("Brak wyników.")
    else:
        tmp = df_f.copy()
        tmp["opis"] = tmp["zmienna_ekonomiczna"].apply(ladna_nazwa) + " ↔ " + tmp["zmienna_tekstowa"].apply(ladna_nazwa)

        fig_rank = px.bar(
            tmp.head(25).sort_values("największa_siła") if "największa_siła" in tmp.columns else tmp.head(25),
            x="największa_siła" if "największa_siła" in tmp.columns else "abs_pearson",
            y="opis",
            orientation="h",
            title="Najmocniejsze korelacje po aktualnych filtrach"
        )
        fig_rank.update_layout(height=680, yaxis_title="", xaxis_title="Siła korelacji")
        st.plotly_chart(fig_rank, use_container_width=True)

        kolumny = [
            c for c in [
                "poziom", "zakres_bazy", "grupa_ekonomiczna", "gatunek", "dekada",
                "zmienna_ekonomiczna", "zmienna_tekstowa", "n_lat",
                "pearson_r", "pearson_p_fdr", "pearson_istotne_fdr_0_05",
                "spearman_rho", "spearman_p_fdr", "spearman_istotne_fdr_0_05",
                "ten_sam_kierunek", "największa_siła"
            ]
            if c in tmp.columns
        ]

        st.dataframe(tmp[kolumny].head(500), use_container_width=True, height=520)

st.divider()
st.caption(
    "Uwaga: korelacja nie oznacza przyczynowości. Wyniki per dekada są eksploracyjne, "
    "bo opierają się na mniejszej liczbie punktów czasowych."
)
