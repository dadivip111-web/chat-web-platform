from flask import Flask,render_template,jsonify
from flask_socketio import SocketIO
import os
import threading  # 保活专用，不影响业务
import requests   # 保活专用，不影响业务

app = Flask(__name__)
sio = SocketIO(app,cors_allowed_origins="*")

user_data = {}
chat_data = {}

# ====================
# 保活功能（自动防休眠，不影响任何聊天逻辑）
# ====================
def keep_alive():
    import time
    while True:
        try:
            # 每5分钟访问一次自己，防止Railway休眠
            port = os.environ.get("PORT", 5000)
            requests.get(f"http://127.0.0.1:{port}")
        except:
            pass
        time.sleep(300)  # 5分钟保活一次

# 启动保活线程（后台运行，不干扰聊天）
threading.Thread(target=keep_alive, daemon=True).start()

@app.route('/')
def user_html():
    return render_template("用户端.html")

@app.route('/admin')
def admin_html():
    return render_template("客服端.html")

@app.route('/getuser')
def get_user():
    return jsonify(user_data)

@app.route('/getchat/<uid>')
def get_chat(uid):
    return jsonify(chat_data.get(uid,[]))

@sio.on("chatmsg")
def recv_msg(data):
    uid = data["uid"]
    if uid not in user_data:
        user_data[uid] = {"name":"访客","num":1}
    else:
        if data["type"]=="user":
            user_data[uid]["num"] +=1
    if uid not in chat_data:
        chat_data[uid] = []
    chat_data[uid].append(data)
    sio.emit("pushmsg",data,broadcast=True)
    sio.emit("upuser",broadcast=True)

@sio.on("readnum")
def read_num(uid):
    if uid in user_data:
        user_data[uid]["num"]=0
    sio.emit("upuser",broadcast=True)

# ====================
# 云服务器端口适配
# ====================
if __name__=="__main__":
    port = int(os.environ.get("PORT", 5000))
    sio.run(app, host="0.0.0.0", port=port)