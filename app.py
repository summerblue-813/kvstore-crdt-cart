from flask import Flask, request, jsonify
import uuid
import threading
import time
import requests
import socket

app = Flask(__name__)

NODES = ["http://node1-phone:5000", "http://node2-pc:5000", "http://node3-pad:5000", "http://node4-edge:5000"]
cart = {}
vv = {"node1-phone": 0, "node2-pc": 0, "node3-pad": 0, "node4-edge": 0}

# 【核心】启动时立刻、马上获取自己的名字，绝不拖延
MY_ID = socket.gethostname()
print(f"✅ 当前节点 ID 是: {MY_ID}", flush=True)


@app.route('/add', methods=['POST'])
def add_item():
    global cart, vv
    try:
        data = request.json
        item = data.get('item')
        if not item:
            return jsonify({"error": "no item"}), 400

        tag = f"{MY_ID}-{str(uuid.uuid4())[:8]}"
        if item not in cart:
            cart[item] = []
        cart[item].append(tag)

        if MY_ID in vv:
            vv[MY_ID] += 1

        return jsonify({"status": "ok", "cart": cart})
    except Exception as e:
        print(f"❌ 添加失败: {e}", flush=True)
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/get', methods=['GET'])
def get_cart():
    return jsonify(cart)


@app.route('/sync', methods=['POST'])
def sync_data():
    global cart
    remote_data = request.json.get('cart', {})
    for item, tags in remote_data.items():
        if item not in cart:
            cart[item] = list(set(tags))
        else:
            cart[item] = list(set(cart[item] + tags))
    return jsonify({"status": "ok"})


def background_sync():
    global MY_ID
    time.sleep(2)  # 等大家启动

    # 加一个死循环保护，防止 MY_ID 没拿到就死掉
    while not MY_ID:
        MY_ID = socket.gethostname()
        time.sleep(1)

    while True:
        for node_url in NODES:
            # 这里绝对不会再报错了，因为 MY_ID 绝对有值
            if MY_ID in node_url:
                continue
            try:
                requests.post(f"{node_url}/sync", json={"cart": cart}, timeout=2)
            except Exception:
                pass
        time.sleep(5)


threading.Thread(target=background_sync, daemon=True).start()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
