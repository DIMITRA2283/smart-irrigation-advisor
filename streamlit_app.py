import streamlit as st
import requests
import pandas as pd

# ===============================
# ΡΥΘΜΙΣΕΙΣ ΣΕΛΙΔΑΣ
# ===============================
st.set_page_config(page_title="Smart Irrigation Advisor", layout="wide")

st.title("💧 Smart Irrigation Advisor (Έξυπνη Άρδευση)")

# ===============================
# SIDEBAR
# ===============================
with st.sidebar:
    st.header("⚙️ Ρυθμίσεις")

    lat = st.number_input("Latitude", value=39.0, format="%.6f")
    lon = st.number_input("Longitude", value=22.0, format="%.6f")

    crop = st.selectbox("Καλλιέργεια", ["Σιτάρι", "Καλαμπόκι", "Βαμβάκι"], index=0)
    stage = st.selectbox("Στάδιο", ["Αρχικό", "Ανάπτυξη", "Άνθιση"], index=0)
    soil = st.selectbox("Τύπος εδάφους", ["Αμμώδες", "Μέσης σύστασης", "Αργιλώδες"], index=1)
    area = st.number_input("Έκταση (στρέμματα)", min_value=0.1, value=5.0, step=0.5)

    st.divider()
    st.caption("💡 Tip: Δοκίμασε π.χ. Λάρισα ~ lat 39.64, lon 22.42")

# ===============================
# OPEN-METEO: τρέχον + 3ήμερο
# ===============================
def fetch_openmeteo(lat: float, lon: float):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum",
        "forecast_days": 3,
        "timezone": "auto"
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

try:
    data = fetch_openmeteo(lat, lon)
except Exception as e:
    st.error(f"❌ Σφάλμα σύνδεσης με Open-Meteo: {e}")
    st.stop()

current = data.get("current", {})
daily = data.get("daily", {})

if not current or not daily:
    st.error("❌ Δεν βρέθηκαν δεδομένα από Open-Meteo.")
    st.stop()

# ===============================
# ΤΡΕΧΟΝΤΕΣ ΣΥΝΘΗΚΕΣ
# ===============================
temp = float(current.get("temperature_2m", 0))
humidity = float(current.get("relative_humidity_2m", 0))
precip_now = float(current.get("precipitation", 0))
wind = float(current.get("wind_speed_10m", 0))

st.subheader("🌦️ Τρέχοντες Καιρικοί Όροι")
c1, c2, c3, c4 = st.columns(4)
c1.metric("🌡️ Θερμοκρασία (°C)", f"{temp:.1f}")
c2.metric("💧 Υγρασία (%)", f"{humidity:.0f}")
c3.metric("🌧️ Βροχή τώρα (mm)", f"{precip_now:.1f}")
c4.metric("💨 Άνεμος (m/s)", f"{wind:.1f}")

# ===============================
# 3ΗΜΕΡΗ ΠΡΟΓΝΩΣΗ (ΠΙΝΑΚΑΣ)
# ===============================
rows = []
for i in range(min(3, len(daily.get("time", [])))):
    rows.append({
        "Ημερομηνία": daily["time"][i],
        "Tmin (°C)": float(daily["temperature_2m_min"][i]),
        "Tmax (°C)": float(daily["temperature_2m_max"][i]),
        "Βροχή (mm)": float(daily["precipitation_sum"][i]),
    })

df = pd.DataFrame(rows)

st.subheader("📅 Πρόγνωση 3 ημερών")
st.dataframe(df, use_container_width=True, hide_index=True)

total_rain_3d = float(df["Βροχή (mm)"].sum()) if not df.empty else 0.0
avg_tmax_3d = float(df["Tmax (°C)"].mean()) if not df.empty else 0.0
hot_days = int((df["Tmax (°C)"] >= 28).sum()) if not df.empty else 0

# ===============================
# ΑΠΛΗ ΑΠΟΦΑΣΗ ΠΟΤΙΣΜΑΤΟΣ
# ===============================
st.subheader("🚿 Σύσταση Ποτίσματος (ενδεικτική)")

if total_rain_3d >= 10:
    st.success("✅ Δεν προτείνεται πότισμα στο 3ήμερο (αρκετή βροχή).")
elif total_rain_3d >= 5:
    st.info("ℹ️ Υπάρχει μέτρια βροχή στο 3ήμερο. Ίσως χρειαστεί μικρό συμπληρωματικό πότισμα.")
else:
    st.warning("🚿 Λίγη/καθόλου βροχή στο 3ήμερο. Πιθανό πότισμα, ειδικά με ζέστη και αμμώδες έδαφος.")

# ===============================
# AI ΣΥΜΒΟΥΛΟΣ (κανόνες/λογική)
# ===============================
def ai_advisor(crop: str, stage: str, soil: str, area: float,
               temp: float, humidity: float, wind: float,
               total_rain_3d: float, avg_tmax_3d: float, hot_days: int) -> str:
    tips = []

    # Βασικό συμπέρασμα με βάση βροχή
    if total_rain_3d >= 10:
        tips.append("✅ Αναμένεται αρκετή βροχή στο 3ήμερο: απόφυγε πότισμα εκτός αν το έδαφος στραγγίζει πολύ γρήγορα.")
    elif total_rain_3d >= 5:
        tips.append("ℹ️ Μέτρια βροχή στο 3ήμερο: παρακολούθησε την υγρασία εδάφους και κάνε μόνο συμπληρωματικό πότισμα αν χρειαστεί.")
    else:
        tips.append("🚿 Χαμηλή βροχόπτωση στο 3ήμερο: προγραμμάτισε πότισμα ανάλογα με το έδαφος και το στάδιο.")

    # Θερμοκρασία/ζέστη
    if hot_days >= 1 or avg_tmax_3d >= 28:
        tips.append(f"🔥 Υψηλές Tmax (μέσος όρος ~ {avg_tmax_3d:.1f}°C): οι ανάγκες σε νερό αυξάνονται.")
    if temp >= 30:
        tips.append("🔥 Σήμερα είναι πολύ ζεστά: προτίμησε πότισμα νωρίς το πρωί ή μετά τη δύση.")
    if wind >= 7:
        tips.append("💨 Ισχυρός άνεμος: απόφυγε πότισμα με εκτοξευτήρες τις ώρες με αέρα (απώλειες/ανομοιομορφία).")

    # Υγρασία αέρα (ενδεικτική)
    if humidity <= 35:
        tips.append("💧 Πολύ χαμηλή υγρασία αέρα: αυξημένη εξατμισοδιαπνοή, έλεγξε νωρίτερα για στρες.")
    elif humidity >= 75:
        tips.append("💧 Υψηλή υγρασία αέρα: συνήθως χαμηλότερες απώλειες νερού, μην υπερποτίζεις.")

    # Έδαφος
    if soil == "Αμμώδες":
        tips.append("🏜️ Αμμώδες έδαφος: κρατά λιγότερο νερό → συχνότερα και μικρότερα ποτίσματα.")
    elif soil == "Αργιλώδες":
        tips.append("🧱 Αργιλώδες έδαφος: κρατά περισσότερο νερό → πιο αραιά ποτίσματα, προσοχή στον υπερκορεσμό.")
    else:
        tips.append("🌱 Έδαφος μέσης σύστασης: ισορροπημένη κατακράτηση/στράγγιση, πότισμα με βάση τις καιρικές συνθήκες.")

    # Στάδιο καλλιέργειας
    if stage in ["Ανάπτυξη", "Άνθιση"]:
        tips.append("🌾 Κρίσιμο στάδιο: στόχευσε σε σταθερή υγρασία, ειδικά αν έχει ζέστη.")
    else:
        tips.append("🌱 Αρχικό στάδιο: συνήθως χρειάζεται ήπιο/ελεγχόμενο πότισμα.")

    # Καλλιέργεια
    if crop == "Καλαμπόκι":
        tips.append("🌽 Καλαμπόκι: ευαίσθητο σε έλλειψη νερού κοντά στην άνθιση/καρπόδεση.")
    elif crop == "Βαμβάκι":
        tips.append("🧵 Βαμβάκι: απόφυγε υπερβολικό πότισμα που οδηγεί σε υπερβολική βλάστηση.")
    else:
        tips.append("🌾 Σιτάρι: πρόσεξε ιδιαίτερα σε ανάπτυξη/άνθιση αν οι θερμοκρασίες ανεβαίνουν.")

    # Πρόταση “πρακτικής” (ενδεικτική, όχι πραγματικός υπολογισμός λίτρων)
    if total_rain_3d < 5 and (avg_tmax_3d >= 26 or hot_days >= 1):
        if soil == "Αμμώδες":
            tips.append(f"🧪 Πρακτικά: σκέψου 2 ποτίσματα μικρά μέσα στο 3ήμερο (έκταση {area:.1f} στρ.).")
        else:
            tips.append(f"🧪 Πρακτικά: 1 πότισμα μέτριο μπορεί να αρκεί (έκταση {area:.1f} στρ.).")

    tips.append(f"📌 Ρυθμίσεις: Καλλιέργεια={crop}, Στάδιο={stage}, Έδαφος={soil}, Έκταση={area:.1f} στρ.")
    return "\n\n".join(tips)

st.subheader("🤖 AI Σύμβουλος")
st.info(ai_advisor(crop, stage, soil, area, temp, humidity, wind, total_rain_3d, avg_tmax_3d, hot_days))

st.caption("Σημείωση: Η εφαρμογή είναι εκπαιδευτική/ενδεικτική. Για πραγματικές αποφάσεις χρειάζεται τοπική παρατήρηση/γεωπονική αξιολόγηση.")



