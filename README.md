# MQTT-alapú ipari gépállapot-monitorozás

## A projekt célja

A projekt az Ipar 4.0 technológiák tantárgy gyakorlati feladatának keretében készült. Célja egy MQTT-alapú gépállapot-monitorozó rendszer megvalósítása, tesztelése és statisztikai validációja szimulált hőmérsékleti adatok alkalmazásával.

## Alkalmazott technológiák

- Python
- Eclipse Mosquitto
- Eclipse Paho MQTT
- Streamlit
- Pandas
- NumPy
- Matplotlib
- JSON és CSV

## A rendszer paraméterei

- Normál referencia-hőmérséklet: 65 °C
- Túlmelegedési referencia-hőmérséklet: 90 °C
- Riasztási küszöbérték: 80 °C
- Mérési zaj várható értéke: 0 °C
- Mérési zaj szórása: 2 °C
- Névleges mintavételi időköz: 1 másodperc
- MQTT szolgáltatási szint: QoS 1
- MQTT Broker: 127.0.0.1:1883
- MQTT-témakör: ipar4/gep01/homerseklet

## Telepítés

A rendszer futtatásához Python és Eclipse Mosquitto szükséges.

A projekt könyvtárában hozzunk létre virtuális környezetet:

    python3 -m venv .venv

A virtuális környezet aktiválása macOS alatt:

    source .venv/bin/activate

A szükséges Python-függőségek telepítése:

    python -m pip install -r requirements.txt

## A rendszer indítása

A komponenseket külön terminálablakokban kell elindítani, a projekt könyvtárából. A Python-programok futtatása előtt minden érintett terminálban aktiválni kell a virtuális környezetet.

1. MQTT Broker:

    mosquitto -c mosquitto.conf -v

2. Subscriber:

    python subscriber.py

3. Publisher:

    python publisher.py

4. Streamlit műszerfal:

    python -m streamlit run dashboard.py --server.address 127.0.0.1

A műszerfal böngészőből érhető el:

http://127.0.0.1:8501

Új mérés indítása előtt a meglévő meresek.csv fájlt archiválni kell, amennyiben korábbi mérési adatokat tartalmaz.

## Statisztikai validáció

Az eredeti mérési adatok elemzése:

    python elemzes.py

Az ismételt szimulációs vizsgálatok futtatása működő MQTT Broker mellett:

    python ismetelt_teszt.py

Az elméleti normális eloszlás grafikonjának előállítása:

    python normalis_eloszlas.py

Az ismételt tesztelés előtt a korábbi validációs eredmények biztonsági mentése javasolt.

## Mérési eredmények

- Elsődleges mérés: 1225 rekord.
- Ismételt szimulációk: 4 × 1200 rekord.
- Összes vizsgált rekord: 6025.
- Osztályozási pontosság 80 °C-os küszöbértéknél: 100%.
- Téves pozitív besorolások: 0.
- Téves negatív besorolások: 0.

Az eredmények a vizsgált szimulációs feltételekre vonatkoznak, és nem jelentenek általános ipari működési garanciát.

## Korlátok

A rendszer fizikai érzékelők nélkül, helyi számítógépes környezetben működik. A megvalósítás nem tartalmaz fizikai beavatkozást vagy automatikus gépvezérlést. A helyi MQTT-konfiguráció nem üzemi, biztonságkritikus alkalmazásra készült.

