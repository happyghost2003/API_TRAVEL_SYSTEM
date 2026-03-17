import streamlit as st
import requests

st.set_page_config(page_title="Tìm kiếm địa điểm (Serper)", layout="wide", page_icon="🗺️")

st.title("🗺️ Tìm kiếm địa điểm quanh đây")

# Sidebar for coordinates
with st.sidebar:
    st.header("Cài đặt Vị trí")
    lat_input = st.number_input("Vĩ độ (Latitude)", format="%.6f", value=10.8537)
    lng_input = st.number_input("Kinh độ (Longitude)", format="%.6f", value=106.6283)

# Main search area
query_input = st.text_input("Nhập từ khóa tìm kiếm", value="quán ăn ngon, địa điểm đi chơi")

if "search_results" not in st.session_state:
    st.session_state.search_results = []

BACKEND_URL = "http://127.0.0.1:8000/api/places/nearby"
SAVE_URL = "http://127.0.0.1:8000/api/places/save"
# Default placeholder image with gray background
PLACEHOLDER_IMG = "https://placehold.co/400x300/e2e8f0/475569?text=Chua+co+anh"

if st.button("Tìm kiếm quanh đây (5km)", type="primary"):
    with st.spinner("Đang tìm kiếm... Vui lòng đợi trong giây lát!"):
        params = {
            "lat": lat_input,
            "lng": lng_input,
            "query": query_input
        }
        
        try:
            response = requests.get(BACKEND_URL, params=params, timeout=15)
            if response.ok:
                places = response.json()
                st.session_state.search_results = places
                if not places:
                    st.info("Không tìm thấy địa điểm nào quanh đây. Bạn hãy thử đổi từ khóa khác xem sao nhé!")
                else:
                    st.success(f"Tìm thấy {len(places)} địa điểm.")
            else:
                st.error(f"Lỗi từ Backend: {response.text}")
        except Exception as e:
            st.error(f"Lỗi hệ thống: {e}")

# Display results and Save Section
if st.session_state.search_results:
    st.divider()
    st.subheader("💾 Lưu trữ dữ liệu")
    
    # Filter only new places for saving label
    new_places = [p for p in st.session_state.search_results if not p.get("is_saved")]
    
    col_save1, col_save2 = st.columns([3, 1])
    
    with col_save1:
        save_dest = st.text_input("Điểm đến (Destination)", value="TP. Hồ Chí Minh")
    
    with col_save2:
        st.write(" ") # Spacer
        save_btn_label = f"Lưu {len(new_places)} địa điểm mới" if new_places else "Tất cả đã được lưu"
        disabled = len(new_places) == 0
        if st.button(save_btn_label, use_container_width=True, disabled=disabled, type="primary" if not disabled else "secondary"):
            with st.spinner("Đang lưu..."):
                save_payload = {
                    "destination": save_dest,
                    "places": new_places
                }
                try:
                    save_res = requests.post(SAVE_URL, json=save_payload, timeout=10)
                    if save_res.ok:
                        st.balloons()
                        res_data = save_res.json()
                        st.success(res_data.get("message", "Đã lưu thành công!"))
                        # Mark them as saved in local state so UI updates
                        for p in st.session_state.search_results:
                            p["is_saved"] = True
                        st.rerun()
                    else:
                        st.error(f"Lỗi khi lưu: {save_res.text}")
                except Exception as e:
                    st.error(f"Lỗi kết nối: {e}")

    st.divider()
    # Render Cards
    for place in st.session_state.search_results:
        with st.container():
            col1, col2 = st.columns([1, 3])
            
            with col1:
                img_url = place.get("thumbnailUrl") or PLACEHOLDER_IMG
                st.markdown(f'<img src="{img_url}" style="width:100%; border-radius:10px; object-fit: cover; height: 180px;" />', unsafe_allow_html=True)
                
            with col2:
                # Title + Saved Badge
                title = place.get('title', 'Không có tên')
                is_saved = place.get("is_saved", False)
                if is_saved:
                    st.markdown(f"### {title} ✅ <span style='color: #2e7d32; font-size: 0.8em; background: #e8f5e9; padding: 2px 8px; border-radius: 10px;'>Đã có trong hệ thống</span>", unsafe_allow_html=True)
                else:
                    st.markdown(f"### {title}")
                
                rating = place.get("rating")
                rating_count = place.get("ratingCount")
                rating_display = f"⭐ **{rating}** ({rating_count} lượt đánh giá)" if rating and rating_count else "⭐ Chưa có đánh giá"
                
                # Show Price level if available
                price_lvl = place.get("priceLevel")
                price_display = f" | 💰 {price_lvl}" if price_lvl else ""
                
                distance = place.get("distance_km", 0.0)
                st.markdown(f"{rating_display}{price_display} | 📍 Cách đây **{distance} km**")
                st.markdown(f"**📍 Địa chỉ:** {place.get('address', 'Đang cập nhật')}")
                st.markdown(f"**📞 SĐT:** {place.get('phoneNumber', 'Đang cập nhật')}")
                
                hours = place.get("openingHours")
                hours_str = ", ".join(hours) if isinstance(hours, list) else (hours or "Đang cập nhật")
                st.markdown(f"**⏰ Giờ mở cửa:** {hours_str}")
                
                if place.get("website"):
                    st.link_button("🌐 Mở Website", place.get("website"))
