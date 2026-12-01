**🇮🇹 Rome Smart Itinerary Planner**


I am a prospective student for a Bachelor's degree in Economics, 
and I find such project really helpful for those who want to explore Italy in the most logical and vivid way.


An interactive, constraint-based travel route generator for Rome, Italy. Unlike traditional travel platforms, 
this app eliminates biased star ratings and subjective user reviews—building personalized itineraries strictly 
around hard facts, real-time costs, and time optimization.


**🔗 Live Demo:** [Open Interactive Web App](https://requirementstxt-qggtntn5drs4hyzcfpzaaa.streamlit.app/)


**Core Concept & Value Proposition**

Tourists and students often overspend or waste hours in queues due to hidden ticket rules and unoptimized routes. 
This planner сan help to solve these problems saving your budget and time.
* Zero Subjective Bias: No reviews or ratings—only verified ticket prices, opening logic, queue estimates, and indoor/outdoor status.
* Dynamic EU Pricing Engine: Automatically calculates personalized entry fees based on age thresholds,
  EU citizenship discounts (e.g., 18–25 youth tariffs), and accessibility rules.
* Time & Traffic Modeling: Accounts for average visit duration, online vs. walk-in queue times, peak-hour traffic multipliers, and real street-network routing.
* Weather-Aware Filtering: Adapts routes for rainy days by prioritizing covered landmarks and museums.


**Tech Stack & Architecture**
* Language & Data Processing: Python, `pandas`, `openpyxl` (live synchronization with a cloud relational dataset).
* Geospatial & Routing: `geopy`, `folium`, `streamlit-folium`, OSRM Street Routing API.
* Frontend & Deployment: Streamlit Community Cloud.


**Future Vision**
* Public Transit & Ticket Optimization: Integrating Rome's public transport network to automatically compare
  single tickets and optimize transit legs over long walking loops.
  Also I would like to add tips regarding the directions on how to reach every place.
* Curated Thematic Itineraries: Building specialized, fact-checked routes beyond standard tourist traps
  (e.g., Ancient Rome, Hidden Gems, Gastronomy, Seasonal/Christmas Routes).
* Live Weather API Integration: Connecting automated forecast data to dynamically adjust indoor/outdoor recommendations by travel date.
* Regional & National Scaling: Expanding the relational dataset from Rome to the broader Lazio region (Tivoli, Ostia) and major Italian student/tourist hubs.


**Roadmap & Looking for Teammates**
This project is currently a working MVP built by an incoming Economics undergraduate.
I am looking to collaborate with motivated students/builders (for portfolios and upcoming hackathons) on the next phase:
* UX/UI Design: Redesigning the prototype into a clean, modern web/mobile interface with fact-based attraction cards.
* Frontend Development: Building a custom frontend connected to the Python optimization backend.
* Tourism / Cultural Heritage Specialist: To help curate authentic local spots, design thematic routes,
  and verify museum entry rules, free-entry days, and realistic visit durations.

**Interested in collaborating?
Feel free to open an issue or reach out!**
