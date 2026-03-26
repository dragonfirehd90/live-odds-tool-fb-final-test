import streamlit as st
import requests
import pandas as pd
import time
import streamlit.components.v1 as components

SPORT_ID = 1

BASE_URLS = [
    "https://1xlite-24536.bar/service-api/LiveFeed/Get1x2_VZip",
    "https://1xfun888bet.com/service-api/LiveFeed/Get1x2_VZip",
    "https://1xlite-243523.top/service-api/LiveFeed/Get1x2_VZip",
    "https://1xlite-305683.top/service-api/LiveFeed/Get1x2_VZip"
]

headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept-Encoding": "identity"
}

# ================= STATE =================
if "last_alert" not in st.session_state:
    st.session_state.last_alert = set()

if "last_goals" not in st.session_state:
    st.session_state.last_goals = {}

# ================= UI =================
st.set_page_config(page_title="Football Under Tool", layout="wide")

st.markdown("""
<style>
[data-testid="stDataFrame"] div {
    font-size: 12px;
}
[data-testid="stDataFrame"] th, 
[data-testid="stDataFrame"] td {
    padding: 4px 6px;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ FOOTBALL UNDER TOOL (SMART ALERT)")
placeholder = st.empty()

# ================= FETCH =================
def fetch_football():
    for base in BASE_URLS:
        url = f"{base}?sports={SPORT_ID}&count=40&lng=vi&gr=819&mode=4&country=43&getEmpty=true&virtualSports=true&noFilterBlockEvent=true"

        try:
            res = requests.get(url, headers=headers, timeout=10)
            data = res.json()
            if data.get("Value"):
                break
        except:
            continue
    else:
        return []

    rows = []

    for match in data.get("Value", []):
        try:
            league = match.get("LE", "")
            match_name = f"{match.get('O1')} vs {match.get('O2')}"

            sc = match.get("SC", {})
            minute = int(sc.get("TS", 0)) // 60

            score1 = sc.get("FS", {}).get("S1", 0)
            score2 = sc.get("FS", {}).get("S2", 0)
            goals = score1 + score2
            score = f"{score1}-{score2}"

            markets = []
            markets.extend(match.get("E", []))
            for ae in match.get("AE", []):
                markets.extend(ae.get("ME", []))

            for e in markets:
                odd = e.get("C")
                g = e.get("G")
                t = e.get("T")
                line = e.get("P", 0)

                half = None

                if (g == 15 and t == 12) or (g == 2 and t == 8):
                    if minute < 45:
                        half = "H1"

                elif g == 17 and t == 10:
                    if minute >= 45:
                        half = "FT"

                if not half:
                    continue

                if odd and 1.016 <= odd <= 1.03:

                    remaining = round(line - goals, 2)

                    # 🔥 FILTER CHÍNH Ở ĐÂY
                    if remaining < 2.5:
                        continue

                    bet = f"U{line} ({remaining})"

                    rows.append({
                        "League": league,
                        "Match": match_name,
                        "Score": score,
                        "Bet": bet,
                        "Odds": odd,
                        "Half": half,
                        "Minute": minute,
                        "Line": line,
                        "Goals": goals
                    })

        except:
            continue

    return rows


def get_data():
    return pd.DataFrame(fetch_football())

# ================= RULE =================
def check_red(row):
    minute = row["Minute"]
    line = row["Line"]
    goals = row["Goals"]
    odd = row["Odds"]

    diff = line - goals

    if minute == 0:
        return 0

    is_h1 = minute < 45
    is_h2 = minute >= 45

    if odd <= 1.03 and diff >= 2.5:
        if is_h1 and 30 <= minute < 45:
            return 1
        if is_h2 and minute >= 75:
            return 1

    if is_h2 and minute >= 66:
        if odd == 1.016 and diff >= 3.5:
            return 1

    return 0

# ================= LOOP =================
while True:

    df = get_data()
    current_time = time.strftime('%H:%M:%S')

    goal_changed_matches = set()

    if not df.empty:

        # detect goal change
        for _, row in df.iterrows():
            match = row["Match"]
            goals = row["Goals"]

            prev = st.session_state.last_goals.get(match)

            if prev is not None and goals != prev:
                goal_changed_matches.add(match)

            st.session_state.last_goals[match] = goals

        df["is_red"] = df.apply(check_red, axis=1)

        df["is_goal_odds"] = df.apply(
            lambda row: 1 if row["Match"] in goal_changed_matches and row["Odds"] == 1.016 else 0,
            axis=1
        )

        df = df.sort_values(by=["is_red", "Odds"], ascending=[False, True])

    placeholder.empty()

    with placeholder.container():

        col1, col2 = st.columns(2)
        col1.metric("📊 Total Kèo", len(df))
        col2.metric("⏱ Time", current_time)

        if not df.empty:

            red_matches = set(df[df["is_red"] == 1]["Match"])
            new_alerts = red_matches - st.session_state.last_alert

            if new_alerts:
                st.session_state.last_alert = red_matches

                components.html("""
                <script>
                if (Notification.permission !== "granted") {
                    Notification.requestPermission();
                } else {
                    new Notification("🚨 KÈO ĐỎ!", {
                        body: "Có trận thỏa điều kiện!",
                    });
                }
                </script>
                """)

            display_df = df.drop(columns=["Line", "Goals", "is_red", "is_goal_odds"])

            def highlight(row):
                idx = row.name

                if df.loc[idx, "is_red"] == 1:
                    return ["background-color: red; color: white; font-weight: bold;"] * len(row)

                if df.loc[idx, "is_goal_odds"] == 1:
                    return ["background-color: orange; color: black; font-weight: bold;"] * len(row)

                if row["Odds"] == 1.016:
                    return ["background-color: #00FF00; color: black;"] * len(row)

                return [""] * len(row)

            styled_df = display_df.style.apply(highlight, axis=1)

            st.dataframe(styled_df, use_container_width=True)

            st.image(
                "https://i.postimg.cc/RVLWvVdd/z7658233744619-e035e149dfc2b04d2daec6a468b40b68.jpg",
                use_container_width=True
            )

        else:
            st.warning("⚠️ Không có kèo")

    time.sleep(5)