import time
import json
import threading
from collections import deque

import streamlit as st
import pandas as pd
import altair as alt
import paho.mqtt.client as mqtt


BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "ipar4/gep01/allapot"

ALGORITHMS = {
    "fixed_80": "Fix 80 °C",
    "fixed_78": "Fix 78 °C",
    "moving_average": "Mozgóátlag",
    "ema_hysteresis": "EMA + hiszterézis"
}


class LiveMQTT:

    def __init__(self):
        self.lock = threading.Lock()
        self.records = deque(maxlen=5000)
        self.connected = False
        self.last_received = None
        self.run_id = None
        self.last_sequence = 0
        self.total_received = 0
        self.rejected = 0

        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2
        )

        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message

        self.client.reconnect_delay_set(
            min_delay=1,
            max_delay=10
        )

        self.client.connect_async(BROKER, PORT, 60)
        self.client.loop_start()

    def on_connect(
        self, client, userdata, flags,
        reason_code, properties
    ):
        with self.lock:
            self.connected = reason_code == 0

        if reason_code == 0:
            client.subscribe(TOPIC, qos=1)

    def on_disconnect(
        self, client, userdata, flags,
        reason_code, properties
    ):
        with self.lock:
            self.connected = False

    def on_message(self, client, userdata, msg):

        try:
            data = json.loads(msg.payload.decode())

            required = {
                "run_id", "scenario", "sequence",
                "timestamp", "temperature",
                "true_temperature", "fault",
                "fixed_80", "fixed_78",
                "moving_average", "ema_hysteresis",
                "ma_value", "ema_value",
                "latency_ms", "reaction_ms",
                "missing_samples"
            }

            if not isinstance(data, dict):
                raise ValueError("Invalid message")

            if not required.issubset(data):
                raise ValueError("Missing fields")

            if type(data["sequence"]) is not int:
                raise ValueError("Invalid sequence")

            for key in ["fault", *ALGORITHMS]:
                if type(data[key]) is not bool:
                    raise ValueError("Invalid state")

            with self.lock:

                if data["run_id"] != self.run_id:
                    self.records.clear()
                    self.run_id = data["run_id"]
                    self.last_sequence = 0
                    self.total_received = 0
                    self.rejected = 0

                if data["sequence"] <= self.last_sequence:
                    self.rejected += 1
                    return

                self.records.append(data)
                self.last_sequence = data["sequence"]
                self.last_received = time.monotonic()
                self.total_received += 1

        except (ValueError, TypeError, KeyError):
            with self.lock:
                self.rejected += 1

    def snapshot(self):
        with self.lock:
            return (
                list(self.records),
                self.connected,
                self.last_received,
                self.total_received,
                self.rejected
            )


@st.cache_resource
def get_mqtt_client():
    return LiveMQTT()


def calculate_metrics(df, algorithm):

    truth = df["fault"].astype(bool)
    prediction = df[algorithm].astype(bool)

    tp = int((truth & prediction).sum())
    tn = int((~truth & ~prediction).sum())
    fp = int((~truth & prediction).sum())
    fn = int((truth & ~prediction).sum())

    accuracy = (tp + tn) / len(df)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    fpr = fp / (fp + tn) if fp + tn else None
    fnr = fn / (fn + tp) if fn + tp else None

    f1 = (
        2 * tp / (2 * tp + fp + fn)
        if 2 * tp + fp + fn else None
    )

    def percentage(value):
        return (
            round(value * 100, 2)
            if value is not None else None
        )

    return {
        "Algoritmus": ALGORITHMS[algorithm],
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "Pontosság (%)": percentage(accuracy),
        "Precision (%)": percentage(precision),
        "Recall (%)": percentage(recall),
        "F1 (%)": percentage(f1),
        "FPR (%)": percentage(fpr),
        "FNR (%)": percentage(fnr)
    }


st.set_page_config(
    page_title="Ipar 4.0 - Gépmonitorozás V2",
    layout="wide"
)

st.title("Ipari gépállapot-monitorozás V2")
st.caption(
    "GEP01 | TEMP_01 | Közvetlen MQTT-adatfogadás"
)

mqtt_live = get_mqtt_client()


@st.fragment(run_every="1s")
def dashboard():

    records, connected, last_received, total, rejected = (
        mqtt_live.snapshot()
    )

    if connected:
        st.success("MQTT Broker: csatlakoztatva")
    else:
        st.error("MQTT Broker: nincs kapcsolat")

    if not records:
        st.info("Várakozás az MQTT-üzenetekre...")
        return

    df = pd.DataFrame(records)
    latest = df.iloc[-1]

    st.caption(
        f"Forgatókönyv: {latest['scenario']} | "
        f"MQTT-témakör: {TOPIC}"
    )

    age = time.monotonic() - last_received

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Mért hőmérséklet",
        f"{latest['temperature']:.2f} °C"
    )

    c2.metric(
        "EMA szűrt érték",
        f"{latest['ema_value']:.2f} °C"
    )

    c3.metric(
        "MQTT késleltetés",
        f"{latest['latency_ms']:.2f} ms"
    )

    c4.metric("Fogadott minták", total)

    stale = not connected or age > 3

    if stale:
        st.warning(
            f"Adatkapcsolati hiba – "
            f"utolsó adat: {age:.1f} másodperce"
        )
    else:
        st.info(
            "Aktív adatfolyam – "
            f"utolsó adat: {age:.1f} másodperce"
        )

    st.subheader("Algoritmusok aktuális állapota")

    columns = st.columns(4)

    for column, (key, name) in zip(
        columns, ALGORITHMS.items()
    ):
        with column:
            st.write(name)

            if stale:
                st.warning("Elavult adat")
            elif latest[key]:
                st.error("RIASZTÁS")
            else:
                st.success("NORMÁL")

    st.divider()

    recent = df.tail(120).copy()

    st.subheader("Hőmérsékleti adatok és zajszűrés")

    chart_data = recent.melt(
        id_vars=["sequence"],
        value_vars=[
            "temperature",
            "true_temperature",
            "ma_value",
            "ema_value"
        ],
        var_name="Adatsor",
        value_name="Hőmérséklet"
    )

    chart = alt.Chart(chart_data).mark_line().encode(
        x=alt.X("sequence:Q", title="Mintasorszám"),
        y=alt.Y(
            "Hőmérséklet:Q",
            scale=alt.Scale(zero=False),
            title="Hőmérséklet (°C)"
        ),
        color="Adatsor:N",
        tooltip=[
            "sequence",
            "Adatsor",
            "Hőmérséklet"
        ]
    )

    st.altair_chart(
        chart.properties(height=350),
        width="stretch"
    )

    st.subheader("Riasztások időbeli összehasonlítása")

    alarm_data = recent[
        ["sequence", "fault", *ALGORITHMS]
    ].copy()

    for column in ["fault", *ALGORITHMS]:
        alarm_data[column] = (
            alarm_data[column].astype(int)
        )

    st.line_chart(
        alarm_data.set_index("sequence"),
        height=250
    )

    st.subheader("Algoritmusok teljesítménye")

    metrics = [
        calculate_metrics(df, algorithm)
        for algorithm in ALGORITHMS
    ]

    st.dataframe(
        pd.DataFrame(metrics),
        width="stretch",
        hide_index=True
    )

    st.caption(
        "A mutatók a memóriában tárolt "
        f"{len(df)} mérési mintára vonatkoznak. "
        "A referenciaállapot a szimulációból származik."
    )

    st.subheader("Kommunikációs teljesítmény")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Átlagos késleltetés",
        f"{df['latency_ms'].mean():.2f} ms"
    )

    c2.metric(
        "P95 késleltetés",
        f"{df['latency_ms'].quantile(0.95):.2f} ms"
    )

    c3.metric(
        "Hiányzó minták",
        int(latest["missing_samples"])
    )

    c4.metric("Elutasított üzenetek", rejected)

    st.line_chart(
        recent.set_index("sequence")["latency_ms"],
        height=200
    )

    st.subheader("Legutóbbi MQTT-üzenetek")

    st.dataframe(
        df.tail(15).iloc[::-1],
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Mérési adatok exportálása (CSV)",
        df.to_csv(index=False),
        file_name="mqtt_dashboard_v2.csv",
        mime="text/csv"
    )


dashboard()

