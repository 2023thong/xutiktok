from flask import Flask, jsonify, request, send_from_directory
import requests
import os, ssl
from pymongo import MongoClient
from datetime import datetime, timezone
from flask import render_template
from dotenv import load_dotenv
load_dotenv()


app = Flask(__name__)

NAPXU_API = 'https://app.napxu.com.vn/api/account/QRCode'
KEY = os.getenv('KEYWEBTHU3')
API_KEY = f'{KEY}'
KETNOIMG = os.getenv('KETNOIMOGODB')
client = MongoClient(f"{KETNOIMG}")
db = client["he_thong_xu"]
donhang_col = db["don_hang"]

@app.route('/')
def index():
    return render_template('trangchuqr.html')

@app.route('/get_qr_code', methods=['GET'])
def get_qr_code():
    try:
        payload = {
            'action': 'get',
            'key': API_KEY
        }
        response = requests.post(NAPXU_API, data=payload)
        data = response.json()
        if data.get("success"):
            return jsonify({
                "success": True,
                "qrcode": data["data"]["qrcode"],
                "token": data["data"]["token"]
            })
        else:
            return jsonify({"success": False, "msg": data.get("msg", "Lỗi không rõ.")})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

@app.route('/check_login', methods=['GET'])
def check_login():
    token = request.args.get('token')
    if not token:
        return jsonify({"success": False, "msg": "Thiếu token."})
    try:
        payload = {
            'action': 'check',
            'key': API_KEY,
            'token': token
        }
        response = requests.post(NAPXU_API, data=payload)
        data = response.json()
        if data.get("status") == "ok":
            return jsonify({
                "ok": True,
                "account_id": data["data"]["id"]
            })
        else:
            return jsonify({"success": False, "msg": "Chưa đăng nhập hoặc token không hợp lệ."})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

@app.route('/order_coin', methods=['POST'])
def order_coin():
    try:
        user_id = request.json.get('id')
        coin_add = request.json.get('coin_add')

        if not user_id or not coin_add:
            jsonify({"success": False, "msg": "id" +user_id})
            jsonify({"success": False, "msg": "Tổng tiềng" +coin_add})
            return jsonify({"success": False, "msg": "Thiếu ID hoặc số xu."})

        
        so_tien = int(coin_add) 

        # Tạo thông tin QR
        ten_tk = "PHAM DINH THONG"
        stk = "0385555914"
        bank = "MBBANK"
        noi_dung = f"{user_id}"

        qr_url = (
            f"https://img.vietqr.io/image/{bank}-{stk}-compact2.jpg"
            f"?amount={so_tien}&addInfo={noi_dung}&accountName={ten_tk.replace(' ', '%20')}"
        )

        return jsonify({
            "success": True,
            "msg": "Tạo mã QR thanh toán thành công.",
            "qr_code": qr_url,
            "noi_dung": noi_dung,
            "so_tien": so_tien
        })

    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})
    
    
@app.route('/xac_nhan_chuyen', methods=['POST'])
def xac_nhan_chuyen():
    try:
        data = request.get_json()
        user_id = data.get("id")
        so_xu = data.get("so_xu")
        server = data.get("server")
        hinh_thuc = data.get("hinh_thuc", "amex")

        if not user_id or not so_xu or not server:
            return jsonify({"success": False, "msg": "Thiếu dữ liệu gửi lên."})

        don_hang = {
            "_id": user_id,
            "so_xu": so_xu,
            "server": server,
            "hinh_thuc": hinh_thuc,
            "trang_thai": "cho_duyet",
            "thoi_gian": datetime.now(timezone.utc)
        }

        donhang_col.insert_one(don_hang)

        return jsonify({"success": True, "msg": "Đã ghi nhận đơn hàng."})

    except Exception as e:
        return jsonify({"success": False, "msg": "Lên đơn lỗi f5 rồi thử lại. Hoặc liên hệ admin"})
    
@app.route("/auth/refresh-token-tiktok", methods=["POST"])
def refresh_token_tiktok():
    client_key = os.getenv("CLIENT_KEY")
    client_secret = os.getenv("CLIENT_SECRET")
    
    print(client_key)
    url = "https://open.tiktokapis.com/v2/oauth/token/"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Cache-Control": "no-cache"
    }

    data = {
        "client_key": client_key,
        "client_secret": client_secret,
        "grant_type": "client_credentials"
    }

    response = requests.post(url, headers=headers, data=data)

    print(response.status_code)
    print(response.json())
    return response.json()

@app.route('/don_hang/<user_id>', methods=['GET'])
def lay_don_theo_user_id(user_id):
    try:
        don_hang = donhang_col.find_one({"_id": user_id})  # Truy vấn theo _id
        if don_hang:
            don_hang['_id'] = str(don_hang['_id'])  # Đổi sang string để trả về JSON
            return jsonify({"success": True, "data": don_hang})
        else:
            return jsonify({"success": False, "msg": "Không tìm thấy đơn hàng."})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})



if __name__ == '__main__':
    app.run(debug=True)
