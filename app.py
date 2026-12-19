import streamlit as st
import pandas as pd
import folium
import requests
import time
from geopy.distance import geodesic
from streamlit_folium import st_folium

st.title("Rome Smart Itinerary Planner")
st.write("Fact-based route optimization — zero biased reviews, just real budgets, queues, and timing")

url = "https://docs.google.com/spreadsheets/d/1Hly1RmFTCu3oGH26KDKsAQaa8KH5b-hI/export?format=xlsx"
df = pd.read_excel(url, engine="openpyxl")
df.columns = df.columns.str.strip()

unvisited = list(range(1, len(df)))
route_order = [0]
while unvisited:
    last_idx = route_order[-1]
    last_coords = (df.loc[last_idx, 'Широта'], df.loc[last_idx, 'Долгота'])
    nearest_idx = min(
        unvisited,
        key=lambda i: geodesic(last_coords, (df.loc[i, 'Широта'], df.loc[i, 'Долгота'])).km)
    route_order.append(nearest_idx)
    unvisited.remove(nearest_idx)
df = df.loc[route_order].reset_index(drop=True)
available_categories = df['Категория'].dropna().unique().tolist()
selected_categories = st.sidebar.multiselect(
    "Categories:",
    options=available_categories,
    default=available_categories
)

st.sidebar.header("Traveler Group & Constraints")
num_travelers = st.sidebar.number_input("Number of Travelers:", min_value=1, max_value=10, value=1, step=1)

travelers = []
for i in range(int(num_travelers)):
    with st.sidebar.expander(f"Traveler {i + 1}", expanded=(i == 0)):
        t_age = st.slider("Age:", min_value=1, max_value=90, value=20, key=f"age_{i}")
        t_eu = st.checkbox("EU Citizen", value=True, key=f"eu_{i}")
        t_dis = st.checkbox("Disability / Accessibility Access", value=False, key=f"dis_{i}")
        travelers.append({"age": t_age, "eu": t_eu, "dis": t_dis})
max_budget = st.sidebar.slider("Max Budget (€):", min_value=0, max_value=1000, value=20)
max_hours = st.sidebar.slider("Available time (hrs):", min_value=1.0, max_value=12.0, value=5.0, step=0.5)
tickets_online = st.sidebar.checkbox("Tickets Booked Online", value=True)
rain_mode = st.sidebar.checkbox("Rainy Weather 🌧️", value=False)
transport_mode = st.sidebar.radio("Transport Mode:", ["Walking", "Public Transit / Car"])
start_hour = st.sidebar.slider("Start Hour:", min_value=7, max_value=20, value=10)
visit_date = st.sidebar.date_input("Visit Date:")
day_of_week = visit_date.strftime("%a")  
st.sidebar.caption(f"Selected day: **{day_of_week}**")

total_budget = 0
total_minutes = 0
max_minutes = max_hours * 60
m = folium.Map(location=[41.8902, 12.4922], zoom_start=12, tiles="Esri.WorldStreetMap")
route_coords = []
itinerary_steps = []
selected_places = []

        
for index, row in df.iterrows():
    if rain_mode and row['Под_крышей'] == 'no':
       continue
    if row['Категория'] not in selected_categories:
       continue
    closed_days = str(row['Выходной']).strip()
    if day_of_week in closed_days:  
        continue    
    if len(route_coords) > 0:
        prev_coords = route_coords[-1]
        curr_coords = [row['Широта'], row['Долгота']]
        street_km = geodesic(prev_coords, curr_coords).km * 1.3
        speed_kmh = 4.5 if transport_mode == "Walking" else 18.0
        traffic = 1.4 if (transport_mode != "Walking" and (8 <= start_hour <= 10 or 17 <= start_hour <= 19)) else 1.0
        road_minutes = round((street_km / speed_kmh) * 60 * traffic)
    else:
        road_minutes = 0
    if tickets_online:
       queue_time = row['Очередь_с_билетом']
    else:
       queue_time = row['Очередь_без_билета']
       visit_minutes = row['Время_внутри'] + queue_time
    price = 0
    for person in travelers:
        p_age = person["age"]
        p_eu = person["eu"]
        p_dis = person["dis"]

        if p_dis:
            person_price = row['Вход_для_инвалидов']
        elif p_age <= row['Возраст_ребенка_до']:
            person_price = row['Цена_за_вход_для_детей']
        elif p_eu and p_age <= row['Возраст_молодежи_до'] and p_eu:
            person_price = row['Цена_для_молодежи']
        else:
            person_price = row['Цена_за_вход']

        price += person_price
    queue_time = row['Очередь_с_билетом'] if tickets_online else row['Очередь_без_билета']
    visit_minutes = row['Время_внутри'] + queue_time
    if len(selected_places) > 0:
        prev_row = selected_places[-1]['row']
        street_km = geodesic([prev_row['Широта'], prev_row['Долгота']], [row['Широта'], row['Долгота']]).km * 1.3
        speed_kmh = 4.5 if transport_mode == "Walking" else 18.0
        traffic = 1.4 if (transport_mode != "Walking" and (8 <= start_hour <= 10 or 17 <= start_hour <= 19)) else 1.0
        road_minutes = round((street_km / speed_kmh) * 60 * traffic)
    else:
        road_minutes = 0
    if total_budget + price <= max_budget and total_minutes + visit_minutes + road_minutes <= max_minutes:
       total_budget += price
       total_minutes += visit_minutes + road_minutes
       selected_places.append({
           'row': row,
           'price': price,
           'visit_minutes': visit_minutes
       })      

ordered_places = []
if len(selected_places) > 0:
    remaining = selected_places.copy()
    start_idx = min(range(len(remaining)), key=lambda i: remaining[i]['row']['Долгота'])
    current = remaining.pop(start_idx)
    ordered_places.append(current)
    
    while len(remaining) > 0:
        curr_coords = [current['row']['Широта'], current['row']['Долгота']]
        nearest_idx = min(
            range(len(remaining)),
            key=lambda i: geodesic(curr_coords, [remaining[i]['row']['Широта'], remaining[i]['row']['Долгота']]).km
        )
        current = remaining.pop(nearest_idx)  
        ordered_places.append(current) 

for item in ordered_places:
    row = item['row']
    price = item['price']
    visit_minutes = item['visit_minutes']
    curr_coords = [row['Широта'], row['Долгота']]
    
    if len(route_coords) > 0:
        street_km = geodesic(route_coords[-1], curr_coords).km * 1.3
        speed_kmh = 4.5 if transport_mode == "Walking" else 18.0
        traffic = 1.4 if (transport_mode != "Walking" and (8 <= start_hour <= 10 or 17 <= start_hour <= 19)) else 1.0
        road_minutes = round((street_km / speed_kmh) * 60 * traffic)
    else:
        road_minutes = 0
        
    route_coords.append(curr_coords)
    stop_info = row['Остановка']
    info = f"{row['Достопримечательность']} | {price} € | Visit: ~{visit_minutes} min | 🚏 {stop_info}"
    folium.Marker(location=curr_coords, popup=info, tooltip=row['Достопримечательность']).add_to(m)
    
    step_num = len(itinerary_steps) + 1
    itinerary_steps.append(
        f"**{step_num}. {row['Достопримечательность']}** — Group entry: **{price} €** | "
        f"Visit: ~{visit_minutes} min | Transit: ~{road_minutes} min | 🚏 *{stop_info}*"
    )

@st.cache_data(ttl=3600)
def fetch_road_geometry(coords_tuple, mode):
    coords_str = ";".join([f"{lon},{lat}" for lat, lon in coords_tuple])
    if mode == "Walking":  
        host = "https://routing.openstreetmap.de/routed-foot"
        url = f"{host}/route/v1/driving/{coords_str}?overview=full&geometries=geojson"
    else:
        host = "https://" + "router." + "project-osrm.org"
        url = f"{host}/route/v1/driving/{coords_str}?overview=full&geometries=geojson" 
        
    res = requests.get(url, headers={"User-Agent": "RomePlannerApp/1.0"}, timeout=6).json()
    first_route = next(iter(res.get('routes', [])))
    return [[lat, lon] for lon, lat in first_route['geometry']['coordinates']]
if len(route_coords) > 1:
    try:
        real_road = fetch_road_geometry(tuple(map(tuple, route_coords)), transport_mode)
        folium.PolyLine(locations=real_road, color="blue", weight=4, opacity=0.8).add_to(m)
    except Exception:
        folium.PolyLine(locations=route_coords, color="blue", weight=4, opacity=0.8).add_to(m)

col1, col2 = st.columns(2)
col1.metric("Total budget", f"{total_budget} €", f"Limit: {max_budget} €")
col2.metric("Total time", f"{total_minutes / 60:.1f} ч", f"Limit: {max_hours} hrs")

st_folium(m, width=700, height=500)
st.subheader("📋 Step-by-Step Itinerary")
if len(itinerary_steps) > 0:
    for step in itinerary_steps:
        st.markdown(step)
    clean_steps = [s.replace("**", "").replace("*", "") for s in itinerary_steps]
    itinerary_text = (
        f"ROME SMART ITINERARY\n"
        f"Total Budget: {total_budget} EUR (Limit: {max_budget} EUR)\n"
        f"Total Time: {total_minutes / 60:.1f} hrs (Limit: {max_hours} hrs)\n"
        f"{'-'*40}\n" + "\n\n".join(clean_steps)
    )
    st.download_button(
        label="📥 Download Itinerary (.txt)",
        data=itinerary_text,
        file_name="rome_itinerary.txt",
        mime="text/plain"
    )
else:
    st.info("No attractions fit your current budget and time limits. Try increasing them on the sidebar!")
