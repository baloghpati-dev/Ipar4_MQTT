from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


SOURCE = Path("validacio_v2")
OUTPUT = Path("diagramok_v2")
OUTPUT.mkdir(exist_ok=True)

summary = pd.read_csv(
    SOURCE / "validation_summary.csv"
)

details = pd.read_csv(
    SOURCE / "validation_details.csv"
)

algorithms = [
    "original_80",
    "calibrated_fixed",
    "moving_average",
    "ema_hysteresis"
]

labels = [
    "Fix 80 °C",
    "Fix 78 °C",
    "Mozgóátlag",
    "EMA + hiszterézis"
]

colors = [
    "#64748b",
    "#d97706",
    "#2563eb",
    "#059669"
]

scenarios = [
    "baseline",
    "overlap",
    "high_noise",
    "sensor_fault"
]

scenario_labels = [
    "Alapmodell",
    "Átfedő",
    "Erős zaj",
    "Szenzorhiba"
]

overall = (
    summary[summary["scenario"] == "ALL"]
    .set_index("algorithm")
    .loc[algorithms]
)

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white"
})


def save(fig, filename):
    fig.tight_layout()
    fig.savefig(
        OUTPUT / filename,
        dpi=300,
        bbox_inches="tight"
    )
    plt.close(fig)
    print("Elkeszult:", filename)


# 1. F1-score forgatokonyvenkent

fig, ax = plt.subplots(figsize=(11, 6))

x = np.arange(len(scenarios))
width = 0.19

for i, algorithm in enumerate(algorithms):

    values = (
        summary[summary["algorithm"] == algorithm]
        .set_index("scenario")
        .loc[scenarios, "f1"] * 100
    )

    bars = ax.bar(
        x + (i - 1.5) * width,
        values,
        width,
        label=labels[i],
        color=colors[i]
    )

    ax.bar_label(
        bars,
        fmt="%.1f",
        fontsize=8,
        padding=2
    )

ax.set_xticks(x, scenario_labels)
ax.set_ylabel("F1-score (%)")
ax.set_ylim(0, 115)
ax.set_title("Algoritmusok teljesítménye forgatókönyvenként")
ax.legend(loc="upper center", ncol=4, fontsize=9)
ax.grid(axis="y", alpha=0.2)

save(fig, "01_f1_forgatokonyvek.png")


# 2. Osszesitett teljesitmeny

fig, ax = plt.subplots(figsize=(11, 6))

metrics = ["accuracy", "precision", "recall", "f1"]

metric_labels = [
    "Pontosság",
    "Precision",
    "Recall",
    "F1-score"
]

x = np.arange(len(metrics))

for i, algorithm in enumerate(algorithms):

    values = overall.loc[algorithm, metrics] * 100

    bars = ax.bar(
        x + (i - 1.5) * width,
        values,
        width,
        label=labels[i],
        color=colors[i]
    )

    ax.bar_label(
        bars,
        fmt="%.1f",
        fontsize=8,
        padding=2
    )

ax.set_xticks(x, metric_labels)
ax.set_ylabel("Teljesítmény (%)")
ax.set_ylim(0, 110)
ax.set_title("Az algoritmusok összesített teljesítménye")
ax.legend(loc="upper center", ncol=4, fontsize=9)
ax.grid(axis="y", alpha=0.2)

save(fig, "02_osszesitett_teljesitmeny.png")


# 3. Teves riasztasok es fel nem ismert mintak

fig, ax = plt.subplots(figsize=(10, 5))

x = np.arange(len(algorithms))

bars1 = ax.bar(
    x - 0.18,
    overall["fpr"] * 100,
    0.36,
    label="Téves riasztási arány (FPR)",
    color="#2563eb"
)

bars2 = ax.bar(
    x + 0.18,
    overall["fnr"] * 100,
    0.36,
    label="Fel nem ismert hibás minták (FNR)",
    color="#dc2626"
)

ax.bar_label(bars1, fmt="%.2f", padding=3)
ax.bar_label(bars2, fmt="%.2f", padding=3)

ax.set_xticks(x, labels)
ax.set_ylabel("Hibaarány (%)")
ax.set_ylim(0, 48)
ax.set_title("Téves pozitív és negatív besorolások aránya")
ax.legend()
ax.grid(axis="y", alpha=0.2)

save(fig, "03_hibaaranyok.png")


# 4. Felismeresi keses

fig, ax = plt.subplots(figsize=(9, 5))

bars = ax.bar(
    labels,
    overall["mean_detection_delay"],
    color=colors
)

ax.bar_label(bars, fmt="%.3f", padding=4)
ax.set_ylim(0, 2.6)
ax.set_ylabel("Felismerési késés (minta)")
ax.set_title("Átlagos felismerési késés")
ax.grid(axis="y", alpha=0.2)

save(fig, "04_felismeresi_keses.png")


# 5. Riasztasi allapotvaltasok

fig, ax = plt.subplots(figsize=(9, 5))

bars = ax.bar(
    labels,
    overall["alarm_transitions"],
    color=colors
)

ax.bar_label(bars, fmt="%d", padding=4)

ax.set_ylim(
    0,
    overall["alarm_transitions"].max() * 1.15
)

ax.set_ylabel("Állapotváltások száma (db)")
ax.set_title("Riasztási állapotváltások összehasonlítása")
ax.grid(axis="y", alpha=0.2)

save(fig, "05_allapotvaltasok.png")


# 6. Atfedo homersekleti eloszlasok

fig, ax = plt.subplots(figsize=(10, 5))

data = details[
    (details["scenario"] == "overlap")
    & (details["algorithm"] == "original_80")
]

normal = data.loc[
    ~data["fault"], "temperature"
]

fault = data.loc[
    data["fault"], "temperature"
]

bins = np.linspace(
    data["temperature"].min(),
    data["temperature"].max(),
    45
)

ax.hist(
    normal,
    bins=bins,
    density=True,
    alpha=0.6,
    color="#2563eb",
    label="Normál üzemi állapot"
)

ax.hist(
    fault,
    bins=bins,
    density=True,
    alpha=0.6,
    color="#dc2626",
    label="Hibás üzemi állapot"
)

ax.axvline(
    78,
    color="black",
    linestyle="--",
    label="Kalibrált fix küszöb"
)

ax.set_xlabel("Mért hőmérséklet (°C)")
ax.set_ylabel("Valószínűségsűrűség")
ax.set_title("Az üzemi állapotok átfedő hőmérsékleti eloszlásai")
ax.legend()

save(fig, "06_atfedo_eloszlasok.png")


# 7. Zajszures idobeli szemleltetese

fig, ax = plt.subplots(figsize=(12, 6))

data = details[
    (details["scenario"] == "overlap")
    & (details["seed"] == 404)
    & (details["sequence"] <= 120)
]

ema = data[
    data["algorithm"] == "ema_hysteresis"
]

ma = data[
    data["algorithm"] == "moving_average"
]

ax.plot(
    ema["sequence"],
    ema["temperature"],
    color="#94a3b8",
    linewidth=1,
    label="Mért hőmérséklet"
)

ax.plot(
    ema["sequence"],
    ema["true_temperature"],
    color="#dc2626",
    linestyle="--",
    label="Referencia-hőmérséklet"
)

ax.plot(
    ma["sequence"],
    ma["filtered_value"],
    color="#2563eb",
    linewidth=2,
    label="Mozgóátlag"
)

ax.plot(
    ema["sequence"],
    ema["filtered_value"],
    color="#059669",
    linewidth=2,
    label="EMA"
)

ax.set_xlabel("Mintasorszám")
ax.set_ylabel("Hőmérséklet (°C)")
ax.set_title("A zajszűrés hatása az átfedő forgatókönyvben")
ax.legend(ncol=2)
ax.grid(alpha=0.2)

save(fig, "07_zajszures.png")

print("\nMind a het grafikon elkeszult.")

