import numpy as np
import matplotlib.pyplot as plt

mu = 0
sigma = 2

x = np.linspace(-8, 8, 1000)
y = (1 / (sigma * np.sqrt(2 * np.pi))) * \
    np.exp(-((x - mu)**2) / (2 * sigma**2))

plt.figure(figsize=(9, 5))

plt.fill_between(x, y, where=(abs(x) <= 6),
                 color="#dce8f2", label="±3σ: 99,73%")

plt.fill_between(x, y, where=(abs(x) <= 4),
                 color="#adc8df", label="±2σ: 95,45%")

plt.fill_between(x, y, where=(abs(x) <= 2),
                 color="#729fc7", label="±1σ: 68,27%")

plt.plot(x, y, color="#244d72", linewidth=2)

for value in [-6, -4, -2, 0, 2, 4, 6]:
    plt.axvline(value, color="gray",
                linestyle="--", linewidth=0.7)

plt.xticks([-6, -4, -2, 0, 2, 4, 6])
plt.xlabel("Mérési zaj, ε (°C)")
plt.ylabel("Valószínűségi sűrűség (1/°C)")
plt.title("μ = 0 °C, σ = 2 °C")
plt.ylim(bottom=0)
plt.legend()
plt.tight_layout()

plt.savefig("06_normalis_eloszlas.svg",
            bbox_inches="tight")
plt.savefig("06_normalis_eloszlas.png",
            dpi=300, bbox_inches="tight")

plt.show()

