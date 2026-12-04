import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from pathlib import Path

df = pd.read_csv("meresek_validacio.csv")
Path("diagramok").mkdir(exist_ok=True)

ismetlodok = df["sequence"].duplicated().sum()
df = df.drop_duplicates("sequence")
df = df.sort_values("sequence").reset_index(drop=True)

normal = df[df["fault"] == False]
hiba = df[df["fault"] == True]

zaj = df["temperature"] - df["true_temperature"]
kesleltetes = df["latency_ms"]
reakcio = df["reaction_ms"]

hianyzo = (
    df["sequence"].max()
    - df["sequence"].min()
    + 1 - len(df)
)

eredmenyek = {
    "Mintak szama": len(df),
    "Normal mintak": len(normal),
    "Hibas mintak": len(hiba),
    "Normal atlaghomerseklet (C)": normal["temperature"].mean(),
    "Hibas atlaghomerseklet (C)": hiba["temperature"].mean(),
    "Meresi zaj atlaga (C)": zaj.mean(),
    "Meresi zaj szorasa (C)": zaj.std(),
    "Atlagos kesleltetes (ms)": kesleltetes.mean(),
    "Minimalis kesleltetes (ms)": kesleltetes.min(),
    "Maximalis kesleltetes (ms)": kesleltetes.max(),
    "Kesleltetes szorasa (ms)": kesleltetes.std(),
    "Kesleltetes P95 (ms)": kesleltetes.quantile(0.95),
    "Kesleltetes P99 (ms)": kesleltetes.quantile(0.99),
    "Atlagos reakcioido (ms)": reakcio.mean(),
    "Maximalis reakcioido (ms)": reakcio.max(),
    "100 ms alatti mintak (%)": (kesleltetes < 100).mean() * 100,
    "Hianyzo mintak": hianyzo,
    "Ismetlodo mintak": ismetlodok
}

print("\nSTATISZTIKAI EREDMENYEK\n")

for nev, ertek in eredmenyek.items():
    print(f"{nev}: {ertek:.4f}")

pd.DataFrame(
    list(eredmenyek.items()),
    columns=["Mutato", "Ertek"]
).to_csv("statisztika.csv", index=False)

# Kuszobertekek osszehasonlitasa

sorok = []

for kuszob in [65, 70, 75, 80, 85, 90, 95]:
    riasztas = df["temperature"] >= kuszob

    tp = (riasztas & df["fault"]).sum()
    tn = (~riasztas & ~df["fault"]).sum()
    fp = (riasztas & ~df["fault"]).sum()
    fn = (~riasztas & df["fault"]).sum()

    sorok.append({
        "Kuszob_C": kuszob,
        "Helyes_riasztas": tp,
        "Helyes_normal": tn,
        "Teves_riasztas": fp,
        "Fel_nem_ismert_hiba": fn,
        "Teves_riasztasi_arany_pct": 100 * fp / (fp + tn),
        "Fel_nem_ismert_hibak_pct": 100 * fn / (fn + tp),
        "Pontossag_pct": 100 * (tp + tn) / len(df)
    })

kuszobok = pd.DataFrame(sorok)

print("\nKUSZOBERTEKEK OSSZEHASONLITASA\n")
print(kuszobok.to_string(index=False))

kuszobok.to_csv("kuszobvizsgalat.csv", index=False)

# Diagramok

plt.rcParams.update({
    "font.size": 11,
    "figure.figsize": (10, 5),
    "axes.grid": True,
    "grid.alpha": 0.25
})

def mentes(nev):
    plt.tight_layout()
    plt.savefig(f"diagramok/{nev}.png", dpi=300)
    plt.close()

# 1. Homersekleti idosor

plt.figure()
adat = df.head(200)
plt.plot(adat["sequence"], adat["temperature"],
         label="Mért hőmérséklet", linewidth=1.2)
plt.plot(adat["sequence"], adat["true_temperature"],
         label="Szimulált referencia", alpha=0.6)
plt.axhline(80, color="red", linestyle="--",
            label="Riasztási küszöb")
plt.xlabel("Mintasorszám")
plt.ylabel("Hőmérséklet (°C)")
plt.legend()
mentes("01_homerseklet")

# 2. Meresi zaj eloszlasa

plt.figure()
plt.hist(zaj, bins=30, edgecolor="black")
plt.xlabel("Mérési eltérés (°C)")
plt.ylabel("Gyakoriság (db)")
mentes("02_meresi_zaj")

# 3. Kesleltetes idosora

plt.figure()
plt.plot(df["sequence"], kesleltetes, linewidth=0.7)
plt.xlabel("Mintasorszám")
plt.ylabel("Késleltetés (ms)")
mentes("03_kesleltetes_idosor")

# 4. Kesleltetes eloszlasa

plt.figure()
plt.hist(kesleltetes, bins=40, edgecolor="black")
plt.axvline(kesleltetes.quantile(0.95),
            color="red", linestyle="--", label="P95")
plt.xlabel("Késleltetés (ms)")
plt.ylabel("Gyakoriság (db)")
plt.legend()
mentes("04_kesleltetes_eloszlas")

# 5. Kuszobertek-vizsgalat

plt.figure()
plt.plot(kuszobok["Kuszob_C"],
         kuszobok["Teves_riasztasi_arany_pct"],
         marker="o", label="Téves riasztások")
plt.plot(kuszobok["Kuszob_C"],
         kuszobok["Fel_nem_ismert_hibak_pct"],
         marker="s", label="Fel nem ismert hibák")
plt.xlabel("Riasztási küszöbérték (°C)")
plt.ylabel("Hibaarány (%)")
plt.legend()
mentes("05_kuszobvizsgalat")

# 6. Reakcioido eloszlasa

plt.figure()
plt.hist(reakcio, bins=30, edgecolor="black")
plt.xlabel("Riasztási döntés reakcióideje (ms)")
plt.ylabel("Gyakoriság (db)")
mentes("06_reakcioido")

print("\nAz elemzes befejezodott.")
print("A diagramok es a CSV fajlok elkeszultek.")
