import streamlit as st
import requests
from datetime import date, timedelta

st.set_page_config(page_title="Travel Deal Finder", page_icon="✈️", layout="wide")

DUFFEL_URL = "https://api.duffel.com/air/offer_requests"

def get_duffel_token():
    try:
        return st.secrets["DUFFEL_ACCESS_TOKEN"]
    except Exception:
        return None

def search_duffel(origin, destination, departure, return_date, adults, children, child_age, cabin):
    token = get_duffel_token()
    if not token:
        st.error("Duffel token not found. Add DUFFEL_ACCESS_TOKEN in Streamlit → App settings → Secrets.")
        return []

    passengers = [{"type": "adult"} for _ in range(adults)]
    passengers += [{"age": int(child_age)} for _ in range(children)]

    payload = {
        "data": {
            "slices": [
                {
                    "origin": origin.strip().upper(),
                    "destination": destination.strip().upper(),
                    "departure_date": departure.isoformat()
                },
                {
                    "origin": destination.strip().upper(),
                    "destination": origin.strip().upper(),
                    "departure_date": return_date.isoformat()
                }
            ],
            "passengers": passengers,
            "cabin_class": cabin,
            "max_connections": 2
        }
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Duffel-Version": "v2",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(
            DUFFEL_URL,
            params={"return_offers": "true"},
            json=payload,
            headers=headers,
            timeout=60
        )
        if response.status_code >= 400:
            try:
                detail = response.json()
            except Exception:
                detail = response.text
            st.error(f"Duffel API error ({response.status_code}): {detail}")
            return []

        result = response.json().get("data", {})
        if result.get("live_mode") is True:
            st.warning("This response is marked live_mode=true. Verify your account mode before using any result.")
        else:
            st.info("Duffel test mode: these are sandbox offers, not real bookable market fares.")
        return result.get("offers", [])

    except requests.exceptions.Timeout:
        st.error("Duffel took too long to respond. Please try again.")
    except requests.exceptions.RequestException as exc:
        st.error(f"Could not connect to Duffel: {exc}")
    except Exception as exc:
        st.error(f"Unexpected response problem: {exc}")
    return []

def offer_to_row(offer):
    carriers = []
    route_parts = []
    for slice_item in offer.get("slices", []):
        for segment in slice_item.get("segments", []):
            carrier = segment.get("operating_carrier", {}).get("name") or segment.get("marketing_carrier", {}).get("name")
            if carrier and carrier not in carriers:
                carriers.append(carrier)
            origin = segment.get("origin", {}).get("iata_code", "")
            destination = segment.get("destination", {}).get("iata_code", "")
            dep = segment.get("departing_at", "")
            arr = segment.get("arriving_at", "")
            route_parts.append(f"{origin}–{destination} | {dep} → {arr}")
    amount = float(offer.get("total_amount", 0) or 0)
    currency = offer.get("total_currency", "")
    return {
        "Airline / operating carrier": ", ".join(carriers) or "Carrier details not supplied",
        "Route and schedule": "\n".join(route_parts),
        "Total fare": f"{currency} {amount:,.2f}",
        "Currency": currency,
        "Amount (API currency)": amount,
        "Offer ID": offer.get("id", ""),
        "Expires at": offer.get("expires_at", "Not supplied"),
        "Live mode": offer.get("live_mode", False),
        "_offer": offer
    }

st.title("✈️ AI Travel Deal Finder & Marketing Agent")
st.caption("Flight search connected to Duffel • Delhi-origin workflow")

with st.sidebar:
    st.header("Search requirements")
    origin = st.text_input("Origin airport (IATA code)", "DEL")
    destination = st.text_input("Destination airport (IATA code)", "BKK")
    departure = st.date_input("Departure date", date.today() + timedelta(days=45))
    return_date = st.date_input("Return date", date.today() + timedelta(days=52))
    adults = st.number_input("Adults", min_value=1, max_value=9, value=2)
    children = st.number_input("Children", min_value=0, max_value=8, value=0)
    child_age = st.number_input("Age to use for each child (2–17)", min_value=2, max_value=17, value=8)
    cabin = st.selectbox("Cabin class", ["economy", "premium_economy", "business", "first"])
    stars = st.multiselect("Hotel star rating", [3, 4, 5], default=[3, 4])
    popularity = st.selectbox("Hotel popularity preference", ["Best rated", "Most reviewed", "Best value"])
    markup = st.number_input("Markup per person (₹)", min_value=0, max_value=100000, value=3000, step=500)
    margin_pct = st.number_input("Additional markup (%)", min_value=0.0, max_value=100.0, value=5.0, step=0.5)

nights = (return_date - departure).days
total_travellers = adults + children

if return_date <= departure:
    st.error("Return date must be after departure date.")
    st.stop()
if not origin.strip() or not destination.strip():
    st.error("Enter origin and destination airport IATA codes, such as DEL and BKK.")
    st.stop()
if not stars:
    st.error("Select at least one hotel star category.")
    st.stop()

st.subheader("Search summary")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Route", f"{origin.upper()} → {destination.upper()}")
c2.metric("Duration", f"{nights} nights")
c3.metric("Travellers", str(total_travellers))
c4.metric("Cabin", cabin.replace("_", " ").title())

if st.button("🔎 Search live Duffel connection", type="primary", use_container_width=True):
    with st.spinner("Requesting flight offers from Duffel..."):
        st.session_state["duffel_offers"] = search_duffel(
            origin, destination, departure, return_date,
            int(adults), int(children), int(child_age), cabin
        )
        st.session_state["searched"] = True

if st.session_state.get("searched"):
    offers = st.session_state.get("duffel_offers", [])
    st.divider()
    st.subheader("✈️ Duffel flight offers")

    if offers:
        rows = [offer_to_row(offer) for offer in offers]
        rows.sort(key=lambda row: row["Amount (API currency)"])
        display_rows = [
            {k: row[k] for k in ["Airline / operating carrier", "Route and schedule", "Total fare", "Offer ID", "Expires at"]}
            for row in rows
        ]
        st.dataframe(display_rows, use_container_width=True, hide_index=True)
        st.caption("Always display the full operating-carrier name and verify baggage, fare conditions and expiry before quoting.")
        chosen_index = st.selectbox(
            "Select an offer for the package estimate",
            range(len(rows)),
            format_func=lambda i: f'{rows[i]["Airline / operating carrier"]} — {rows[i]["Total fare"]}'
        )
        chosen_row = rows[chosen_index]
        st.session_state["selected_flight"] = chosen_row
        st.info(f"Selected Duffel offer: {chosen_row['Offer ID']} • {chosen_row['Total fare']}")
    else:
        st.warning("Duffel returned no offers for this search. Try different dates, route or cabin class.")
        st.session_state.pop("selected_flight", None)

    st.subheader("🏨 Hotel shortlist")
    st.info("Hotel results are not connected yet. Do not treat the sample hotel figures as current availability or prices.")
    hotels = [
        {"name": "Budget Stay (illustrative only)", "stars": 3, "rating": 8.1, "reviews": 1250, "night": 3200},
        {"name": "Popular Central Hotel (illustrative only)", "stars": 4, "rating": 8.7, "reviews": 2840, "night": 5100},
        {"name": "Premium Resort (illustrative only)", "stars": 5, "rating": 9.1, "reviews": 980, "night": 8900},
    ]
    hotels = [h for h in hotels if h["stars"] in stars]
    st.dataframe(hotels, use_container_width=True, hide_index=True)

    if offers and st.session_state.get("selected_flight"):
        st.subheader("📦 Indicative package estimate")
        st.warning("Hotel values below are placeholders. Flight fare is from the Duffel response and may be in a currency other than INR; no currency conversion is performed.")
        chosen = st.session_state["selected_flight"]
        flight_total = chosen["Amount (API currency)"]
        currency = chosen["Currency"]
        flight_per_person = flight_total / max(total_travellers, 1)
        packages = []
        for hotel in hotels:
            hotel_total = hotel["night"] * max(nights, 1)
            hotel_per_person = hotel_total / max(adults, 1)
            base_pp = flight_per_person + hotel_per_person
            sell_pp = base_pp * (1 + margin_pct / 100) + markup
            packages.append({
                "Hotel": hotel["name"],
                "Hotel rating": f'{hotel["rating"]}/10 ({hotel["reviews"]:,} reviews)',
                f"Flight/person ({currency})": round(flight_per_person, 2),
                "Placeholder hotel/person (₹)": round(hotel_per_person),
                "Indicative sell/person (mixed currencies)": round(sell_pp, 2),
            })
        st.dataframe(packages, use_container_width=True, hide_index=True)
        st.caption("Do not publish the mixed-currency package estimate. Connect a hotel supplier and a verified currency conversion source before producing a customer price.")

st.divider()
st.caption("Duffel flight search is connected through Streamlit Secrets. Hotel supplier, currency conversion, poster generation and social publishing are not connected yet.")
