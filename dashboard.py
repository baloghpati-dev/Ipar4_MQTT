import time
import streamlit as st
import pandas as pd
import altair as alt

st.set_page_config(
    page_title="Ipar 4.0 - Gepmonitorozas",
    layout="wide"
)

st.title("Ipari gépállapot-monitorozás")
st.caption("Gépazonosító: GEP01 | Érzékelő: TEMP_01")

@st.fragment(run_every="1s")
def dashboard():
    try:
        df = pd.read_csv("meresek.csv")
    except (FileNotFoundError, pd.errors.EmptyDataError,
            pd.errors.ParserError):
        st.warning("Várakozás a mérési adatokra...")
        return

    if df.empty:
        st.warning("Még nincs mérési adat.")
        return

    latest = df.iloc[-1]
    temperature = float(latest["temperature"])
    latency = float(latest["latency_ms"])

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Hőmérséklet", f"{temperature:.2f} °C")
    c2.metric("Riasztási küszöb", "80 °C")
    c3.metric("MQTT késleltetés", f"{latency:.2f} ms")
    c4.metric("Fogadott minták", len(df))

    if time.time() - float(latest["timestamp"]) > 3:
        st.warning("Adatkapcsolati hiba")
    elif temperature >= 80:
        st.error("Túlmelegedés – riasztás")
    else:
        st.success("Normál üzemi állapot")

    st.divider()

    recent = df.tail(120).copy()
    recent["ido"] = pd.to_datetime(
        recent["timestamp"], unit="s", utc=True
    ).dt.tz_convert("Europe/Budapest")

    st.subheader("Hőmérséklet alakulása")

    line = alt.Chart(recent).mark_line(
        color="#1683c4"
    ).encode(
        x=alt.X("ido:T", title="Idő"),
        y=alt.Y(
            "temperature:Q",
            title="Hőmérséklet (°C)",
            scale=alt.Scale(domain=[50, 105])
        ),
        tooltip=["sequence", "temperature"]
    )

    threshold = alt.Chart(
        pd.DataFrame({"limit": [80]})
    ).mark_rule(
        color="red",
        strokeDash=[6, 4]
    ).encode(y="limit:Q")

    st.altair_chart(
        (line + threshold).properties(height=320),
        use_container_width=True
    )

    st.subheader("MQTT kommunikációs késleltetés")
    st.line_chart(
        recent.set_index("ido")["latency_ms"],
        height=230
    )

    st.subheader("Mérési statisztikák")
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Átlaghőmérséklet",
        f"{df['temperature'].mean():.2f} °C"
    )
    c2.metric(
        "Átlagos késleltetés",
        f"{df['latency_ms'].mean():.2f} ms"
    )
    c3.metric(
        "95. percentilis",
        f"{df['latency_ms'].quantile(0.95):.2f} ms"
    )
    c4.metric(
        "Maximum késleltetés",
        f"{df['latency_ms'].max():.2f} ms"
    )

    st.subheader("Legutóbbi mérési adatok")
    st.dataframe(
        df.tail(15).iloc[::-1],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Mérési adatok letöltése (CSV)",
        df.to_csv(index=False),
        file_name="meresek.csv",
        mime="text/csv"
    )

dashboard()
