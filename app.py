import base64
import os
import json
import uuid
import io
import urllib.parse
import urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd
import qrcode

import streamlit as st
# ==============================
# CẤU HÌNH NGÂN HÀNG
# ==============================

BANK_NAME = "VietinBank"
BANK_QR_IMAGE = "assets/vietinbank_qr.jpg"
BASE_DIR = Path(__file__).parent
ASSET_DIR = BASE_DIR / "assets"
UPLOAD_DIR = ASSET_DIR / "admin_uploads"
DATA_DIR = BASE_DIR / "data"
PRODUCTS_FILE = DATA_DIR / "products.json"
ORDERS_FILE = DATA_DIR / "orders.json"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="AgriConnect Nghĩa Hành", page_icon="🌿", layout="wide")

def get_secret(key, default=""):
    try:
        return st.secrets.get(key, default)
    except Exception:
        return os.getenv(key, default)

def notify_telegram(text):
    token = get_secret("TELEGRAM_BOT_TOKEN", "")
    chat_id = get_secret("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return
    try:
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text[:3500]}).encode()
        urllib.request.urlopen(urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage", data=data), timeout=5)
    def notify_telegram(text):
    token = get_secret("TELEGRAM_BOT_TOKEN", "")
    chat_id = get_secret("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return
    try:
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text[:3500]}).encode()
        urllib.request.urlopen(urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage", data=data), timeout=5)
    except Exception as e:
        detail = e.read().decode() if hasattr(e, "read") else str(e)
        st.warning(f"Telegram lỗi: {detail}")
def money(value):
    return f"{int(value):,}đ".replace(",", ".")

def safe_read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default

def safe_write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    temp.replace(path)
    
# Danh mục sản phẩm AgriConnect Nghĩa Hành
# price: Giá bán đề xuất (đồng)
# market_price: Giá thị trường tham khảo (đồng)
# Lưu ý: Giá tham khảo dự kiến, cần khảo sát và cập nhật tại địa phương.

SEED_PRODUCTS = [
    {
        "id": "bt_day",
        "name": "Bánh tráng dày quê",
        "category": "Bánh tráng",
        "unit": "xấp",
        "price": 0,
        "market_price": 0,
        "image": "banh_trang_day.png",
        "desc": "Bánh tráng dày truyền thống Nghĩa Hành, phù hợp cuốn hoặc nướng.",
        "stock": 0,
        "active": False
    },
    {
        "id": "bt_mong",
        "name": "Bánh tráng mỏng",
        "category": "Bánh tráng",
        "unit": "xấp",
        "price": 0,
        "market_price": 0,
        "image": "banh_trang_mong.jpg",
        "desc": "Bánh tráng mỏng truyền thống, thích hợp cuốn ram và các món ăn quê.",
        "stock": 0,
        "active": False
    },
    {
        "id": "buoi",
        "name": "Bưởi da xanh",
        "category": "Trái cây nhà vườn",
        "unit": "1,2-1,5kg",
        "price": 55000,
        "market_price": 60000,
        "image": "buoi_da_xanh.jpg",
        "desc": "Bưởi da xanh từ nhà vườn Nghĩa Hành, vị ngọt thanh.",
        "stock": 20,
        "active": True
    },
    {
        "id": "chom_chom",
        "name": "Chôm chôm",
        "category": "Trái cây nhà vườn",
        "unit": "1 kg",
        "price": 45000,
        "market_price": 50000,
        "image": "chom_chom.jpg",
        "desc": "Chôm chôm tươi ngon, thu hoạch theo mùa.",
        "stock": 20,
        "active": True
    },
    {
        "id": "chuoi_ngu",
        "name": "Chuối ngự",
        "category": "Trái cây nhà vườn",
        "unit": "1 kg",
        "price": 35000,
        "market_price": 40000,
        "image": "chuoi_ngu.jpg",
        "desc": "Chuối ngự quê Nghĩa Hành, thơm ngon, thích hợp làm quà.",
        "stock": 20,
        "active": True
    },
    {
        "id": "hat_sen",
        "name": "Hạt sen sấy khô",
        "category": "Nông sản chế biến",
        "unit": "gói",
        "price": 0,
        "market_price": 0,
        "image": "hat_sen_kho.jpg",
        "desc": "Hạt sen sấy khô, tiện lợi, dễ bảo quản và sử dụng.",
        "stock": 0,
        "active": False
    },
    {
        "id": "sau_rieng",
        "name": "Sầu riêng Nghĩa Hành",
        "category": "Trái cây nhà vườn",
        "unit": "kg",
        "price": 0,
        "market_price": 0,
        "image": "",
        "desc": "Sản phẩm theo mùa, liên hệ để xác nhận giá và nguồn cung.",
        "stock": 0,
        "active": False
    },
    {
        "id": "combo_qua",
        "name": "Tứ Quê Hương",
        "category": "Quà quê",
        "unit": "giỏ",
        "price": 320000,
        "market_price": 350000,
        "image": "gio_qua_que.jpg",
        "desc": "Tứ quê hương-Bộ quà tặng văn hóa và đặt sản bản địa Nghĩa Hành",
        "stock": 10,
        "active": False
    },
    {
        "id": "chanh_huong",
        "name": "Chanh hương",
        "category": "Nông sản chế biến",
        "unit": "kg",
        "price": 0,
        "market_price": 25,
        "image": "chanh_tuoi.jpg",
        "desc": "Đặc sản địa phương, cập nhật giá và nguồn cung sau khảo sát.",
        "stock": 0,
        "active": False
    },
    {
        "id": "chanh_tuoi",
        "name": "Chanh tươi",
        "category": "Trái cây nhà vườn",
        "unit": "kg",
        "price": 0,
        "market_price": 20000,
        "image": "chanh_tuoi.jpg",
        "desc": "Chanh tươi, dùng pha nước giải khát và chế biến món ăn.",
        "stock": 30,
        "active": False
    },
    {
        "id": "dau_den",
        "name": "Đậu đen",
        "category": "Đặc sản địa phương",
        "unit": "kg",
        "price": 0,
        "market_price": 42000,
        "image": "dau_den.jpg",
        "desc": "Đậu đen quê, hạt chắc, thích hợp nấu chè và nấu nước.",
        "stock": 30,
        "active": False
    },
    {
        "id": "dau_do",
        "name": "Đậu đỏ",
        "category": "Đặc sản địa phương",
        "unit": "kg",
        "price": 0,
        "market_price": 46000,
        "image": "dau_do.jpg",
        "desc": "Đậu đỏ chọn lọc, thích hợp nấu chè và chế biến thực phẩm.",
        "stock": 30,
        "active": False
    },
    {
        "id": "dau_phung_ep",
        "name": "Dầu phụng ép nguyên chất",
        "category": "Nông sản chế biến",
        "unit": "lít",
        "price": 0,
        "market_price": 120000,
        "image": "dau_phung_ep_nguyen_chat.jpg",
        "desc": "Dầu phụng ép nguyên chất từ đậu phụng, dùng trong chế biến món ăn.",
        "stock": 30,
        "active": False
    },
    {
        "id": "dau_phung",
        "name": "Đậu phụng",
        "category": "Đặc sản địa phương",
        "unit": "kg",
        "price": 0,
        "market_price": 42000,
        "image": "dau_phung.jpg",
        "desc": "Đậu phụng quê, phù hợp rang, luộc hoặc chế biến món ăn.",
        "stock": 30,
        "active": False
    },
    {
        "id": "dau_xanh",
        "name": "Đậu xanh",
        "category": "Đặc sản địa phương",
        "unit": "kg",
        "price": 0,
        "market_price": 42000,
        "image": "dau_xanh.jpg",
        "desc": "Đậu xanh quê, thích hợp nấu chè, cháo và xôi.",
        "stock": 30,
        "active": False
    },
    {
        "id": "ga_vuon",
        "name": "Gà vườn",
        "category": "Đặc sản địa phương",
        "unit": "kg",
        "price": 0,
        "market_price": 140000,
        "image": "ga_vuon.jpg",
        "desc": "Gà vườn nuôi thả, thịt chắc, thích hợp luộc, hấp và nướng.",
        "stock": 30,
        "active": False
    },
    {
        "id": "hat_sen_kho",
        "name": "Hạt sen khô",
        "category": "Nông sản chế biến",
        "unit": "kg",
        "price": 0,
        "market_price": 160000,
        "image": "hat_sen_kho.jpg",
        "desc": "Hạt sen khô, phù hợp nấu chè, hầm và chế biến thực phẩm.",
        "stock": 20,
        "active": False
    },
    {
        "id": "khoai_lang",
        "name": "Khoai lang",
        "category": "Đặc sản địa phương",
        "unit": "kg",
        "price": 0,
        "market_price": 25000,
        "image": "khoai lang.jpg",
        "desc": "Khoai lang quê, thích hợp luộc, hấp hoặc nướng.",
        "stock": 30,
        "active": False
    },
    {
        "id": "mit",
        "name": "Mít",
        "category": "Trái cây nhà vườn",
        "unit": "kg",
        "price": 0,
        "market_price": 25000,
        "image": "mit.jpg",
        "desc": "Mít vườn quê, thơm ngọt, thu hoạch theo mùa.",
        "stock": 30,
        "active": False
    },
    {
        "id": "nam_rom",
        "name": "Nấm rơm",
        "category": "Đặc sản địa phương",
        "unit": "kg",
        "price": 0,
        "market_price": 80000,
        "image": "nam_rom.jpg",
        "desc": "Nấm rơm tươi, thích hợp xào, kho và nấu canh.",
        "stock": 20,
        "active": False
    }
]
def supabase_client():
    url = get_secret("SUPABASE_URL", "")
    key = get_secret("SUPABASE_KEY", "")
    if not url or not key:
        return None
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception:
        return None

def load_products():
    sb = supabase_client()
    if sb:
        try:
            result = sb.table("products").select("*").order("name").execute()
            rows = result.data or []
            if rows:
                return [normalize_product(row) for row in rows]
            # Seed only the first time the products table is empty.
            sb.table("products").insert(SEED_PRODUCTS).execute()
            return SEED_PRODUCTS.copy()
        except Exception as e:
            st.warning(f"Chưa đọc được bảng products trên Supabase: {e}")
    rows = safe_read_json(PRODUCTS_FILE, None)
    if rows is None:
        rows = SEED_PRODUCTS.copy()
        safe_write_json(PRODUCTS_FILE, rows)
    return [normalize_product(row) for row in rows]

def normalize_product(p):
    p = dict(p)
    p.setdefault("category", "Đặc sản địa phương")
    p.setdefault("unit", "sản phẩm")
    p.setdefault("price", 0)
    p.setdefault("market_price", p.get("price", 0))
    p.setdefault("image", "")
    p.setdefault("desc", "")
    p.setdefault("stock", 0)
    p.setdefault("active", True)
    return p

def save_product(product):
    product = normalize_product(product)
    sb = supabase_client()
    if sb:
        try:
            sb.table("products").upsert(product).execute()
            return True, "Supabase"
        except Exception as e:
            return False, f"Supabase chưa lưu được: {e}"
    rows = safe_read_json(PRODUCTS_FILE, SEED_PRODUCTS.copy())
    rows = [r for r in rows if r.get("id") != product["id"]]
    rows.append(product)
    safe_write_json(PRODUCTS_FILE, rows)
    return True, "tệp dữ liệu cục bộ"

def delete_product(product_id):
    sb = supabase_client()
    if sb:
        try:
            sb.table("products").delete().eq("id", product_id).execute()
            return True, "Supabase"
        except Exception as e:
            return False, str(e)
    rows = safe_read_json(PRODUCTS_FILE, SEED_PRODUCTS.copy())
    safe_write_json(PRODUCTS_FILE, [r for r in rows if r.get("id") != product_id])
    return True, "tệp dữ liệu cục bộ"

def save_order(order):
    sb = supabase_client()
    if sb:
        try:
            sb.table("orders").insert(order).execute()
            return True
        except Exception:
            pass
    orders = safe_read_json(ORDERS_FILE, [])
    orders.insert(0, order)
    safe_write_json(ORDERS_FILE, orders)
    return False

def load_orders():
    sb = supabase_client()
    if sb:
        try:
            return sb.table("orders").select("*").order("created_at", desc=True).execute().data or []
        except Exception:
            pass
    return safe_read_json(ORDERS_FILE, [])

def update_order_status(order_id, status):
    sb = supabase_client()
    if sb:
        try:
            sb.table("orders").update({"status": status}).eq("id", order_id).execute()
            return
        except Exception:
            pass
    orders = safe_read_json(ORDERS_FILE, [])
    for order in orders:
        if order.get("id") == order_id:
            order["status"] = status
    safe_write_json(ORDERS_FILE, orders)

def sale_price(p):
    return max(0, int(p.get("price", 0)))

def image_path(p):
    value = p.get("image", "")
    if not value:
        return None
    if isinstance(value, str) and value.startswith(("http://", "https://")):
        return value
    path = Path(value)
    if path.is_absolute() and path.exists():
        return path
    candidate = ASSET_DIR / value
    if candidate.exists():
        return candidate
    candidate = BASE_DIR / value
    return candidate if candidate.exists() else None

def upload_product_image(uploaded, product_id):
    if uploaded is None:
        return ""
    sb = supabase_client()
    ext = Path(uploaded.name).suffix.lower() or ".jpg"
    safe_name = f"{product_id}_{uuid.uuid4().hex[:8]}{ext}"
    if sb:
        try:
            sb.storage.from_("product-images").upload(
                safe_name, uploaded.getvalue(),
                file_options={"content-type": uploaded.type, "upsert": "true"}
            )
            return sb.storage.from_("product-images").get_public_url(safe_name)
        except Exception:
            st.warning("Tải ảnh lên Storage chưa thành công; ảnh sẽ lưu cục bộ.")
    dest = UPLOAD_DIR / safe_name
    dest.write_bytes(uploaded.getvalue())
    return str(dest.relative_to(ASSET_DIR)).replace("\\", "/")

# ===== TRUY XUẤT NGUỒN GỐC & ĐẶT TRƯỚC (bổ sung theo thẩm định) =====
TRACE_PRODUCTS = {"chuoi_ngu": ("Chuối ngự", "kg"), "buoi_da_xanh": ("Bưởi da xanh", "kg"), "chom_chom": ("chôm chôm", "kg"),}
ACTIVITIES = ["Làm đất / trồng", "Tưới nước", "Bón phân", "Phòng trừ sâu bệnh",
              "Tỉa cành / chăm sóc", "Thu hoạch", "Đính chính"]
ORDER_STATUS = ["Mới", "Đã xác nhận", "Đã giao", "Đã hủy"]

def now():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))


def vn_date(value):
    return date.fromisoformat(str(value)[:10]).strftime("%d/%m/%Y")


def new_id(prefix):
    return f"{prefix}-{now():%y%m%d}-{uuid.uuid4().hex[:6].upper()}"


def read_local(table):
    path = DATA_DIR / f"{table}.json"
    if not path.exists():
        return []
    # Tệp hỏng thì báo lỗi, không âm thầm coi là rỗng rồi ghi đè.
    return json.loads(path.read_text(encoding="utf-8"))


def write_local(table, rows):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp = DATA_DIR / f"{table}.tmp"
    temp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(DATA_DIR / f"{table}.json")


def load(table):
    db = supabase_client()
    if db:
        return db.table(table).select("*").execute().data or []
    return read_local(table)


def insert(table, row):
    db = supabase_client()
    if db:
        db.table(table).insert(row).execute()
    else:
        write_local(table, read_local(table) + [row])


def update(table, row_id, changes):
    db = supabase_client()
    if db:
        db.table(table).update(changes).eq("id", row_id).execute()
    else:
        write_local(table, [{**r, **changes} if r["id"] == row_id else r
                            for r in read_local(table)])


def delete_row(table, row_id):
    """Xóa một bản ghi trong Supabase hoặc dữ liệu JSON cục bộ."""
    db = supabase_client()
    if db:
        db.table(table).delete().eq("id", row_id).execute()
    else:
        rows = read_local(table)
        write_local(table, [r for r in rows if r.get("id") != row_id])


def remaining(lot, orders):
    used = sum(o["quantity"] for o in orders
               if o["lot_id"] == lot["id"] and o["status"] != "Đã hủy")
    return max(0, lot["quantity"] - used)


def lot_label(lot):
    return f"{lot['id']} · {TRACE_PRODUCTS[lot['product']][0]}"


def lot_url(lot_id):
    base = get_secret("APP_URL").rstrip("/")
    return f"{base}/?lo={lot_id}" if base else ""


def qr_png(text):
    buffer = io.BytesIO()
    qrcode.make(text).save(buffer, format="PNG")
    return buffer.getvalue()


# ---------------- TRANG KHÁCH HÀNG ----------------
def show_trace(lot, farm, diary):
    name, _ = TRACE_PRODUCTS[lot["product"]]
    st.markdown(f"### {name} · Lô `{lot['id']}`")
    st.write(f"**Mã vườn:** {farm['id']}  \n**Tên vườn:** {farm['name']}  \n"
             f"**Chủ vườn:** {farm['owner']}  \n**Khu vực:** {farm['area']}  \n"
             f"**Dự kiến thu hoạch:** {vn_date(lot['harvest_date'])}")
    st.markdown("#### 📒 Nhật ký canh tác")
    entries = sorted((d for d in diary if d["lot_id"] == lot["id"]),
                     key=lambda d: (d["done_on"], d["recorded_at"]))
    if not entries:
        st.info("Lô này chưa có nhật ký.")
    for d in entries:
        with st.container(border=True):
            st.write(f"**{vn_date(d['done_on'])} · {d['activity']}**")
            st.text(d["detail"])
            st.caption(f"Người ghi: {d['author']} · Nhập ngày {vn_date(d['recorded_at'])}")
    st.caption("Thông tin do nhà vườn và nhóm dự án tự ghi nhận, "
               "không thay thế chứng nhận của cơ quan có thẩm quyền.")


def trace_page(lots, farms, diary):
    if not lots:
        st.info("Chưa có lô nông sản nào được công bố.")
        return
    ids = [lot["id"] for lot in lots]
    asked = st.query_params.get("lo", "").strip().upper()
    if asked and asked not in ids:
        st.error(f"Không tìm thấy lô {asked} trong dữ liệu đã công bố.")
    chosen = st.selectbox("Chọn hoặc gõ mã lô", ids,
                          index=ids.index(asked) if asked in ids else (None if asked else 0))
    if chosen is None:
        return
    lot = next(x for x in lots if x["id"] == chosen)
    show_trace(lot, farms[lot["farm_id"]], diary)


def preorder_page(lots, orders):
    if "receipt" in st.session_state:
        st.success("Đã ghi nhận đăng ký đặt trước. Người bán sẽ liên hệ xác nhận.")
        st.text(st.session_state.receipt)
        st.download_button("Tải phiếu đặt trước", st.session_state.receipt,
                           file_name="phieu_dat_truoc.txt")
        if st.button("Đặt thêm"):
            del st.session_state.receipt
            st.rerun()
        return
    open_lots = {x["id"]: x for x in lots if x["open"] and remaining(x, orders) > 0}
    if not open_lots:
        st.info("Hiện chưa có lô nào mở đặt trước.")
        return
    lot_id = st.selectbox("Chọn lô", list(open_lots),
                          format_func=lambda i: lot_label(open_lots[i]))
    lot = open_lots[lot_id]
    name, unit = TRACE_PRODUCTS[lot["product"]]
    left = remaining(lot, orders)
    st.write(f"**{money(lot['price'])} / {unit}** · Còn nhận đặt: {left} {unit} · "
             f"Dự kiến thu hoạch: {vn_date(lot['harvest_date'])}")
    with st.form("preorder"):
        qty = st.number_input(f"Số lượng ({unit})", min_value=1, max_value=left, step=1)
        customer = st.text_input("Họ và tên *")
        phone = st.text_input("Số điện thoại *")
        address = st.text_input("Địa chỉ nhận hàng *")
        consent = st.checkbox("Tôi đồng ý để cửa hàng dùng thông tin trên để xử lý đơn")
        submitted = st.form_submit_button("Gửi đăng ký đặt trước", type="primary")
    st.caption("Chưa cần thanh toán. Giá và ngày giao được xác nhận lại khi thu hoạch.")
    if not submitted:
        return
    digits = phone.replace(" ", "").replace(".", "")
    if not (customer.strip() and address.strip() and consent):
        st.error("Vui lòng nhập đủ thông tin và đánh dấu đồng ý.")
    elif not (digits.isdigit() and 9 <= len(digits) <= 11):
        st.error("Số điện thoại chưa hợp lệ.")
    elif qty > remaining(lot, load("preorders")):
        st.error("Số lượng còn lại vừa thay đổi, vui lòng tải lại trang.")
    else:
        order = {"id": new_id("DT"), "created_at": now().isoformat(timespec="seconds"),
                 "lot_id": lot_id, "customer": customer.strip(), "phone": digits,
                 "address": address.strip(), "quantity": int(qty),
                 "price": lot["price"], "status": "Mới"}
        insert("preorders", order)
        notify_telegram(f"📅 ĐẶT TRƯỚC MỚI {order['id']}\nLô: {lot_id}\n{name}: {qty} {unit}\n"
                        f"Tạm tính: {money(qty * lot['price'])}\nKhách: {order['customer']} - {digits}\n"
                        f"Địa chỉ: {order['address']}")
        st.session_state.receipt = (
            f"Phiếu đặt trước {order['id']}\nLô: {lot_id}\n{name}: {qty} {unit}\n"
            f"Tạm tính: {money(qty * lot['price'])}\nKhách: {order['customer']} - {digits}")
        st.rerun()


# ---------------- QUẢN TRỊ ----------------
def admin_farms(farms):
    st.subheader("🌳 Quản lý thông tin nhà vườn")

    # THÊM NHÀ VƯỜN
    with st.expander("➕ Thêm nhà vườn mới", expanded=not farms):
        with st.form("farm_add", clear_on_submit=True):
            name = st.text_input("Tên vườn *")
            owner = st.text_input("Tên chủ vườn *")
            area = st.text_input("Khu vực (thôn, xã) *")
            consent = st.checkbox(
                "Chủ vườn đã đồng ý công khai các thông tin này"
            )
            submitted = st.form_submit_button("Thêm vườn")

        if submitted:
            if name.strip() and owner.strip() and area.strip() and consent:
                try:
                    insert("farms", {
                        "id": new_id("VUON"),
                        "name": name.strip(),
                        "owner": owner.strip(),
                        "area": area.strip()
                    })
                    st.success("Đã thêm nhà vườn thành công!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Không thể thêm nhà vườn: {e}")
            else:
                st.error("Cần nhập đủ thông tin và sự đồng ý của chủ vườn.")

    st.markdown("### 📋 Danh sách nhà vườn")
    if not farms:
        st.info("Chưa có thông tin nhà vườn.")
        return

    # FORM CHỈNH SỬA NHÀ VƯỜN ĐƯỢC CHỌN
    editing_id = st.session_state.get("editing_farm_id")
    if editing_id:
        farm = next((f for f in farms if f.get("id") == editing_id), None)
        if farm:
            st.info(f"✏️ Đang chỉnh sửa: {farm.get('name', '')}")
            with st.form(f"edit_farm_{editing_id}"):
                edit_name = st.text_input(
                    "Tên vườn *", value=farm.get("name", "")
                )
                edit_owner = st.text_input(
                    "Tên chủ vườn *", value=farm.get("owner", "")
                )
                edit_area = st.text_input(
                    "Khu vực (thôn, xã) *", value=farm.get("area", "")
                )
                col1, col2 = st.columns(2)
                save = col1.form_submit_button("💾 Lưu thay đổi", type="primary")
                cancel = col2.form_submit_button("Hủy")

            if save:
                if edit_name.strip() and edit_owner.strip() and edit_area.strip():
                    try:
                        update("farms", editing_id, {
                            "name": edit_name.strip(),
                            "owner": edit_owner.strip(),
                            "area": edit_area.strip()
                        })
                        st.session_state.pop("editing_farm_id", None)
                        st.success("Đã cập nhật thông tin nhà vườn!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Lỗi cập nhật nhà vườn: {e}")
                else:
                    st.error("Vui lòng nhập đầy đủ thông tin.")

            if cancel:
                st.session_state.pop("editing_farm_id", None)
                st.rerun()
        else:
            st.session_state.pop("editing_farm_id", None)

    # BẢNG NHÀ VƯỜN KÈM NÚT SỬA / XÓA
    header = st.columns([2, 3, 2, 2, 0.7, 0.7])
    headings = ["Mã vườn", "Tên vườn", "Chủ vườn", "Khu vực", "Sửa", "Xóa"]
    for col, heading in zip(header, headings):
        col.markdown(f"**{heading}**")
    st.divider()

    for farm in farms:
        fid = farm["id"]
        cols = st.columns([2, 3, 2, 2, 0.7, 0.7])
        cols[0].write(fid)
        cols[1].write(farm.get("name", ""))
        cols[2].write(farm.get("owner", ""))
        cols[3].write(farm.get("area", ""))

        if cols[4].button("✏️", key=f"edit_farm_btn_{fid}", help="Sửa nhà vườn"):
            st.session_state.editing_farm_id = fid
            st.rerun()

        if cols[5].button("🗑️", key=f"delete_farm_btn_{fid}", help="Xóa nhà vườn"):
            st.session_state.confirm_delete_farm = fid
            st.rerun()

        # XÁC NHẬN XÓA VÀ KIỂM TRA LÔ LIÊN KẾT
        if st.session_state.get("confirm_delete_farm") == fid:
            st.warning(
                f"Bạn có chắc chắn muốn xóa nhà vườn '{farm.get('name', '')}'?"
            )
            confirm_cols = st.columns(2)
            if confirm_cols[0].button(
                "Đồng ý xóa", key=f"confirm_delete_farm_{fid}", type="primary"
            ):
                try:
                    related_lots = [
                        lot for lot in load("lots")
                        if lot.get("farm_id") == fid
                    ]
                    if related_lots:
                        st.error(
                            "Không thể xóa nhà vườn vì đang có lô nông sản liên kết. "
                            "Hãy xử lý các lô này trước để tránh mất liên kết truy xuất."
                        )
                    else:
                        delete_row("farms", fid)
                        st.session_state.pop("confirm_delete_farm", None)
                        st.success("Đã xóa nhà vườn thành công!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Không thể xóa nhà vườn: {e}")

            if confirm_cols[1].button(
                "Hủy xóa", key=f"cancel_delete_farm_{fid}"
            ):
                st.session_state.pop("confirm_delete_farm", None)
                st.rerun()

        st.divider()


def admin_lots(farms, lots):
    if not farms:
        st.info("Hãy thêm vườn trước.")
        return
    by_id = {f["id"]: f for f in farms}
    with st.form("lot", clear_on_submit=True):
        farm_id = st.selectbox("Vườn", list(by_id), format_func=lambda i: by_id[i]["name"])
        product = st.selectbox("Nông sản", list(TRACE_PRODUCTS),
                               format_func=lambda k: f"{TRACE_PRODUCTS[k][0]} ({TRACE_PRODUCTS[k][1]})")
        harvest = st.date_input("Ngày dự kiến thu hoạch", value=now().date(),
                                format="DD/MM/YYYY")
        quantity = st.number_input("Sản lượng nhận đặt trước", min_value=1, step=1)
        price = st.number_input("Giá dự kiến (đồng/đơn vị)", min_value=1000, step=1000)
        if st.form_submit_button("Tạo lô"):
            insert("lots", {"id": new_id("LO"), "farm_id": farm_id, "product": product,
                            "harvest_date": harvest.isoformat(), "quantity": int(quantity),
                            "price": int(price), "published": False, "open": False})
            st.rerun()
    if not lots:
        return
    by_lot = {x["id"]: x for x in lots}
    lot_id = st.selectbox("Quản lý lô", list(by_lot),
                          format_func=lambda i: lot_label(by_lot[i]))
    lot = by_lot[lot_id]
    published = st.checkbox("Công bố truy xuất", lot["published"], key=f"pub_{lot_id}")
    opened = st.checkbox("Mở đặt trước", lot["open"], key=f"open_{lot_id}")
    if st.button("Lưu trạng thái lô"):
        update("lots", lot_id, {"published": published, "open": opened and published})
        st.rerun()
    if lot_url(lot_id):
        png = qr_png(lot_url(lot_id))
        st.image(png, width=220, caption=lot_url(lot_id))
        st.download_button("Tải mã QR", png, file_name=f"QR_{lot_id}.png", mime="image/png")
        if not lot["published"]:
            st.warning("Lô chưa công bố nên khách quét mã sẽ chưa xem được.")
    else:
        st.warning("Thêm APP_URL vào Secrets để tạo mã QR.")


def update_diary_record(record_id, changes):
    """Cập nhật nhật ký và kiểm tra Supabase thực sự cho phép ghi."""
    db = supabase_client()
    if db:
        result = (db.table("diary").update(changes)
                  .eq("id", record_id).select("id").execute())
        if not result.data:
            raise PermissionError(
                "Supabase không cập nhật bản ghi. Kiểm tra quyền UPDATE trong RLS "
                "và xác nhận mã nhật ký còn tồn tại."
            )
        return

    rows = read_local("diary")
    found = False
    for row in rows:
        if row.get("id") == record_id:
            row.update(changes)
            found = True
            break
    if not found:
        raise ValueError("Không tìm thấy nhật ký trong data/diary.json.")
    write_local("diary", rows)


def delete_diary_record(record_id):
    """Xóa nhật ký và kiểm tra kết quả; không báo thành công giả."""
    db = supabase_client()
    if db:
        result = (db.table("diary").delete()
                  .eq("id", record_id).select("id").execute())
        if not result.data:
            raise PermissionError(
                "Supabase không xóa bản ghi. Kiểm tra quyền DELETE trong RLS "
                "và xác nhận mã nhật ký còn tồn tại."
            )
        return

    rows = read_local("diary")
    kept = [row for row in rows if row.get("id") != record_id]
    if len(kept) == len(rows):
        raise ValueError("Không tìm thấy nhật ký trong data/diary.json.")
    write_local("diary", kept)


def admin_diary(lots, diary):
    st.subheader("📒 Quản lý nhật ký canh tác")
    if not lots:
        st.info("Hãy tạo lô trước.")
        return

    by_lot = {x["id"]: x for x in lots}
    lot_id = st.selectbox(
        "Chọn lô nông sản", list(by_lot),
        format_func=lambda i: lot_label(by_lot[i]), key="diary_lot"
    )

    # Thêm nhật ký mới
    with st.expander("➕ Thêm nhật ký canh tác", expanded=False):
        with st.form("diary_add_form", clear_on_submit=True):
            done_on = st.date_input(
                "Ngày thực hiện", value=now().date(),
                max_value=now().date(), format="DD/MM/YYYY", key="diary_add_date"
            )
            activity = st.selectbox(
                "Công việc", ACTIVITIES, key="diary_add_activity"
            )
            detail = st.text_area(
                "Chi tiết (vật tư, liều lượng, thời gian cách ly...) *",
                key="diary_add_detail"
            )
            author = st.text_input("Người ghi *", key="diary_add_author")
            submitted = st.form_submit_button("Ghi nhật ký", type="primary")

        if submitted:
            if detail.strip() and author.strip():
                new_record = {
                    "id": new_id("NK"), "lot_id": lot_id,
                    "done_on": done_on.isoformat(), "activity": activity,
                    "detail": detail.strip(), "author": author.strip(),
                    "recorded_at": now().isoformat(timespec="seconds")
                }
                try:
                    insert("diary", new_record)
                    st.success(f"Đã thêm nhật ký {new_record['id']}.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Không thêm được nhật ký: {e}")
            else:
                st.error("Cần nhập đầy đủ chi tiết và người ghi.")

    rows = [d for d in diary if d.get("lot_id") == lot_id]
    st.markdown("### 📋 Nhật ký của lô")
    if not rows:
        st.info("Lô này chưa có nhật ký.")
        return

    # Biểu mẫu sửa bản ghi được chọn
    editing_id = st.session_state.get("editing_diary_id")
    editing_record = next((d for d in rows if d.get("id") == editing_id), None)
    if editing_id and editing_record:
        st.info(f"✏️ Đang chỉnh sửa nhật ký {editing_id}")
        try:
            old_date = date.fromisoformat(str(editing_record.get("done_on", ""))[:10])
        except (TypeError, ValueError):
            old_date = now().date()
        old_activity = editing_record.get("activity", ACTIVITIES[0])
        activity_index = ACTIVITIES.index(old_activity) if old_activity in ACTIVITIES else 0

        with st.form(f"diary_edit_form_{editing_id}"):
            edit_date = st.date_input(
                "Ngày thực hiện", value=old_date,
                max_value=now().date(), format="DD/MM/YYYY",
                key=f"diary_edit_date_{editing_id}"
            )
            edit_activity = st.selectbox(
                "Công việc", ACTIVITIES, index=activity_index,
                key=f"diary_edit_activity_{editing_id}"
            )
            edit_detail = st.text_area(
                "Chi tiết *", value=editing_record.get("detail", ""),
                key=f"diary_edit_detail_{editing_id}"
            )
            edit_author = st.text_input(
                "Người ghi *", value=editing_record.get("author", ""),
                key=f"diary_edit_author_{editing_id}"
            )
            save_col, cancel_col = st.columns(2)
            save = save_col.form_submit_button("💾 Lưu thay đổi", type="primary")
            cancel = cancel_col.form_submit_button("Hủy sửa")

        if save:
            if edit_detail.strip() and edit_author.strip():
                try:
                    update_diary_record(editing_id, {
                        "done_on": edit_date.isoformat(),
                        "activity": edit_activity,
                        "detail": edit_detail.strip(),
                        "author": edit_author.strip(),
                        "edited_at": now().isoformat(timespec="seconds")
                    })
                    st.session_state.pop("editing_diary_id", None)
                    st.success("Đã cập nhật nhật ký.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Không sửa được nhật ký: {e}")
            else:
                st.error("Vui lòng nhập đầy đủ chi tiết và người ghi.")

        if cancel:
            st.session_state.pop("editing_diary_id", None)
            st.rerun()
    elif editing_id:
        st.session_state.pop("editing_diary_id", None)

    # Hiển thị từng nhật ký với nút thao tác riêng
    for record in rows:
        record_id = record.get("id", "")
        with st.container(border=True):
            st.write(f"**Mã nhật ký:** {record_id}")
            st.write(f"**Ngày thực hiện:** {record.get('done_on', '')}")
            st.write(f"**Công việc:** {record.get('activity', '')}")
            st.write(f"**Chi tiết:** {record.get('detail', '')}")
            st.write(f"**Người ghi:** {record.get('author', '')}")
            if record.get("edited_at"):
                st.caption(f"Lần chỉnh sửa gần nhất: {record['edited_at']}")

            edit_col, delete_col = st.columns(2)
            if edit_col.button("✏️ Sửa", key=f"diary_edit_btn_{record_id}"):
                st.session_state.editing_diary_id = record_id
                st.session_state.pop("confirm_delete_diary", None)
                st.rerun()
            if delete_col.button("🗑️ Xóa", key=f"diary_delete_btn_{record_id}"):
                st.session_state.confirm_delete_diary = record_id
                st.session_state.pop("editing_diary_id", None)
                st.rerun()

            if st.session_state.get("confirm_delete_diary") == record_id:
                st.warning(
                    f"Bạn có chắc chắn muốn xóa nhật ký {record_id}? "
                    "Thao tác này không thể hoàn tác."
                )
                yes_col, no_col = st.columns(2)
                if yes_col.button(
                    "Xác nhận xóa", key=f"diary_confirm_yes_{record_id}",
                    type="primary"
                ):
                    try:
                        delete_diary_record(record_id)
                        st.session_state.pop("confirm_delete_diary", None)
                        st.success(f"Đã xóa nhật ký {record_id}.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Không xóa được nhật ký: {e}")
                if no_col.button(
                    "Không xóa", key=f"diary_confirm_no_{record_id}"
                ):
                    st.session_state.pop("confirm_delete_diary", None)
                    st.rerun()


def admin_preorders(orders):
    if not orders:
        st.info("Chưa có đơn đặt trước.")
        return
    frame = pd.DataFrame(orders)
    st.dataframe(frame, hide_index=True)
    st.download_button("📥 Xuất CSV", frame.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"don_dat_truoc_{now():%Y%m%d}.csv", mime="text/csv")
    by_id = {o["id"]: o for o in orders}
    order_id = st.selectbox("Mã đơn", list(by_id))
    current = by_id[order_id]["status"]
    # Đơn đã hủy không mở lại, tránh nhận vượt sản lượng.
    choices = ["Đã hủy"] if current == "Đã hủy" else ORDER_STATUS
    status = st.selectbox("Trạng thái", choices, index=choices.index(current),
                          key=f"pre_status_{order_id}")
    if st.button("Cập nhật đơn"):
        update("preorders", order_id, {"status": status})
        st.rerun()

if "cart" not in st.session_state:
    st.session_state.cart = {}
if "ai_messages" not in st.session_state:
    st.session_state.ai_messages = []
if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False
products = load_products()
product_by_id = {p["id"]: p for p in products}
# Store settings from secrets/environment; do not store credentials in source code.
store_name = get_secret("STORE_NAME", "AgriConnect Nghĩa Hành")
seller_phone = get_secret("SELLER_PHONE", "")
bank_name = get_secret("BANK_NAME", "")
bank_account = get_secret("BANK_ACCOUNT", "")
bank_owner = get_secret("BANK_OWNER", "")
bank_qr = get_secret("BANK_QR_IMAGE", "")
# ================= CSS GIAO DIỆN TOÀN WEBSITE =================

st.markdown("""
<style>

/* BANNER ĐẦU TRANG */
.hero {
    padding: 45px 20px;
    border-radius: 24px;
    background: linear-gradient(120deg, #174d2c, #3d8b50);
    text-align: center;
    margin-bottom: 25px;
}

.hero h1 {
    color: white !important;
    font-size: 80px !important;
    font-weight: 900 !important;
    margin: 0 0 20px 0 !important;
}

.hero h2 {
    color: #ffe08a !important;
    font-size: 56px !important;
    font-weight: 800 !important;
    margin: 0 0 18px 0 !important;
}

.hero p {
    color: white !important;
    font-size: 34px !important;
    font-weight: 700 !important;
}

/* CHỮ TO TOÀN WEBSITE */
p, label, li {
    font-size: 19px !important;
    line-height: 1.6 !important;
}

h1 {font-size: 42px !important;}
h2 {font-size: 34px !important;}
h3 {font-size: 27px !important;}

/* MENU 5 MỤC TRÊN MỘT HÀNG */

/* MENU 5 MỤC */
.stTabs [data-baseweb="tab-list"] {
    display: flex !important;
    justify-content: center !important;
    flex-wrap: wrap !important;
    gap: 16px !important;
    background: #176B3B !important;
    padding: 20px !important;
    border-radius: 18px !important;
}

.stTabs [data-baseweb="tab"] {
    flex: 1 1 auto !important;
    min-height: 60px !important;
    padding: 10px 20px !important;
    background: #FFFFFF !important;
    border: 2px solid #DCEFE2 !important;
    border-radius: 14px !important;
    font-size: 22px !important;
    font-weight: 700 !important;
}

.stTabs [data-baseweb="tab"] p {
    font-size: 22px !important;
    font-weight: 700 !important;
    color: #174B2C !important;
}

.stTabs [aria-selected="true"] {
    background: #FFCC33 !important;
    border-color: #FFCC33 !important;
}

/* ĐIỆN THOẠI */
@media (max-width: 600px) {
    .hero h1 {font-size: 38px !important;}
    .hero h2 {font-size: 27px !important;}
    .hero p {font-size: 19px !important;}

    .stTabs [data-baseweb="tab-list"] {
        gap: 2px !important;
    }

    .stTabs [data-baseweb="tab"] {
        font-size: 12px !important;
        padding: 10px 2px !important;
    }

    .stTabs [data-baseweb="tab"] p {
        font-size: 12px !important;
    }
}

/* GIÁ SẢN PHẨM */
.price {
    font-size: 27px !important;
    font-weight: 900 !important;
    color: #d62828 !important;
}

/* ĐIỆN THOẠI */
@media (max-width: 600px) {
    .hero h1 {font-size: 38px !important;}
    .hero h2 {font-size: 27px !important;}
    .hero p {font-size: 19px !important;}
}
</style>
""", unsafe_allow_html=True)
logo_data = base64.b64encode((ASSET_DIR / "logo.jpg").read_bytes()).decode()
st.markdown("""
<style>
/* KÍCH THƯỚC LOGO TRANG CHỦ */
.hero h1 img {
    width: 200px !important;
    height: 200px !important;
    max-width: 200px !important;
    max-height: 200px !important;
    min-width: 200px !important;
    min-height: 200px !important;
    object-fit: contain !important;
    display: inline-block !important;
    vertical-align: middle !important;
    border-radius: 50%;
    margin-right: 25px !important;
}
</style>
<div class="hero">
    <h1>
        <img src="data:image/jpeg;base64,__LOGO__"
             alt="Logo Quê Mình Nghĩa Hành">
        AgriConnect Nghĩa Hành
    </h1>
    <h2>Nền tảng số hóa truy xuất nguồn gốc</h2>
    <h2>Kết nối tiêu thụ nông sản bản địa</h2>
</div>
""".replace("__LOGO__", logo_data), unsafe_allow_html=True)

import streamlit as st

# CSS MENU
st.markdown("""
<style>
.stTabs [data-baseweb="tab-list"] {
    justify-content: center;
    gap: 16px;
    background: #176B3B;
    padding: 16px;
    border-radius: 18px;
    flex-wrap: wrap;
    height: auto !important;
}

.stTabs [data-baseweb="tab"] {
    height: 60px;
    padding: 0 28px;
    background: white;
    border: 3px solid #DCEFE2;
    border-radius: 14px;
    font-size: 22px !important;
    font-weight: 700 !important;
}

.stTabs [data-baseweb="tab"] p {
    font-size: 22px !important;
    font-weight: 700 !important;
}

.stTabs [aria-selected="true"] {
    background: #FFCC33 !important;
    border-color: #FFCC33 !important;
}

@media (max-width: 600px) {
    .stTabs [data-baseweb="tab"], .stTabs [data-baseweb="tab"] p {font-size: 15px !important;}
    .stTabs [data-baseweb="tab-list"] {padding: 8px;}
}

/* Menu cho phiên bản Streamlit mới */
.stTabs [role="tablist"] {
    flex-wrap: wrap !important; height: auto !important; overflow: visible !important;
    justify-content: center; gap: 8px; background: #176B3B; padding: 12px; border-radius: 18px;
}
.stTabs [role="tab"] {
    height: auto !important; padding: 8px 14px !important; background: white; border-radius: 12px;
}
.stTabs [role="tab"] p {color: #174B2C !important; font-weight: 700 !important;}
.stTabs [role="tab"][aria-selected="true"] {background: #FFCC33 !important;}
</style>
""", unsafe_allow_html=True)
# ================= KẾT THÚC CSS GIAO DIỆN TOÀN WEBSITE =================
with st.sidebar:
    st.header("🌿 AgriConnect Nghĩa Hành")
    st.caption("Nền tảng số hóa truy xuất nguồn gốc và kết nối tiêu thụ nông sản bản địa")
    contact_email = get_secret("CONTACT_EMAIL", "")
    website = get_secret(
        "APP_URL",
        "https://agriconnectnghiahanh.streamlit.app"
    )
    st.write(f"☎️ {seller_phone or '0773570637'}")
    if contact_email:
        st.markdown(
        f"📧 [Email: {contact_email}]"
        f"(https://mail.google.com/mail/?view=cm&to={contact_email})"
        )
    st.markdown(f"🌐 [Website AgriConnect]({website})")
    st.divider()
    st.caption("Kết nối nhà vườn – Lan tỏa nông sản bản địa.")
try:
    farms, lots, diary, preorders = (load(t) for t in ("farms", "lots", "diary", "preorders"))
    trace_error = False
except Exception:
    farms, lots, diary, preorders = [], [], [], []
    trace_error = True
farm_by_id = {f["id"]: f for f in farms}
public_lots = [x for x in lots if x["published"] and x["farm_id"] in farm_by_id]

labels = ["🛍️ Sản phẩm", "🔍 Truy xuất", "📅 Đặt trước", "🧺 Giỏ hàng & đặt mua",
          "🤖 Trợ lý AI", "ℹ️ Giới thiệu", "🔐 Admin"]
if st.query_params.get("lo"):
    # Khách quét mã QR: đưa mục Truy xuất lên đầu để mở ngay.
    labels.insert(0, labels.pop(1))
tabs = dict(zip(labels, st.tabs(labels)))
tab_shop, tab_order, tab_ai = tabs["🛍️ Sản phẩm"], tabs["🧺 Giỏ hàng & đặt mua"], tabs["🤖 Trợ lý AI"]
tab_about, tab_admin = tabs["ℹ️ Giới thiệu"], tabs["🔐 Admin"]
load_message = "Chưa tải được dữ liệu truy xuất. Quản trị viên cần kiểm tra các bảng trên Supabase."

with tabs["🔍 Truy xuất"]:
    if trace_error:
        st.error(load_message)
    else:
        trace_page(public_lots, farm_by_id, diary)

with tabs["📅 Đặt trước"]:
    if trace_error:
        st.error(load_message)
    else:
        preorder_page(public_lots, preorders)

with tab_shop:
    st.subheader("Sản phẩm Agriconnect Nghĩa Hành")
    categories = ["Tất cả"] + sorted({p.get("category", "Đặc sản bản địa") for p in products})
    selected_category = st.selectbox("Lọc theo danh mục", categories)
    search = st.text_input("🔎 Tìm sản phẩm", placeholder="Nhập tên sản phẩm...")
    visible = [p for p in products if p.get("active", True) and int(p.get("stock", 0)) > 0]
    if selected_category != "Tất cả":
        visible = [p for p in visible if p.get("category") == selected_category]
    if search.strip():
        visible = [p for p in visible if search.lower() in p.get("name", "").lower()]
    if not visible:
        st.info("Chưa có sản phẩm phù hợp hoặc sản phẩm đang tạm hết hàng.")
    cols = st.columns(3)
    for i, p in enumerate(visible):
        with cols[i % 3]:
            img = image_path(p)
            if img:
                st.image(str(img), use_container_width=True)
            else:
                st.markdown("<div style='font-size:3rem;text-align:center'>🌾</div>", unsafe_allow_html=True)
            st.markdown(f"**{p['name']}**")
            st.markdown(f"<span class='price'>{money(sale_price(p))} / {p['unit']}</span>", unsafe_allow_html=True)
            st.write(p.get("desc", ""))
            st.caption(f"Danh mục: {p.get('category')} • Còn: {p.get('stock', 0)}")
            qty = st.number_input("Số lượng", min_value=1, max_value=max(1, min(99, int(p.get("stock", 1)))), value=1, key=f"qty_{p['id']}")
            if st.button("➕ Thêm vào giỏ", key=f"add_{p['id']}", use_container_width=True):
                st.session_state.cart[p["id"]] = min(int(p.get("stock", 0)), st.session_state.cart.get(p["id"], 0) + int(qty))
                st.toast(f"Đã thêm {p['name']} vào giỏ hàng")

with tab_order:
    st.subheader("Giỏ hàng")
    available_cart = {pid: qty for pid, qty in st.session_state.cart.items() if pid in product_by_id and product_by_id[pid].get("active", True)}
    if not available_cart:
        st.info("Giỏ hàng đang trống. Hãy chọn sản phẩm ở tab Sản phẩm.")
    else:
        total = 0
        for pid in list(available_cart):
            p = product_by_id[pid]
            qty = st.session_state.cart[pid]
            row = st.columns([3, 1, 1, 1])
            row[0].write(p["name"])
            new_qty = row[1].number_input("SL", min_value=0, max_value=max(1, int(p.get("stock", 99))), value=min(qty, max(1, int(p.get("stock", 99)))), key=f"cart_{pid}")
            row[2].write(money(sale_price(p) * new_qty))
            if row[3].button("Xóa", key=f"del_{pid}"):
                st.session_state.cart.pop(pid, None)
                st.rerun()
            if new_qty == 0:
                st.session_state.cart.pop(pid, None)
            else:
                st.session_state.cart[pid] = int(new_qty)
            total += sale_price(p) * int(new_qty)
        st.markdown(f"### Tổng tiền dự kiến: <span class='price'>{money(total)}</span>", unsafe_allow_html=True)
        with st.form("order_form"):
            customer = st.text_input("Họ và tên khách hàng *")
            phone = st.text_input("Số điện thoại *")
            address = st.text_input("Địa chỉ nhận hàng")
            note = st.text_area("Ghi chú")
            payment = st.radio("Thanh toán", ["Chuyển khoản ngân hàng", "Thanh toán khi nhận hàng"], horizontal=True)
            submit = st.form_submit_button("📨 Tạo đơn hàng", type="primary")
        if submit:
            if not customer.strip() or not phone.strip():
                st.error("Vui lòng nhập họ tên và số điện thoại.")
            else:
                items = []
                lines = [f"ĐƠN ĐẶT HÀNG - {store_name}", f"Thời gian: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                         f"Khách hàng: {customer}", f"Điện thoại: {phone}", f"Địa chỉ: {address or 'Chưa cung cấp'}", "Sản phẩm:"]
                order_total = 0
                for pid, qty in st.session_state.cart.items():
                    p = product_by_id.get(pid)
                    if not p or not p.get("active", True):
                        continue
                    subtotal = sale_price(p) * int(qty)
                    order_total += subtotal
                    items.append({"product_id": pid, "name": p["name"], "quantity": int(qty), "unit": p["unit"], "price": sale_price(p), "subtotal": subtotal})
                    lines.append(f"- {p['name']} x {qty} {p['unit']}: {money(subtotal)}")
                lines += [f"Tổng tiền: {money(order_total)}", f"Thanh toán: {payment}", f"Ghi chú: {note or 'Không'}"]
                order_text = "\n".join(lines)
                order_id = "DH-" + datetime.now().strftime("%y%m%d") + "-" + uuid.uuid4().hex[:6].upper()
                order = {"id": order_id, "created_at": datetime.now().isoformat(timespec="seconds"), "customer": customer.strip(),
                         "phone": phone.strip(), "address": address.strip(), "note": note.strip(), "payment": payment,
                         "items": items, "total": order_total, "status": "Mới", "order_text": order_text}
                durable = save_order(order)
                notify_telegram("🛒 ĐƠN MỚI " + order_id + "\n" + order_text)
                st.session_state.last_order_text = order_text
                st.success(f"Đã tạo đơn {order_id}. Người bán cần xác nhận đơn và tồn kho.")
                st.text_area("Nội dung đơn hàng", order_text, height=200)
                digits = "".join(ch for ch in seller_phone if ch.isdigit())
                if digits:
                    st.link_button("Mở Zalo gửi đơn", "https://zalo.me/" + digits, type="primary")
                    st.caption(f"Đơn {order_id} đã được ghi nhận. Người bán sẽ liên hệ xác nhận. Bạn có thể bấm nút Zalo để nhắn thêm, nhớ gửi kèm mã đơn.")
                else:
                    st.caption(f"Đơn {order_id} đã được ghi nhận. Người bán sẽ liên hệ xác nhận qua số điện thoại bạn đã nhập.")
                if payment == "Chuyển khoản ngân hàng":
                    st.markdown("#### Thông tin chuyển khoản")
                    if bank_name and bank_account:
                        st.write(f"Ngân hàng: **{bank_name}**")
                        st.write(f"Số tài khoản: **{bank_account}**")
                        st.write(f"Chủ tài khoản: **{bank_owner or 'Chưa nhập'}**")
                        st.write(f"Nội dung: **{customer} {phone}**")
                        if bank_qr:
                            st.image(bank_qr, caption="QR chuyển khoản", width=220)
                    else:
                        st.info("Người bán chưa cấu hình thông tin ngân hàng.")
                st.caption("Đơn được lưu vào danh sách Admin nếu đã cấu hình Supabase; bản cục bộ chỉ dùng thử.")

with tab_ai:
    st.subheader("Trợ lý AI bán hàng")
    for msg in st.session_state.ai_messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
    prompt = st.chat_input("Ví dụ: Tôi muốn mua bánh tráng để cuốn...")
    if prompt:
        st.session_state.ai_messages.append({"role": "user", "content": prompt})
        api_key = get_secret("GEMINI_API_KEY", "")
        answer = ""
        if api_key:
            try:
                from google import genai
                client = genai.Client(api_key=api_key)
                catalog = "\n".join([f"{p['name']}: {money(sale_price(p))}/{p['unit']}; tồn kho {p['stock']}; {p['desc']}" for p in products if p.get("active")])
                system_prompt = ("Bạn là trợ lý tư vấn AgriConnect Nghĩa Hành. Trả lời tiếng Việt thân thiện. "
                                "Không bịa giá, tồn kho, chứng nhận, nguồn gốc chi tiết hoặc phí giao hàng. "
                                "Danh mục hiện tại:\n" + catalog)
                response = client.models.generate_content(model="gemini-3.5-flash-lite", contents=system_prompt + "\n\nKhách hỏi: " + prompt)
                answer = response.text or "Xin lỗi, trợ lý chưa tạo được câu trả lời."
            except Exception:
                answer = "Trợ lý AI đang tạm gián đoạn. Bạn có thể xem sản phẩm hoặc liên hệ người bán."
        else:
            answer = "Mình là trợ lý AgriConnect Nghĩa Hành 🌿. Bạn hãy xem danh mục sản phẩm, thêm vào giỏ hàng và gửi đơn để người bán xác nhận."
        st.session_state.ai_messages.append({"role": "assistant", "content": answer})
        st.rerun()

with tab_about:
    st.subheader("AgriConnect Nghĩa Hành – Nền tảng số hóa truy xuất nguồn gốc và kết nối tiêu thụ nông sản bản địa")
    st.write("**Lĩnh vực dự thi:** Giáo dục, văn hóa, du lịch, tài chính và dịch vụ.")
    st.write("**Phạm vi thí điểm:** chuối ngự và bưởi da xanh của Nghĩa Hành.")
    st.write("**Điểm mới đề xuất:** mỗi lô có mã QR dẫn đến định danh vườn và nhật ký "
             "canh tác; khách đăng ký đặt trước theo lô, trước ngày thu hoạch.")
    st.write("**Nhóm thực hiện:** Trần Thị Mỹ Huyền (nhóm trưởng, lớp 12C11) cùng nhóm "
             "Lê Thị Mến(11B12) và Trần Thị Mỹ Hằng(10A18). **GVHD:** Ths.Phạm Đình Thích.")
    st.subheader("Khởi nghiệp từ sản phẩm quê hương")
    st.write("Nền tảng số giới thiệu nông sản, đặc sản địa phương và kết nối khách hàng với người sản xuất.")
    st.write("Nhóm sản phẩm: trái cây nhà vườn, bánh tráng quê, nông sản chế biến và giỏ quà đặc sản.")
    st.warning("Giá và sản phẩm mẫu cần được xác minh nguồn cung, giá khảo sát, hình ảnh và thông tin giao hàng trước khi kinh doanh.")
    st.caption("Dự án học tập khởi nghiệp số • Streamlit")
# --- HÀM LƯU ĐƠN HÀNG KHI KHÁCH ĐẶT (Dùng ở tab Giỏ hàng) ---
def save_order_to_db(order_data, supabase_client=None):
    # 1. Lưu lên Supabase (Ưu tiên)
    if supabase_client:
        try:
            supabase_client.table("orders").insert(order_data).execute()
        except Exception as e:
            st.warning(f"Lưu dự phòng cục bộ do lỗi kết nối DB: {e}")
            
    # 2. Luôn lưu dự phòng vào tệp orders.json cục bộ
    backup_file = "orders.json"
    orders_list = []
    if os.path.exists(backup_file):
        with open(backup_file, "r", encoding="utf-8") as f:
            orders_list = json.load(f)
    orders_list.insert(0, order_data)
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(orders_list, f, ensure_ascii=False, indent=2)

# --- GIAO DIỆN QUẢN LÝ & XUẤT NHẬT KÝ TRONG TAB ADMIN ---
def render_admin_orders(supabase_client=None):
    st.subheader("📋 Nhật ký Đơn hàng & Minh chứng Vận hành")
    
    orders_data = []
    # Lấy dữ liệu từ Supabase
    if supabase_client:
        try:
            res = supabase_client.table("orders").select("*").order("created_at", desc=True).execute()
            orders_data = res.data
        except Exception as e:
            st.error("Không thể tải dữ liệu từ Supabase, đang đọc từ tệp dự phòng.")
            
    # Nếu Supabase trống hoặc lỗi, đọc từ orders.json
    if not orders_data and os.path.exists("orders.json"):
        with open("orders.json", "r", encoding="utf-8") as f:
            orders_data = json.load(f)

    if not orders_data:
        st.info("Chưa có đơn hàng nào được ghi nhận trên hệ thống.")
        return

    df_orders = pd.DataFrame(orders_data)

    # 1. Hiển thị chỉ số tổng quan (KPI) cho Ban Giám Khảo xem
    col1, col2, col3 = st.columns(3)
    col1.metric("Tổng số đơn hàng", f"{len(df_orders)} đơn")
    if "total_amount" in df_orders.columns:
        total_rev = df_orders["total_amount"].sum()
        col2.metric("Tổng doanh thu ghi nhận", f"{total_rev:,.0f} đ")
    if "status" in df_orders.columns:
        completed = len(df_orders[df_orders["status"] == "Hoàn thành"])
        col3.metric("Đơn hoàn thành", f"{completed} đơn")

    # 2. Bảng dữ liệu nhật ký đơn hàng
    st.dataframe(df_orders, use_container_width=True)

    # 3. Nút xuất file CSV (Mở bằng Excel, hỗ trợ font tiếng Việt UTF-8-SIG)
    csv_data = df_orders.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Xuất Nhật ký đơn hàng (.CSV) làm minh chứng",
        data=csv_data,
        file_name=f"Nhat_ky_don_hang_AgriConnectNghiaHanh_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )

    # 4. Cập nhật trạng thái đơn hàng trực tiếp
    st.markdown("---")
    st.write("**Cập nhật trạng thái xử lý đơn hàng:**")
    if "order_code" in df_orders.columns:
        selected_code = st.selectbox("Chọn mã đơn hàng:", df_orders["order_code"].tolist())
        new_status = st.selectbox("Trạng thái mới:", ["Mới", "Đã xác nhận", "Đang giao", "Hoàn thành", "Đã hủy"])
        if st.button("Lưu trạng thái"):
            if supabase_client:
                try:
                    supabase_client.table("orders").update({"status": new_status}).eq("order_code", selected_code).execute()
                    st.success(f"Đã cập nhật đơn {selected_code} sang trạng thái: {new_status}")
                    st.rerun()
                except Exception as e:
                    st.error(f"Lỗi cập nhật: {e}")

with tab_admin:
    st.subheader("🔐 Quản trị cửa hàng")
    admin_password = get_secret("ADMIN_PASSWORD", "")
    if not admin_password:
        st.error("Chưa cấu hình ADMIN_PASSWORD trong Streamlit Secrets. Admin đang khóa.")
        st.code('ADMIN_PASSWORD = "Tạo-mật-khẩu-mạnh-riêng"')
        st.caption("Đặt trong Streamlit Cloud → App → Settings → Secrets. Không ghi mật khẩu vào app.py/GitHub.")
    elif not st.session_state.admin_authenticated:
        with st.form("admin_login"):
            entered = st.text_input("Mật khẩu quản trị", type="password")
            login = st.form_submit_button("Đăng nhập Admin")
        if login:
            if entered == admin_password:
                st.session_state.admin_authenticated = True
                st.rerun()
            else:
                st.error("Mật khẩu không đúng.")
    else:
        top = st.columns([5, 1])
        top[0].success("Đã đăng nhập quản trị")
        if top[1].button("Đăng xuất"):
            st.session_state.admin_authenticated = False
            st.rerun()
        admin_products = load_products()
        admin_orders = load_orders()
        m1, m2, m3 = st.columns(3)
        m1.metric("Tổng sản phẩm", len(admin_products))
        m2.metric("Đang hiển thị", sum(bool(p.get("active")) for p in admin_products))
        m3.metric("Đơn hàng", len(admin_orders))
        admin_section = st.radio("Chức năng", ["Sản phẩm", "Đơn hàng", "Vườn", "Lô & mã QR", "Nhật ký", "Đơn đặt trước", "Cài đặt cửa hàng"], horizontal=True)

        if admin_section == "Sản phẩm":
            st.markdown("### Thêm / sửa sản phẩm")
            choices = ["➕ Thêm sản phẩm mới"] + [f"{p['name']} · {p['id']}" for p in admin_products]
            selected = st.selectbox("Chọn sản phẩm để chỉnh sửa", choices)
            editing = None
            if selected != choices[0]:
                selected_id = selected.rsplit("· ", 1)[-1]
                editing = next((p for p in admin_products if p["id"] == selected_id), None)
            initial = editing or {"id": "", "name": "", "category": "Trái cây nhà vườn", "unit": "kg", "price": 0, "market_price": 0, "image": "", "desc": "", "stock": 0, "active": True}
            with st.form("product_editor", clear_on_submit=False):
                c1, c2 = st.columns(2)
                pid = c1.text_input("Mã sản phẩm", value=initial["id"], disabled=bool(editing))
                pname = c2.text_input("Tên sản phẩm *", value=initial["name"])
                category = c1.selectbox("Danh mục", ["Trái cây nhà vườn", "Bánh tráng", "Nông sản chế biến", "Quà quê", "Đặc sản địa phương"], index=["Trái cây nhà vườn", "Bánh tráng", "Nông sản chế biến", "Quà quê", "Đặc sản địa phương"].index(initial.get("category", "Đặc sản địa phương")) if initial.get("category", "Đặc sản địa phương") in ["Trái cây nhà vườn", "Bánh tráng", "Nông sản chế biến", "Quà quê", "Đặc sản địa phương"] else 4)
                unit = c2.text_input("Đơn vị bán", value=initial["unit"])
                price = c1.number_input("Giá bán (đồng)", min_value=0, value=int(initial.get("price", 0)), step=1000)
                market_price = c2.number_input("Giá tham khảo (đồng)", min_value=0, value=int(initial.get("market_price", 0)), step=1000)
                stock = c1.number_input("Số lượng tồn", min_value=0, max_value=100000, value=int(initial.get("stock", 0)), step=1)
                active = c2.checkbox("Hiển thị / đang bán", value=bool(initial.get("active", True)))
                desc = st.text_area("Mô tả sản phẩm", value=initial.get("desc", ""))
                image_upload = st.file_uploader("Ảnh sản phẩm (jpg/png/webp)", type=["jpg", "jpeg", "png", "webp"])
                save_btn = st.form_submit_button("💾 Lưu sản phẩm", type="primary")
            if save_btn:
                if not pname.strip() or not unit.strip():
                    st.error("Cần nhập tên sản phẩm và đơn vị.")
                else:
                    product_id = (pid.strip() or uuid.uuid4().hex[:10]).lower().replace(" ", "_")
                    image_value = initial.get("image", "")
                    if image_upload:
                        image_value = upload_product_image(image_upload, product_id)
                    record = {"id": product_id, "name": pname.strip(), "category": category, "unit": unit.strip(),
                              "price": int(price), "market_price": int(market_price), "image": image_value,
                              "desc": desc.strip(), "stock": int(stock), "active": bool(active)}
                    ok, backend = save_product(record)
                    if ok:
                        st.success(f"Đã lưu sản phẩm vào {backend}.")
                        st.rerun()
                    else:
                        st.error(backend)
            st.markdown("### Danh sách sản phẩm")
                    
            for p in admin_products:
                row = st.columns([3, 1, 1, 1, 1])
                row[0].write(f"**{p['name']}** · {p['category']}")
                row[1].write(money(p["price"]))
                is_active = bool(p.get("active", True))
                row[2].write("🟢 Đang hiện" if is_active else "🔴 Đang ẩn")

                # NÚT ẨN / HIỆN SẢN PHẨM
                button_label = "🙈 Ẩn" if is_active else "👁️ Hiện"

                if row[3].button(
                    button_label,
                    key=f"toggle_product_{p['id']}"
                ):
                    updated_product = dict(p)
                    updated_product["active"] = not is_active

                    ok, msg = save_product(updated_product)

                    if ok:
                        st.success(
                            f"Đã {'ẩn' if is_active else 'hiện'} sản phẩm {p['name']}."
                        )
                        st.rerun()
                    else:
                        st.error(msg)

                # NÚT XÓA SẢN PHẨM
                if row[4].button(
                    "🗑️ Xóa",
                    key=f"admin_delete_{p['id']}"
                ):
                    ok, msg = delete_product(p["id"])

                    if ok:
                        st.success(f"Đã xóa {p['name']}.")
                        st.rerun()
                    else:
                        st.error(msg)

            st.caption(
                "Sản phẩm đang ẩn sẽ không xuất hiện ở trang mua hàng. "
                "Có thể bấm Hiện để mở bán trở lại."
            )
        elif admin_section == "Đơn hàng":
            st.markdown("### Đơn hàng khách đặt")
            if admin_orders:
                df_export = pd.DataFrame(admin_orders)
                csv_export = df_export.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    label="📥 Xuất Nhật ký đơn hàng (.CSV)",
                    data=csv_export,
                    file_name=f"Nhat_ky_don_hang_QueMinhNghiaHanh_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
            if not admin_orders:
                st.info("Chưa có đơn hàng. Khi khách tạo đơn trên website, đơn sẽ được ghi nhận.")
            for order in admin_orders:
                with st.expander(f"{order.get('id','Đơn')} · {order.get('customer','')} · {money(order.get('total',0))} · {order.get('status','Mới')}"):
                    st.write(f"Điện thoại: {order.get('phone','')}")
                    st.write(f"Địa chỉ: {order.get('address','')}")
                    st.write(order.get("order_text", ""))
                    status = st.selectbox("Trạng thái", ["Mới", "Đã xác nhận", "Đang giao", "Hoàn thành", "Đã hủy"], index=["Mới", "Đã xác nhận", "Đang giao", "Hoàn thành", "Đã hủy"].index(order.get("status", "Mới")) if order.get("status", "Mới") in ["Mới", "Đã xác nhận", "Đang giao", "Hoàn thành", "Đã hủy"] else 0, key=f"status_{order.get('id')}")
                    if st.button("Cập nhật trạng thái", key=f"update_order_{order.get('id')}"):
                        update_order_status(order.get("id"), status)
                        st.success("Đã cập nhật trạng thái.")
                        st.rerun()
        elif admin_section in ["Vườn", "Lô & mã QR", "Nhật ký", "Đơn đặt trước"]:
            if trace_error:
                st.error(load_message)
            elif admin_section == "Vườn":
                admin_farms(farms)
            elif admin_section == "Lô & mã QR":
                admin_lots(farms, lots)
            elif admin_section == "Nhật ký":
                admin_diary(lots, diary)
            else:
                admin_preorders(preorders)
        else:
            st.markdown("### Cấu hình thông tin cửa hàng")
            st.info("Thông tin nhạy cảm nên đặt trong Streamlit Secrets, không lưu trực tiếp vào mã nguồn.")
            st.code("""STORE_NAME = "AgriConnect Nghĩa Hành"
APP_URL = "Địa chỉ web, dùng tạo mã QR"
SELLER_PHONE = "Số điện thoại zalo của người bán"
BANK_NAME = "VietinBank"
BANK_ACCOUNT = "Số tài khoản"
BANK_OWNER = "Tên chủ tài khoản"
BANK_QR_IMAGE = "URL ảnh QR (nếu có)"
ADMIN_PASSWORD = "Mật khẩu quản trị mạnh"
GEMINI_API_KEY = "API Key Gemini"
SUPABASE_URL = "URL dự án Supabase"
SUPABASE_KEY = "Service key hoặc key phù hợp cho backend" """)
            st.caption("Không đăng Service Role Key lên GitHub hoặc gửi cho khách. Khi dùng Supabase, cần tạo bảng products/orders và bucket product-images như hướng dẫn đi kèm.")
