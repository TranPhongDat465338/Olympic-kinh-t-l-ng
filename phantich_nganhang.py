import re
import pandas as pd
from pypdf import PdfReader

files = [
    "VCB_Baocaothuongnien_2021.pdf",
    "VCB_Baocaothuongnien_2022.pdf",
    "VCB_Baocaothuongnien_2023.pdf",
    "VCB_Baocaothuongnien_2024.pdf"
]

keywords = {
    "INFRA": ["hạ tầng công nghệ", "core banking", "ngân hàng lõi", "cloud", "điện toán đám mây", "số hóa quy trình", "chuyển đổi số", "hiện đại hóa hệ thống"],
    "PAYMENT": ["atm", "pos", "thẻ tín dụng", "thẻ ghi nợ", "thanh toán điện tử", "cổng thanh toán", "không dùng tiền mặt", "napas"],
    "IB": ["internet banking", "i-banking", "e-banking", "ngân hàng trực tuyến"],
    "MOBILE": ["mobile banking", "ngân hàng di động", "ứng dụng", "app", "ngân hàng số", "digital bank", "qr code", "vnpay", "digibank", "smartbanking"],
    "SECURITY": ["an ninh mạng", "an toàn thông tin", "bảo mật", "tường lửa", "sinh trắc học", "ekyc", "xác thực"],
    "ANALYTICS": ["big data", "dữ liệu lớn", "ai", "trí tuệ nhân tạo", "machine learning", "máy học", "phân tích dữ liệu", "kho dữ liệu"],
    "FINTECH": ["fintech", "blockchain", "chuỗi khối", "open banking", "ngân hàng mở", "hợp tác fintech"]
}

def preprocess_text(filepath):
    reader = PdfReader(filepath)
    text_content = []
    
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if not text: continue
        
        # Check TOC (đơn giản)
        if "mục lục" in text.lower() and re.search(r'\.\.\.\s*\d+', text):
            continue
            
        lines = text.split('\n')
        # Remove header/footer (2 lines top/bottom if page long enough)
        if len(lines) > 10:
            cleaned_lines = lines[2:-2]
            text_content.append(" ".join(cleaned_lines))
        else:
            text_content.append(text)
            
    full_text = " ".join(text_content)
    # Remove extra spaces
    full_text = re.sub(r'\s+', ' ', full_text).strip()
    return full_text

def count_keywords_with_boundary(text, keywords_dict):
    text_lower = text.lower()
    counts = {k: 0 for k in keywords_dict}
    
    # Xử lý đặc biệt cho MOBILE: "ứng dụng mobile banking"
    special_phrase = "ứng dụng mobile banking"
    # Đếm số lần xuất hiện của cụm này
    special_count = len(re.findall(r'\b' + re.escape(special_phrase) + r'\b', text_lower))
    
    # Thay thế cụm này bằng chuỗi rác để không đếm trùng
    # Lưu ý: Replace chuỗi này bằng 1 token đặc biệt nếu muốn tính nó vào nhóm MOBILE
    # Ở đây ta cộng special_count vào nhóm MOBILE sau cùng, và xóa phrase khỏi text để không đếm "ứng dụng" hay "mobile banking" lẻ nữa.
    text_processed = re.sub(r'\b' + re.escape(special_phrase) + r'\b', " ", text_lower)
    
    for group, kws in keywords_dict.items():
        group_total = 0
        for kw in kws:
            # Dùng regex boundary \b
            # Cần escape kw để an toàn
            pattern = r'\b' + re.escape(kw) + r'\b'
            count = len(re.findall(pattern, text_processed))
            group_total += count
        
        if group == "MOBILE":
            group_total += special_count
            
        counts[group] = group_total
        
    return counts

results = []
spot_check_info = {}

for f in files:
    try:
        full_text = preprocess_text(f)
        clean_wc = len(full_text.split())
        
        kw_counts = count_keywords_with_boundary(full_text, keywords)
        
        year_match = re.search(r'20\d{2}', f)
        year = year_match.group(0) if year_match else "Unknown"
        
        row = {
            "Bank_ID": "VCB",
            "Year": year,
            "Clean_Word_Count": clean_wc
        }
        total_raw = 0
        for k, v in kw_counts.items():
            row[k] = v
            total_raw += v
            
        row["Total_DT_Raw"] = total_raw
        row["DT_Density (%)"] = (total_raw / clean_wc * 100) if clean_wc else 0
        
        results.append(row)
        
        # Spot check cho năm mới nhất (ví dụ 2024)
        if year == "2024":
            target_kw = "chuyển đổi số"
            idx = full_text.lower().find(target_kw)
            if idx != -1:
                start = max(0, idx - 150)
                end = min(len(full_text), idx + 150)
                snippet = full_text[start:end]
                # Format snippet "..."
                snippet = f"...{snippet}..."
                spot_check_info[year] = {"kw": target_kw, "context": snippet}

    except Exception as e:
        print(f"Error {f}: {e}")

df = pd.DataFrame(results)
# Sort by Year
df = df.sort_values("Year")

# Format output for display
df_display = df.copy()
df_display["DT_Density (%)"] = df_display["DT_Density (%)"].apply(lambda x: f"{x:.4f}")

# Save CSV
df.to_csv("VCB_Digital_Transformation_Report.csv", index=False)

print(df_display.to_string())
print("\nSpot Check 2024:", spot_check_info.get("2024"))