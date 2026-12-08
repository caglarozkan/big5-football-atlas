"""
  players_clean.csv        -> tum oyuncular (kaleci sutunlari cikarilmis)
  goalkeepers_clean.csv    -> sadece kaleciler ve kaleci sutunlari
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
REPORT = []


def log(msg=""):
    print(msg)
    REPORT.append(str(msg))


# ---------------------------------------------------------------------------
# 1) Kullanilan sutunlar:  ham sutun adi -> temiz sutun adi
# ---------------------------------------------------------------------------
KEEP = {
    # kimlik
    "Player": "Player", "Squad": "Squad", "Comp": "League", "Nation": "Nation", "Pos": "Pos", "Age": "Age",
    # sure
    "Min": "Min", "MP": "MP",
    # hucum
    "Gls": "Gls", "Ast": "Ast", "xG": "xG", "xAG": "xAG", "Sh": "Sh", "SoT": "SoT", "SCA": "SCA", "KP": "KP",
    # top tasima / pas
    "PrgP": "PrgP", "PrgC": "PrgC", "Succ": "DribbleSucc", "Att_stats_possession": "TakeOnsAtt",
    "Dis": "Dispossessed", "Mis": "Miscontrols", "Att 3rd_stats_possession": "TouchesAtt3rd",
    "Crs": "Crs", "Cmp": "PassCmp", "Att": "PassAtt",
    # savunma
    "Tkl": "Tkl", "Int": "Int", "Clr": "Clr", "Blocks_stats_defense": "Blocks",
    "Won": "AerialWon", "Lost_stats_misc": "AerialLost",
    # disiplin
    "Fls": "Fls", "CrdY": "CrdY", "CrdR": "CrdR",
}
GK_KEEP = {"GA": "GA", "Saves": "Saves", "Save%": "SavePct", "CS": "CS", "PSxG+/-": "PSxG_plusminus"}

NATIONS = {
    'ALB': ('ALB', 'Arnavutluk'),
    'ALG': ('DZA', 'Cezayir'),
    'ANG': ('AGO', 'Angola'),
    'ARG': ('ARG', 'Arjantin'),
    'ARM': ('ARM', 'Ermenistan'),
    'AUS': ('AUS', 'Avustralya'),
    'AUT': ('AUT', 'Avusturya'),
    'BAN': ('BGD', 'Bangladeş'),
    'BDI': ('BDI', 'Burundi'),
    'BEL': ('BEL', 'Belçika'),
    'BEN': ('BEN', 'Benin'),
    'BFA': ('BFA', 'Burkina Faso'),
    'BIH': ('BIH', 'Bosna-Hersek'),
    'BRA': ('BRA', 'Brezilya'),
    'CAN': ('CAN', 'Kanada'),
    'CGO': ('COG', 'Kongo - Brazavil'),
    'CHI': ('CHL', 'Şili'),
    'CIV': ('CIV', 'Côte d’Ivoire'),
    'CMR': ('CMR', 'Kamerun'),
    'COD': ('COD', 'Kongo - Kinşasa'),
    'COL': ('COL', 'Kolombiya'),
    'COM': ('COM', 'Komorlar'),
    'CPV': ('CPV', 'Cabo Verde'),
    'CRC': ('CRI', 'Kosta Rika'),
    'CRO': ('HRV', 'Hırvatistan'),
    'CTA': ('CAF', 'Orta Afrika Cumhuriyeti'),
    'CYP': ('CYP', 'Kıbrıs'),
    'CZE': ('CZE', 'Çekya'),
    'DEN': ('DNK', 'Danimarka'),
    'DOM': ('DOM', 'Dominik Cumhuriyeti'),
    'ECU': ('ECU', 'Ekvador'),
    'EGY': ('EGY', 'Mısır'),
    'ENG': ('GBR', 'İngiltere'),
    'EQG': ('GNQ', 'Ekvator Ginesi'),
    'ESP': ('ESP', 'İspanya'),
    'EST': ('EST', 'Estonya'),
    'FIN': ('FIN', 'Finlandiya'),
    'FRA': ('FRA', 'Fransa'),
    'GAB': ('GAB', 'Gabon'),
    'GAM': ('GMB', 'Gambiya'),
    'GEO': ('GEO', 'Gürcistan'),
    'GER': ('DEU', 'Almanya'),
    'GHA': ('GHA', 'Gana'),
    'GLP': ('GLP', 'Guadeloupe'),
    'GNB': ('GNB', 'Gine-Bissau'),
    'GRE': ('GRC', 'Yunanistan'),
    'GUF': ('GUF', 'Fransız Guyanası'),
    'GUI': ('GIN', 'Gine'),
    'HAI': ('HTI', 'Haiti'),
    'HUN': ('HUN', 'Macaristan'),
    'IDN': ('IDN', 'Endonezya'),
    'IRL': ('IRL', 'İrlanda'),
    'IRN': ('IRN', 'İran'),
    'IRQ': ('IRQ', 'Irak'),
    'ISL': ('ISL', 'İzlanda'),
    'ISR': ('ISR', 'İsrail'),
    'ITA': ('ITA', 'İtalya'),
    'JAM': ('JAM', 'Jamaika'),
    'JOR': ('JOR', 'Ürdün'),
    'JPN': ('JPN', 'Japonya'),
    'KEN': ('KEN', 'Kenya'),
    'KOR': ('KOR', 'Güney Kore'),
    'KSA': ('SAU', 'Suudi Arabistan'),
    'KVX': ('XKX', 'Kosova'),
    'LBY': ('LBY', 'Libya'),
    'LTU': ('LTU', 'Litvanya'),
    'LUX': ('LUX', 'Lüksemburg'),
    'MAD': ('MDG', 'Madagaskar'),
    'MAR': ('MAR', 'Fas'),
    'MAS': ('MYS', 'Malezya'),
    'MDA': ('MDA', 'Moldova'),
    'MEX': ('MEX', 'Meksika'),
    'MKD': ('MKD', 'Kuzey Makedonya'),
    'MLI': ('MLI', 'Mali'),
    'MLT': ('MLT', 'Malta'),
    'MNE': ('MNE', 'Karadağ'),
    'MOZ': ('MOZ', 'Mozambik'),
    'MSR': ('MSR', 'Montserrat'),
    'MTQ': ('MTQ', 'Martinik'),
    'NED': ('NLD', 'Hollanda'),
    'NGA': ('NGA', 'Nijerya'),
    'NIR': ('GBR', 'Kuzey İrlanda'),
    'NOR': ('NOR', 'Norveç'),
    'NZL': ('NZL', 'Yeni Zelanda'),
    'PAN': ('PAN', 'Panama'),
    'PAR': ('PRY', 'Paraguay'),
    'PER': ('PER', 'Peru'),
    'PHI': ('PHL', 'Filipinler'),
    'POL': ('POL', 'Polonya'),
    'POR': ('PRT', 'Portekiz'),
    'PUR': ('PRI', 'Porto Riko'),
    'ROU': ('ROU', 'Romanya'),
    'RUS': ('RUS', 'Rusya'),
    'SCO': ('GBR', 'İskoçya'),
    'SEN': ('SEN', 'Senegal'),
    'SLE': ('SLE', 'Sierra Leone'),
    'SRB': ('SRB', 'Sırbistan'),
    'SUI': ('CHE', 'İsviçre'),
    'SUR': ('SUR', 'Surinam'),
    'SVK': ('SVK', 'Slovakya'),
    'SVN': ('SVN', 'Slovenya'),
    'SWE': ('SWE', 'İsveç'),
    'TOG': ('TGO', 'Togo'),
    'TUN': ('TUN', 'Tunus'),
    'TUR': ('TUR', 'Türkiye'),
    'UKR': ('UKR', 'Ukrayna'),
    'URU': ('URY', 'Uruguay'),
    'USA': ('USA', 'Amerika Birleşik Devletleri'),
    'UZB': ('UZB', 'Özbekistan'),
    'VEN': ('VEN', 'Venezuela'),
    'WAL': ('GBR', 'Galler'),
    'ZAM': ('ZMB', 'Zambiya'),
    'ZIM': ('ZWE', 'Zimbabve')
}

# Nation'i bos olan oyuncular icin elle duzeltme (kontrol edip doldurun):
MANUAL_NATION = {
    "Atakan Karazor": "GER",
    "Fer López": "ESP",
    "Olabade Aluko": "ENG",
    "Jake Evans":"ENG",
    "Mateus Mane":"POR",
    "Jeremy Monga":"ENG",
    "Plamedi Nsingi":"COD"
}


def age_group(a):
    if pd.isna(a):
        return "Bilinmiyor"
    return "21 ve altı" if a <= 21 else "22–25" if a <= 25 else "26–29" if a <= 29 else "30+"


def per90(df, col):
    """Grafik aninda kullanilacak yardimci: sezon toplamini 90 dakika basina cevirir."""
    return df[col] / (df["Min"].clip(lower=1) / 90)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Big 5 Football Atlas preprocessing")
    parser.add_argument("source", nargs="?", type=Path, default=ROOT / "data" / "players_data_light-2024_2025.csv")
    parser.add_argument("--output-dir", type=Path, help="Varsayilan: ham CSV'nin klasoru")
    args = parser.parse_args(argv)
    SRC = args.source.expanduser().resolve()
    OUT = (args.output_dir or SRC.parent).expanduser().resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.clear()
    raw = pd.read_csv(SRC)
    log(f"Ham veri: {raw.shape[0]} satir x {raw.shape[1]} sutun")
    wanted = {**KEEP, **GK_KEEP, "Born": "Born"}          # Born sadece tekrar ayirmak icin, kaydedilmez
    missing = [c for c in wanted if c not in raw.columns]
    assert not missing, f"Ham veride eksik sutun: {missing}"
    df = raw[list(wanted)].rename(columns=wanted).copy()
    log(f"Secilen sutun: {df.shape[1] - 1} (165 sutundan)")

    # --- 2) Metin temizligi
    text = ["Player", "Nation", "Pos", "Squad", "League"]
    for c in text:
        df[c] = df[c].astype("object").map(lambda s: s.strip() if isinstance(s, str) else s).replace("", np.nan)
    n0 = len(df)
    df = df.drop_duplicates().dropna(subset=["Player", "Squad", "Pos"]).reset_index(drop=True)
    log(f"Tamamen ayni / bos satir: {n0 - len(df)} (silindi)")
    df["Nation"] = df["Nation"].str.split().str[-1].str.upper()                      # 'eng ENG' -> 'ENG'
    df["League"] = df["League"].str.replace(r"^[a-z]{2,3}\s+", "", regex=True)       # 'eng Premier League' -> 'Premier League'
    for name, code in MANUAL_NATION.items():
        df.loc[df.Player == name, "Nation"] = code
    log(f"Nation bos: {int(df.Nation.isna().sum())} satir -> 'UNK': {df.loc[df.Nation.isna(), 'Player'].tolist()}")
    df["Nation"] = df["Nation"].fillna("UNK")
    unknown = sorted(set(df.Nation) - set(NATIONS) - {"UNK"})
    assert not unknown, f"Haritada karsiligi olmayan ulke kodu: {unknown}"
    df["Nation_iso"] = df.Nation.map(lambda c: NATIONS.get(c, (None, None))[0])
    df["Nation_tr"] = df.Nation.map(lambda c: NATIONS.get(c, (None, "Bilinmiyor"))[1])
    df["Pos"] = df["Pos"].str.split(",").str[0].str.strip()                           # 'FW,MF' -> 'FW'
    assert df.Pos.isin(["GK", "DF", "MF", "FW"]).all()

    # --- 3) Sayisal sutunlar
    for c in [c for c in df.columns if c not in text + ["Nation_iso", "Nation_tr"]]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    log(f"Age bos: {int(df.Age.isna().sum())} satir (yas grubu 'Bilinmiyor'; yas grafiklerinde disarida kalir)")
    df["Age_group"] = df.Age.map(age_group)
    df["Age"] = df.Age.astype("Int64")

    # --- 4) Hatali / tutarsiz veri kontrolleri (silmeden raporlanir)
    checks = {
        "Min > MP*95": df.Min > df.MP * 95,
        "Gls > Sh (saha oyuncusu)": (df.Gls > df.Sh) & (df.Pos != "GK"),
        "SoT > Sh": df.SoT > df.Sh,
        "PassCmp > PassAtt": df.PassCmp > df.PassAtt,
        "DribbleSucc > TakeOnsAtt": df.DribbleSucc > df.TakeOnsAtt,
        "xG<0 veya xAG<0": (df.xG < 0) | (df.xAG < 0),
        "Yas 15-42 disi": (df.Age < 15) | (df.Age > 42),
    }
    for name, m in checks.items():
        m = m.fillna(False)
        log(f"  kontrol [{name}]: {int(m.sum())} satir" + (f" -> {df.loc[m, 'Player'].tolist()[:5]}" if m.any() else ""))

    # --- 5) Eksik deger: saha oyuncusu sutunlari
    stat = [v for v in KEEP.values() if v not in text]
    na = df[stat].isna().sum()
    na = {k: int(v) for k, v in na.items() if v > 0 and k != "Age"}
    log("Saha sutunlarinda eksik: " + (str(na) if na else "yok"))
    df[[c for c in stat if c != "Age"]] = df[[c for c in stat if c != "Age"]].fillna(0)

    # --- 6) Ayni isimli oyuncular: 'Max Aarons' -> 'Max Aarons (Bournemouth)'
    dup = df.Player.duplicated(keep=False)
    transferred = df[dup].groupby(["Player", "Born"]).Squad.nunique().gt(1)
    log(f"Sezon icinde kulup degistiren oyuncu: {int(transferred.sum())}; ayni isimli farkli kisi: {int((~transferred).groupby(level=0).any().sum())}")
    df["Player"] = np.where(dup, df.Player + " (" + df.Squad + ")", df.Player)
    still = df.Player.duplicated(keep=False)
    df.loc[still, "Player"] = df.Player + " " + df.Born.astype("Int64").astype(str)
    assert df.Player.is_unique

    # --- 7) Kaleci ayrimi
    gk_cols = list(GK_KEEP.values())
    log(f"Kaleci olmayan ama kaleci verisi dolu: {int(df.loc[df.Pos != 'GK', gk_cols].notna().any(axis=1).sum())}")
    gk = df.loc[df.Pos == "GK", ["Player", "Squad", "League", "MP", "Min"] + gk_cols].reset_index(drop=True)
    log(f"Kaleci: {len(gk)}; SavePct bos: {int(gk.SavePct.isna().sum())} (hata degil: hic sut yememis kalecilerde oran tanimsiz)")
    players = df.drop(columns=gk_cols + ["Born"])
    first = ["Player", "Squad", "League", "Pos", "Nation", "Nation_iso", "Nation_tr", "Age", "Age_group"]
    players = players[first + [c for c in players.columns if c not in first]]

    # --- 8) Aykiri deger raporu (silinmez)
    o = players[(players.Pos != "GK") & (players.Min >= 900)]
    log("Aykiri deger (IQR, saha oyuncusu >=900 dk) - gercek yildiz performansi, SILINMEDI:")
    for c in ["Gls", "Ast", "xG", "KP", "Tkl"]:
        q1, q3 = o[c].quantile([.25, .75])
        hi = q3 + 1.5 * (q3 - q1)
        log(f"  {c:4s} ust sinir {hi:6.2f}  asan: {int((o[c] > hi).sum()):3d}  en uc: {o.loc[o[c] > hi].nlargest(2, c)['Player'].tolist()}")

    players.to_csv(OUT / "players_clean.csv", index=False, encoding="utf-8")
    gk.to_csv(OUT / "goalkeepers_clean.csv", index=False, encoding="utf-8")
    log(f"\nYazildi: players_clean.csv ({players.shape[0]} x {players.shape[1]}), goalkeepers_clean.csv ({gk.shape[0]} x {gk.shape[1]})")
    (OUT / "preprocessing_report.txt").write_text("\n".join(REPORT), encoding="utf-8")


if __name__ == "__main__":
    main()
