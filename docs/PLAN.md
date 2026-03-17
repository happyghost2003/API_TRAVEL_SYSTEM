# Project Plan: Serper API Location Search

## Objectives
Build a backend (FastAPI) and frontend (Streamlit) system to search for locations using the Serper Google Places API without using a database.

## Components

### Backend (FastAPI) - `backend/main.py`
- Expose `GET /api/places/nearby` taking `lat`, `lng`, and `query`.
- Call `https://google.serper.dev/places`.
- Send `q` (query) and `ll` (`@lat,lng,14z`).
- Handle API errors and return 400/500 with original message.
- Calculate distance from origin using Haversine formula and add `distance_km` to results.
- Extract keys: `title`, `address`, `rating`, `ratingCount`, `thumbnailUrl`, `website`, `phoneNumber`, `openingHours`, `latitude`, `longitude`.

### Frontend (Streamlit) - `frontend/app.py`
- Sidebar: Inputs for `lat`, `lng` (default 10.7626, 106.6601).
- Main: Text input for search query (default: `quán ăn ngon, địa điểm đi chơi`).
- Button: `Tìm kiếm quanh đây (5km)`.
- Request to backend and parse JSON.
- Error handling: use `st.error` to show backend's original error message.
- UI mapping for edge cases (Empty -> st.info, Missing Rating -> "Chưa có đánh giá", Missing Image -> placeholder, Missing Phone/Hours -> "Đang cập nhật").
- View card layout using `st.container` and `st.columns`: Column 1 (img, ratio 1) and Column 2 (info, ratio 3).
- Info includes Title (large), Rating (count), Distance, Address, Phone/Hours, Website link.
