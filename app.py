import streamlit as st
import requests, hashlib, time, tempfile, os
from datetime import date, timedelta

st.set_page_config(page_title="Travel Deal Finder", page_icon="✈️", layout="wide")
DUFFEL_URL = "https://api.duffel.com/air/offer_requests"
HOTELBEDS_URL = "https://api-mtls.test.hotelbeds.com/hotel-api/1.0/hotels"

def secret(name):
    try:
        return str(st.secrets[name]).strip()
    except Exception:
        return None

def search_duffel(origin, destination, dep, ret, adults, children, child_age, cabin):
    token = secret("DUFFEL_ACCESS_TOKEN")
    if not token:
        st.error("Add DUFFEL_ACCESS_TOKEN in Streamlit Secrets.")
        return []
    passengers = [{"type": "adult"} for _ in range(adults)]
    passengers += [{"age": int(child_age)} for _ in range(children)]
    payload = {"data": {
        "slices": [
            {"origin": origin.strip().upper(), "destination": destination.strip().upper(), "departure_date": dep.isoformat()},
            {"origin": destination.strip().upper(), "destination": origin.strip().upper(), "departure_date": ret.isoformat()}
        ],
        "passengers": passengers, "cabin_class": cabin, "max_connections": 2
    }}
    headers = {"Authorization": f"Bearer {token}", "Duffel-Version": "v2",
               "Accept": "application/json", "Content-Type": "application/json"}
    try:
        r = requests.post(DUFFEL_URL, params={"return_offers": "true"}, json=payload, headers=headers, timeout=60)
        if r.status_code >= 400:
            st.error(f"Duffel API error ({r.status_code})")
            st.json(r.json())
            return []
        data = r.json().get("data", {})
        st.info("Duffel sandbox offers are not live market fares." if not data.get("live_mode") else "Duffel response is live_mode=true; verify account mode.")
        return data.get("offers", [])
    except requests.RequestException as e:
        st.error(f"Duffel connection error: {e}")
        return []

def flight_rows(offers):
    rows = []
    for o in offers:
        carriers, legs = [], []
        for sl in o.get("slices", []):
            for seg in sl.get("segments", []):
                c = seg.get("operating_carrier", {}).get("name") or seg.get("marketing_carrier", {}).get("name")
                if c and c not in carriers: carriers.append(c)
                legs.append(f'{seg.get("origin", {}).get("iata_code","")}–{seg.get("destination", {}).get("iata_code","")} | {seg.get("departing_at","")} → {seg.get("arriving_at","")}')
        rows.append({"Airline": ", ".join(carriers), "Route/schedule": "\n".join(legs),
                     "Fare": f'{o.get("total_currency","")} {float(o.get("total_amount",0) or 0):,.2f}',
                     "Offer ID": o.get("id",""), "Expires": o.get("expires_at","")})
    return rows

def search_hotelbeds(checkin, checkout, adults, codes):
    names = ["HOTELBEDS_API_KEY", "HOTELBEDS_API_SECRET", "HOTELBEDS_CERT", "HOTELBEDS_PRIVATE_KEY"]
    vals = {n: secret(n) for n in names}
    missing = [n for n,v in vals.items() if not v]
    if missing:
        st.error("Missing Hotelbeds Secrets: " + ", ".join(missing))
        return []
    try:
        hotel_ids = [int(x.strip()) for x in codes.split(",") if x.strip()]
    except ValueError:
        st.error("Hotel codes must be numeric, separated by commas.")
        return []
    if not hotel_ids:
        st.error("Enter at least one Hotelbeds hotel code.")
        return []
    cert_path = key_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".pem", delete=False, encoding="utf-8") as f:
            f.write(vals["HOTELBEDS_CERT"] + "\n"); cert_path = f.name
        with tempfile.NamedTemporaryFile(mode="w", suffix=".key", delete=False, encoding="utf-8") as f:
            f.write(vals["HOTELBEDS_PRIVATE_KEY"] + "\n"); key_path = f.name
        os.chmod(cert_path, 0o600); os.chmod(key_path, 0o600)
        sig_input = f'{vals["HOTELBEDS_API_KEY"]}{vals["HOTELBEDS_API_SECRET"]}{int(time.time())}'
        signature = hashlib.sha256(sig_input.encode()).hexdigest()
        headers = {"Api-key": vals["HOTELBEDS_API_KEY"], "X-Signature": signature,
                   "Accept": "application/json", "Accept-Encoding": "gzip", "Content-Type": "application/json"}
        body = {"stay": {"checkIn": checkin.isoformat(), "checkOut": checkout.isoformat()},
                "occupancies": [{"rooms": 1, "adults": int(adults), "children": 0}],
                "hotels": {"hotel": hotel_ids}}
        r = requests.post(HOTELBEDS_URL, headers=headers, json=body,
                          cert=(cert_path, key_path), timeout=60)
        try: data = r.json()
        except ValueError: data = {"response": r.text[:2500]}
        if r.status_code >= 400:
            st.error(f"Hotelbeds API error ({r.status_code})")
            st.json(data)
            return []
        return data.get("hotels", {}).get("hotels", [])
    except requests.exceptions.SSLError:
        st.error("mTLS certificate error. Check that the certificate and private key match and the certificate is associated with this API key.")
    except requests.RequestException as e:
        st.error(f"Hotelbeds connection error: {e}")
    except Exception as e:
        st.error(f"Hotelbeds setup/response error: {e}")
    finally:
        for f in (cert_path, key_path):
            if f and os.path.exists(f):
                try: os.remove(f)
                except OSError: pass
    return []

def hotel_rows(hotels):
    out = []
    for h in hotels:
        for room in h.get("rooms", []):
            for rate in room.get("rates", []):
                out.append({"Hotel": h.get("name",""), "Category": h.get("categoryName",h.get("categoryCode","")),
                            "Destination": h.get("destinationName",h.get("destinationCode","")),
                            "Room": room.get("name",room.get("code","")),
                            "Board": rate.get("boardName",rate.get("boardCode","")),
                            "Price": rate.get("sellingRate",rate.get("net","")),
                            "Currency": h.get("currency",""), "Rate type": rate.get("rateType",""),
                            "Cancellation starts": (rate.get("cancellationPolicies") or [{}])[0].get("from","See policy"),
                            "Rate key": rate.get("rateKey","")})
    return out

st.title("✈️ AI Travel Deal Finder & Marketing Agent")
st.caption("Duffel flights + Hotelbeds hotel availability (test environment)")
with st.sidebar:
    st.header("Search requirements")
    origin = st.text_input("Origin airport (IATA)", "DEL")
    destination = st.text_input("Destination airport (IATA)", "BKK")
    departure = st.date_input("Departure / hotel check-in", date.today()+timedelta(days=45))
    return_date = st.date_input("Return / hotel check-out", date.today()+timedelta(days=52))
    adults = st.number_input("Adults", 1, 9, 2)
    children = st.number_input("Children (flight search)", 0, 8, 0)
    child_age = st.number_input("Age to use for each child (2–17)", 2, 17, 8)
    cabin = st.selectbox("Cabin class", ["economy","premium_economy","business","first"])
    st.divider()
    st.subheader("Hotelbeds")
    hotel_codes = st.text_input("Hotelbeds numeric hotel codes", "3424, 168")
    st.caption("These codes come from Hotelbeds' documentation example. This searches only the listed hotel codes, not every hotel in a city.")

if return_date <= departure:
    st.error("Check-out/return date must be after check-in/departure.")
    st.stop()
a,b,c,d = st.columns(4)
a.metric("Route", f"{origin.upper()} → {destination.upper()}")
b.metric("Nights", (return_date-departure).days)
c.metric("Travellers", adults+children)
d.metric("Cabin", cabin.replace("_"," ").title())

left,right = st.columns(2)
with left:
    if st.button("🔎 Search flights (Duffel)", type="primary", use_container_width=True):
        with st.spinner("Searching Duffel..."):
            st.session_state.flight_results = search_duffel(origin,destination,departure,return_date,int(adults),int(children),int(child_age),cabin)
            st.session_state.flight_done = True
with right:
    if st.button("🏨 Search hotels (Hotelbeds)", use_container_width=True):
        with st.spinner("Searching Hotelbeds test availability..."):
            st.session_state.hotel_results = search_hotelbeds(departure,return_date,int(adults),hotel_codes)
            st.session_state.hotel_done = True

if st.session_state.get("flight_done"):
    st.subheader("✈️ Duffel flight offers")
    fr = flight_rows(st.session_state.get("flight_results",[]))
    if fr: st.dataframe(fr,use_container_width=True,hide_index=True)
    else: st.info("No Duffel offers returned for this search.")

if st.session_state.get("hotel_done"):
    st.subheader("🏨 Hotelbeds availability results")
    hr = hotel_rows(st.session_state.get("hotel_results",[]))
    if hr:
        st.dataframe([{k:v for k,v in x.items() if k!="Rate key"} for x in hr],use_container_width=True,hide_index=True)
        with st.expander("Show rate keys (technical)"):
            for x in hr:
                st.write(f'{x["Hotel"]} — {x["Rate type"]}')
                st.code(x["Rate key"])
    else:
        st.info("No hotel rates returned for these codes and dates. Try other Hotelbeds codes/dates.")
st.divider()
st.caption("Hotelbeds evaluation/test results are not live customer prices. This app does not make bookings. City-wide hotel discovery/content mapping, check-rate, booking, currency conversion and social publishing are not enabled.")
