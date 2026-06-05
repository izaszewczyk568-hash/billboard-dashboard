# Eksplorator korelacji Billboard 1960–2019

Aplikacja Streamlit do eksploracji korelacji między wskaźnikami ekonomiczno-społecznymi a metrykami tekstów piosenek: VADER, NRC, Empath i autorskim słownikiem historyczno-społecznym.

## Co robi aplikacja

- Wczytuje Excel z korelacjami, np. `wielki_skan_korelacji_wszystko_ze_wszystkim.xlsx`.
- Pozwala filtrować wyniki po: poziomie analizy, gatunku, rasie/grupie ekonomicznej, dekadzie, typie metryki tekstowej i typie wskaźnika ekonomicznego.
- Pokazuje ranking korelacji i macierz korelacji dla wielu wybranych czynników naraz.
- Przy wybranej parze zmiennych pokazuje uzasadnienie statystyczne i merytoryczne.
- Po wgraniu CSV z danymi rocznymi pokazuje interaktywne trendy i scatterploty.
- Zawiera kontekst historyczny dla dekad 1960s–2010s.

## Uruchomienie

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Dane wejściowe

### 1. Excel z korelacjami

Najlepiej użyj pliku:

```text
wielki_skan_korelacji_wszystko_ze_wszystkim.xlsx
```

Aplikacja oczekuje kolumn m.in.:

```text
poziom, zakres_bazy, grupa_ekonomiczna, gatunek, dekada,
zmienna_ekonomiczna, zmienna_tekstowa, n_lat,
pearson_r, pearson_p_fdr, pearson_istotne_fdr_0_05,
spearman_rho, spearman_p_fdr, spearman_istotne_fdr_0_05,
ten_sam_kierunek, abs_pearson, abs_spearman
```

### 2. Opcjonalny CSV z trendami rocznymi

Do wykresów trendu potrzebny jest CSV:

```text
dane_roczne_do_apki_streamlit.csv
```

Wygenerujesz go w Colab przez uruchomienie skryptu:

```python
%run export_dane_do_apki.py
```

albo przez wklejenie zawartości pliku do notebooka po wykonaniu bloku „wielki skan korelacji”.

## Jak używać wielu czynników naraz

Użytkownik może wybrać wiele wskaźników ekonomicznych i wiele metryk tekstowych. Aplikacja nie rysuje wtedy wielu linii na jednym wykresie, tylko:

1. tworzy wszystkie pary ekonomia × tekst,
2. pokazuje ranking wyników,
3. pokazuje heatmapę / macierz korelacji,
4. pozwala kliknąć jedną parę i zobaczyć szczegóły.

To zapobiega chaosowi interpretacyjnemu.

## Interpretacja jakości wyniku

Aplikacja nie używa żartobliwych komunikatów. Dla każdej pary pokazuje:

- czy Pearson i Spearman są istotne po FDR,
- czy mają ten sam kierunek,
- czy korelacja jest silna lub bardzo silna,
- czy liczba lat jest wystarczająca,
- czy wynik per dekada trzeba traktować eksploracyjnie,
- czy para zmiennych ma sens merytoryczny.

