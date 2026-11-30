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

@st.cache_data
def get_route_segment(coords1, coords2, mode, start_hour):
    ors_key = "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6IjY5OTgzMDM0ODFhOTQzYzdiNDBkZmE5MzVkNWUyYzgyIiwiaCI6Im11cm11cjY0In0="
    profile = "foot-walking" if mode == "Пешком" else "driving-car"
    lon1, lat1 = coords1[1], coords1[0]
    lon2, lat2 = coords2[1], coords2[0]
    host = "https://api.heigit.org/openrouteservice"
    url = f"{host}/v2/directions/{profile}/geojson"
    headers = {
        "Authorization": ors_key,
        "Content-Type": "application/json"
    }
    body = {
        "coordinates": [[lon1, lat1], [lon2, lat2]]
    }
    
    try:
        raw_res = requests.post(url, json=body, headers=headers, timeout=5)
        time.sleep(1.5)
        if raw_res.status_code != 200:
            raise ValueError(f"Код {raw_res.status_code}: {raw_res.text}")
            
        response = raw_res.json()
        feature = response['features'][0]
        base_minutes = feature['properties']['summary']['duration'] / 60
        raw_coords = feature['geometry']['coordinates']
        road_points = [[pt[1], pt[0]] for pt in raw_coords]
    except Exception as e:
        st.warning(f"Маршрут построен по прямой (ошибка API: {e})")
        street_km = geodesic(coords1, coords2).km * 1.3
        speed_kmh = 4.5 if mode == "Пешком" else 18.0
        base_minutes = (street_km / speed_kmh) * 60
        road_points = [coords1, coords2]
    if mode != "Пешком" and (8 <= start_hour <= 10 or 17 <= start_hour <= 19):
        traffic_multiplier = 1.4
    else:
        traffic_multiplier = 1.0
    return round(base_minutes * traffic_multiplier), road_points
        
for index, row in df.iterrows():
    if rain_mode and row['Под_крышей'] == 'Нет':
       continue
    if len(route_coords) > 0:
        prev_coords = route_coords[-1]
        curr_coords = [row['Широта'], row['Долгота']]
        road_minutes, segment_points = get_route_segment(prev_coords, curr_coords, transport_mode, start_hour)
    else:
        road_minutes = 0 
        segment_points = []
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


    if len(route_coords) > 1:
        ors_coords = [[pt[1], pt[0]] for pt in route_coords]
        profile = "foot-walking" if transport_mode == "Пешком" else "driving-car"
    
        url = "https://api.heigit.org/openrouteservice/v2/directions/{profile}/geojson"
        headers = {"Authorization": "ТВОЙ_КЛЮЧ_ORS", "Content-Type": "application/json"}
    
        try:
            res = requests.post(url, json={"coordinates": ors_coords}, headers=headers, timeout=5)
            if res.status_code == 200:
                raw_line = res.json()['features'][0]['geometry']['coordinates']
                real_road = [[pt[1], pt[0]] for pt in raw_line]
                folium.PolyLine(locations=real_road, color="blue", weight=4, opacity=0.8).add_to(m)
            else:
                st.warning(f"Ответ сервера дорог: {res.status_code} — {res.text}")
                folium.PolyLine(locations=route_coords, color="blue", weight=4, opacity=0.8).add_to(m)
        except Exception as e:
            st.warning(f"Ошибка соединения: {e}")
            folium.PolyLine(locations=route_coords, color="blue", weight=4, opacity=0.8).add_to(m)

col1, col2 = st.columns(2)
col1.metric("Итоговый бюджет", f"{total_budget} €", f"Лимит: {max_budget} €")
col2.metric("Затраченное время", f"{total_minutes / 60:.1f} ч", f"Лимит: {max_hours} ч")

st_folium(m, width=700, height=500)
