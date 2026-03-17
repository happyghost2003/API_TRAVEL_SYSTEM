from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import httpx
import math
import os
import csv
import re
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Serper Location Search API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def calculate_haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 1)

def get_saved_places_keys():
    csv_file = "vietnam_travel_google.csv"
    saved_keys = set()
    if os.path.isfile(csv_file):
        try:
            with open(csv_file, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Sensitive match by Name + Address (normalized)
                    name = row.get("Name", "").strip().lower()
                    addr = row.get("Address", "").strip().lower()
                    if name:
                        saved_keys.add(f"{name}|{addr}")
        except Exception as e:
            print(f"DEBUG: Error reading CSV for keys: {e}")
    return saved_keys

@app.get("/")
async def read_root():
    return {"status": "ok", "message": "Backend is running (Async)"}

@app.get("/api/places/nearby")
async def get_nearby_places(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    query: str = Query(..., description="Search query")
):
    # Use environment variable if available, otherwise fallback to hardcoded for testing
    api_key = os.environ.get("SERPER_API_KEY") or "715be08653412ffe16bb232c0ec297bc34db0ebf"
    
    url = "https://google.serper.dev/maps"
    payload = {
        "q": query,
        "ll": f"@{lat},{lng},15z",
        "gl": "vn",
        "hl": "vi"
    }
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json"
    }
    
    print(f"DEBUG: Initiating Serper request with query: {query}")
    async with httpx.AsyncClient() as client:
        try:
            print(f"DEBUG: Sending POST to {url}...")
            # Added a shorter timeout to fail fast
            response = await client.post(url, headers=headers, json=payload, timeout=10.0)
            print(f"DEBUG: Received response with status: {response.status_code}")
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            print(f"DEBUG: HTTP Error from Serper: {e.response.text}")
            raise HTTPException(status_code=e.response.status_code, detail=f"Serper API responded with an error: {e.response.text}")
        except httpx.RequestError as e:
            print(f"DEBUG: Request error: {str(e)}")
            raise HTTPException(status_code=503, detail=f"Request to Serper failed: {str(e)}")
        except Exception as e:
            print(f"DEBUG: Unexpected error: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Internal Server Error during Serper lookup: {str(e)}")
            
    print("DEBUG: Parsing JSON response...")
    data = response.json()
    places = data.get("places", [])
    print(f"DEBUG: Found {len(places)} places.")
    
    saved_keys = get_saved_places_keys()
    
    result = []
    for place in places:
        title = place.get("title", "")
        address = place.get("address", "")
        p_lat = place.get("latitude")
        p_lng = place.get("longitude")
        
        # Check if already saved
        key = f"{title.strip().lower()}|{address.strip().lower()}"
        is_saved = key in saved_keys
        
        distance = calculate_haversine(lat, lng, p_lat, p_lng) if p_lat and p_lng else 0.0
        
        result.append({
            "title": title,
            "address": address,
            "rating": place.get("rating"),
            "ratingCount": place.get("ratingCount"),
            "thumbnailUrl": place.get("thumbnailUrl"),
            "website": place.get("website"),
            "phoneNumber": place.get("phoneNumber"),
            "openingHours": place.get("openingHours"),
            "latitude": p_lat,
            "longitude": p_lng,
            "priceLevel": place.get("priceLevel"),
            "is_saved": is_saved,
            "distance_km": distance
        })
        
    return result

class PlaceSaveRequest(BaseModel):
    destination: str
    places: List[dict]

@app.post("/api/places/save")
async def save_places_to_csv(request: PlaceSaveRequest):
    csv_file = "vietnam_travel_google.csv"
    
    # New Header format: Destination,Name,Cost,Đánh giá,Address,Latitude,Longitude
    
    try:
        file_exists = os.path.isfile(csv_file)
        
        def extract_max_price(price_str):
            if not price_str:
                return "null"
            # Matches numbers like 100.000 or 500,000 or 200000
            prices = re.findall(r'\d+(?:[\.,]\d+)?', price_str)
            if not prices:
                return "null"
            # Normalize to number for comparison (remove . or ,)
            try:
                numeric_prices = [float(p.replace('.', '').replace(',', '')) for p in prices]
                max_val = max(numeric_prices)
                # Format back with . as thousand separator if it looked like a VND price
                return f"{int(max_val):,}".replace(',', '.')
            except:
                return "null"

        # Get fresh keys to avoid duplicates in this specific save operation
        saved_keys = get_saved_places_keys()
        newly_saved_count = 0

        with open(csv_file, mode='a', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            
            # If for some reason the file is empty/new, write header (Refined)
            if not file_exists or os.path.getsize(csv_file) == 0:
                writer.writerow(["Destination", "Name", "Cost", "Đánh giá", "Address", "Latitude", "Longitude"])
            
            for place in request.places:
                name = place.get("title", "")
                address = place.get("address", "")
                
                # Double check if already in CSV to prevent redundant saves
                key = f"{name.strip().lower()}|{address.strip().lower()}"
                if key in saved_keys:
                    continue
                
                rating = place.get("rating", "")
                lat = place.get("latitude", "")
                lng = place.get("longitude", "")
                price_level = place.get("priceLevel", "")
                
                cost = extract_max_price(price_level)
                
                writer.writerow([
                    request.destination,
                    name,
                    cost,
                    rating,
                    address,
                    lat,
                    lng
                ])
                newly_saved_count += 1
                # Add to set so we don't save duplicates within the same batch
                saved_keys.add(key)
                
        return {"status": "success", "message": f"Saved {newly_saved_count} new places to {csv_file}"}
    except Exception as e:
        print(f"DEBUG: CSV Save Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save CSV: {str(e)}")
