import streamlit as st
import pandas as pd
import folium
import requests
import time
from geopy.distance import geodesic
from streamlit_folium import st_folium

st.title("Планировщик маршрутов по Риму")
st.write("Подбор достопримечательностей - бюджет и время.")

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


st.sidebar.header("Параметры туриста")
tourist_age = st.sidebar.slider("Возраст:", min_value=1, max_value=90, value=20)
is_eu_citizen = st.sidebar.checkbox("Гражданин ЕС", value=True)
has_disability = st.sidebar.checkbox("Инвалидность", value=False)
max_budget = st.sidebar.slider("Максимальный бюджет (€):", min_value=0, max_value=60, value=20)
max_hours = st.sidebar.slider("Свободное время (ч):", min_value=1.0, max_value=12.0, value=5.0, step=0.5)
tickets_online = st.sidebar.checkbox("Билеты куплены онлайн", value=True)
rain_mode = st.sidebar.checkbox("Ожидается дождь 🌧️", value=False)
transport_mode = st.sidebar.radio("Способ передвижения:", ["Пешком", "Общественный транспорт / Авто"])
start_hour = st.sidebar.slider("Час начала прогулки:", min_value=7, max_value=20, value=10)

total_budget = 0
total_minutes = 0
max_minutes = max_hours * 60
m = folium.Map(location=[41.8902, 12.4922], zoom_start=12, tiles="Esri.WorldStreetMap")
route_coords = []


        
for index, row in df.iterrows():
    if rain_mode and row['Под_крышей'] == 'Нет':
       continue
    if len(route_coords) > 0:
        prev_coords = route_coords[-1]
        curr_coords = [row['Широта'], row['Долгота']]
        street_km = geodesic(prev_coords, curr_coords).km * 1.3
        speed_kmh = 4.5 if transport_mode == "Пешком" else 18.0
        traffic = 1.4 if (transport_mode != "Пешком" and (8 <= start_hour <= 10 or 17 <= start_hour <= 19)) else 1.0
        road_minutes = round((street_km / speed_kmh) * 60 * traffic)
    else:
        road_minutes = 0
    if tickets_online:
       queue_time = row['Очередь_с_билетом']
    else:
       queue_time = row['Очередь_без_билета']
    visit_minutes = row['Время_внутри'] + queue_time
    if has_disability:
       price = row['Вход_для_инвалидов']
    elif tourist_age < row['Возраст_ребенка_до']:
         price = row['Цена_за_вход_для_детей']
    elif tourist_age <= row['Возраст_молодежи_до'] and is_eu_citizen:
         price = row['Цена_для_молодежи']
    else:
         price = row['Цена_за_вход']

    if total_budget + price <= max_budget and total_minutes + visit_minutes + road_minutes <= max_minutes:
       total_budget += price
       total_minutes += visit_minutes + road_minutes
       info = f"{row['Достопримечательность']} | {price} € | ~{visit_minutes} мин | Дорога: ~{road_minutes} мин" 
       folium.Marker(
           location=[row['Широта'], row['Долгота']],
           popup=info,
           tooltip=row['Достопримечательность']
       ).add_to(m)
       route_coords.append([row['Широта'], row['Долгота']])


@st.cache_data(ttl=3600)
def fetch_road_geometry(coords_tuple, mode):
    coords_str = ";".join([f"{lon},{lat}" for lat, lon in coords_tuple])
    mode_path = "routed-foot" if mode == "Пешком" else "routed-car"
    host = "https://project-osrm.org"
    profile = "foot" if mode == "Пешком" else "driving"
    url = f"{host}/route/v1/{profile}/{coords_str}?overview=full&geometries=geojson"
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
col1.metric("Итоговый бюджет", f"{total_budget} €", f"Лимит: {max_budget} €")
col2.metric("Затраченное время", f"{total_minutes / 60:.1f} ч", f"Лимит: {max_hours} ч")

st_folium(m, width=700, height=500)
