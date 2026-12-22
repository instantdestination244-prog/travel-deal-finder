import streamlit as st
from datetime import date, timedelta

st.set_page_config(page_title="Travel Deal Finder", page_icon="✈️", layout="wide")

st.title("✈️ AI Travel Deal Finder & Marketing Agent")
st.caption("MVP prototype • Delhi (DEL) • Domestic + International")
st.warning("DEMO MODE: prices and packages below are illustrative mock data, not live fares or hotel availability. Connect approved supplier APIs before advertising.")

with st.sidebar:
    st.header("Search requirements")
    origin = st.text_input("Origin airport", "DEL")
    destination = st.text_input("Destination / city", "Bangkok")
    departure = st.date_input("Departure date", date.today() + timedelta(days=45))
    return_date = st.date_input("Return date", date.today() + timedelta(days=52))
    adults = st.number_input("Adults", min_value=1, max_value=9, value=2)
    children = st.number_input("Children", min_value=0, max_value=8, value=0)
    stars = st.multiselect("Hotel star rating", [3, 4, 5], default=[3, 4])
    popularity = st.selectbox("Hotel popularity preference", ["Best rated", "Most reviewed", "Best value"])
    currency = st.selectbox("Display currency", ["INR", "USD"], index=0)
    markup = st.number_input("Markup per person (₹)", min_value=0, max_value=100000, value=3000, step=500)
    margin_pct = st.number_input("Additional markup (%)", min_value=0.0, max_value=100.0, value=5.0, step=0.5)

nights = (return_date - departure).days
total_travellers = adults + children

if return_date <= departure:
    st.error("Return date must be after departure date.")
    st.stop()
if not stars:
    st.error("Select at least one hotel star category.")
    st.stop()

st.subheader("Search summary")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Route", f"{origin} → {destination}")
c2.metric("Duration", f"{nights} nights")
c3.metric("Travellers", str(total_travellers))
c4.metric("Hotel category", ", ".join(f"{x}★" for x in stars))

if st.button("🔎 Find travel deals", type="primary", use_container_width=True):
    st.session_state["searched"] = True

if st.session_state.get("searched"):
    # Illustrative demo values only. Replace with live supplier adapters.
    flight_options = [
        {"name": "Option A • Lowest fare", "airline": "Example Air", "fare": 18500, "baggage": "15 kg (demo)", "times": "Non-stop / sample schedule"},
        {"name": "Option B • Convenient timing", "airline": "Sample Airways", "fare": 22400, "baggage": "20 kg (demo)", "times": "1 stop / sample schedule"},
        {"name": "Option C • Flexible", "airline": "Demo Airlines", "fare": 26700, "baggage": "25 kg (demo)", "times": "Non-stop / sample schedule"},
    ]
    hotels = [
        {"name": "Budget Stay (demo)", "stars": 3, "rating": 8.1, "reviews": 1250, "night": 3200},
        {"name": "Popular Central Hotel (demo)", "stars": 4, "rating": 8.7, "reviews": 2840, "night": 5100},
        {"name": "Premium Resort (demo)", "stars": 5, "rating": 9.1, "reviews": 980, "night": 8900},
    ]
    hotels = [h for h in hotels if h["stars"] in stars]
    st.divider()
    st.subheader("✈️ Flight comparison")
    st.dataframe(flight_options, use_container_width=True, hide_index=True)
    st.subheader("🏨 Hotel shortlist")
    st.dataframe(hotels, use_container_width=True, hide_index=True)

    st.subheader("📦 Package combinations")
    packages = []
    for f in flight_options:
        for h in hotels:
            base_pp = f["fare"] + (h["night"] * max(nights, 1) / max(adults, 1))
            sell_pp = base_pp * (1 + margin_pct / 100) + markup
            packages.append({
                "Package": f'{h["stars"]}★ • {h["name"]}',
                "Flight": f["name"],
                "Hotel rating": f'{h["rating"]}/10 ({h["reviews"]:,} reviews)',
                "Estimated cost/person (₹)": round(base_pp),
                "Suggested selling/person (₹)": round(sell_pp),
                "Gross markup/person (₹)": round(sell_pp - base_pp),
            })
    packages.sort(key=lambda x: x["Suggested selling/person (₹)"])
    st.dataframe(packages, use_container_width=True, hide_index=True)

    chosen = st.selectbox("Choose package for marketing draft", packages, format_func=lambda p: f'{p["Package"]} — ₹{p["Suggested selling/person (₹)"]:,}/person')
    selling = chosen["Suggested selling/person (₹)"]
    st.subheader("🎨 Marketing draft")
    caption = (
        f"🌴 {destination.upper()} GETAWAY FROM DELHI!\\n"
        f"Enjoy {nights} nights with a {chosen['Package']} stay and return flights.\\n"
        f"Starting from ₹{selling:,} per person (illustrative estimate).\\n"
        f"Travel: {departure.strftime('%d %b %Y')} – {return_date.strftime('%d %b %Y')}\\n"
        "Message us for a live quote. Prices and availability must be reconfirmed before booking."
    )
    st.text_area("Social caption", caption, height=160)
    st.info("Poster design is represented by this campaign brief in the MVP. Connect Canva or a design-template service to render editable artwork.")
    st.subheader("✅ Approval gate")
    approved = st.checkbox("I have independently rechecked live flight/hotel prices, taxes, baggage, room type and cancellation rules, and approve this draft.")
    if approved:
        st.success("Approved in this local demo. No post has been published.")
        st.button("Publish (disabled in demo)", disabled=True, help="Publishing requires connected social accounts and an approved publishing integration.")
    else:
        st.caption("Publishing remains locked until approval. In this prototype, no external account is connected.")

st.divider()
st.caption("Next integration steps: Duffel/flight consolidator adapter • Hotelbeds/Expedia/your B2B hotel API • Supabase persistence • n8n workflow • Canva creative • Meta/Metricool publishing.")

