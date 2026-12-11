# MQTT-alapú ipari gépállapot-monitorozás

Anomáliadetektáló algoritmusok összehasonlítása, kalibrációja
és statisztikai validációja.

## A projekt célja

A rendszer szimulált ipari hőmérsékleti adatokat állít elő,
MQTT-protokollon keresztül továbbítja azokat, majd
anomáliadetektáló algoritmusokkal feldolgozza és
Streamlit műszerfalon jeleníti meg az eredményeket.

## Főbb funkciók

- Négy szimulációs forgatókönyv
- Termikus átmenetek, mérési zaj, szenzordrift és kiugrások
- Négy anomáliadetektálási konfiguráció
- Közvetlen MQTT-adatfogadás a műszerfalon
- Hiányzó és ismétlődő minták kezelése
- Érvénytelen adatok és sorrendhibák kezelése
- Adatkapcsolati hiba és elavult adatok jelzése
- Automatizált paraméterkalibráció
- Független statisztikai validáció
- Automatizált egység- és integrációs tesztelés

## Telepítés

A futtatáshoz Python és Mosquitto MQTT Broker szükséges.

macOS környezetben a Mosquitto telepítése Homebrew segítségével:

```bash
brew install mosquitto
```

A projekt letöltése és a Python-környezet létrehozása:

```bash
git clone https://github.com/baloghpati-dev/Ipar4_MQTT.git
cd Ipar4_MQTT
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## A rendszer futtatása

A komponenseket négy külön terminálablakban kell elindítani.
Minden terminálban a projekt könyvtárából kell dolgozni.
A Python-komponensekhez aktiválni kell a virtuális környezetet.

### 1. MQTT Broker

```bash
mosquitto -c mosquitto.conf -v
```

### 2. Subscriber

```bash
source .venv/bin/activate
python subscriber.py
```

### 3. Publisher

```bash
source .venv/bin/activate
python publisher.py --scenario overlap --seed 404 --interval 1
```

### 4. Streamlit Dashboard

```bash
source .venv/bin/activate
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

A műszerfal elérhetősége:

http://127.0.0.1:8501

## Szimulációs forgatókönyvek

| Forgatókönyv | Leírás |
|---|---|
| baseline | Jól elkülönülő üzemi állapotok |
| overlap | Átfedő hőmérsékleti eloszlások |
| high_noise | Megnövelt mérési zaj |
| sensor_fault | Szenzordrift és mérési kiugrások |

## Algoritmusok

| Algoritmus | Paraméterek |
|---|---|
| Eredeti fix küszöbérték | 80 °C |
| Kalibrált fix küszöbérték | 78 °C |
| Mozgóátlag | N = 3, küszöb = 77 °C |
| EMA + hiszterézis | alfa = 0,6; felső = 78 °C; alsó = 77 °C |

## Automatizált tesztelés

Egységtesztek futtatása:

```bash
python -m pytest tests/test_detectors.py tests/test_simulation.py tests/test_subscriber.py -v
```

A teljes tesztcsomag futtatásához a Broker és a Subscriber
működése szükséges. A Publishert előtte le kell állítani.

```bash
python -m pytest tests/ -v
```

A tesztcsomag összetétele:

- 19 algoritmusteszt
- 13 szimulációs teszt
- 17 adatfeldolgozási teszt
- 7 MQTT-integrációs teszt

A végleges helyi tesztfuttatás eredménye:
56 passed in 2.11s.

## Paraméterkalibráció

```bash
python calibration.py
```

- 3 szimulációs forgatókönyv
- 3 különböző seed
- 10 800 mérési minta
- 185 vizsgált konfiguráció
- 1 998 000 mintaszintű kiértékelés

Az optimalizálás elsődleges célja az F1-score maximalizálása.
A kiválasztott paraméterek a detectors.py állományban szerepelnek.

## Statisztikai validáció

```bash
python validation_v2.py
```

- 4 szimulációs forgatókönyv
- 5 eltérő seed forgatókönyvenként
- 20 szimulációs futás
- 24 000 mérési minta
- 600 rendellenes üzemi esemény
- 96 000 mintaszintű osztályozási döntés

## Grafikonok előállítása

```bash
python graphs_v2.py
```

A statisztikai eredmények a validacio_v2,
a grafikonok a diagramok_v2 könyvtárban találhatók.

## Összesített validációs eredmények

| Mutató | Eredeti fix | Kalibrált fix | Mozgóátlag | EMA + hiszterézis |
|---|---:|---:|---:|---:|
| Pontosság | 85,70% | 84,00% | 83,91% | 86,13% |
| F1-score | 69,21% | 70,17% | 70,21% | 73,32% |
| FPR | 7,16% | 13,09% | 13,40% | 10,56% |
| FNR | 35,72% | 24,72% | 24,17% | 23,80% |
| Állapotváltások | 4354 | 5510 | 2484 | 2694 |
| Elmulasztott események | 1 | 0 | 0 | 0 |

## A vizsgálat korlátai

A rendszer szimulációs prototípus, nem ipari biztonsági
vezérlőrendszer. A statisztikai eredmények szimulált
adatokra vonatkoznak. A helyi MQTT-környezet nem
modellezi valamennyi valós hálózati körülményt.

Az eredeti rendszerhez tartozó korábbi elemzési állományok
történeti összehasonlítás céljából maradtak a tárolóban.
A továbbfejlesztett változat értékeléséhez a calibration.py,
validation_v2.py és graphs_v2.py programok használandók.

## Készítő

Balogh Patrícia

Széchenyi István Egyetem

Ipar 4.0 technológiák – 2026
