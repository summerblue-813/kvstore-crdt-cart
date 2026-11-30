from flask import Flask, request, jsonify
import uuid
import threading
import time
import requests

app = Flask(__name__)

# 节点列表（Docker内部会自动解析这些主机名）
NODES = ["http://node1-phone:5000", "http://node2-pc:5000", "http://node3-pad:5000", "http://node4-edge:5000"]

# 购物车状态： { 'apple': ['tag1', 'tag2'] }
cart = {} 

# 版本向量（简化版）： { 'node1-phone': 0, 'node2-pc': 0, ... }
# 记录本节点处理过的最新操作序号
vv = { "node1-phone": 0, "node2-pc": 0, "node3-pad": 0, "node4-edge": 0 }
MY_ID = None # 本节点ID，启动时动态获取

@app.route('/add', methods=['POST'])
def add_item():
    global MY_ID, cart, vv
    data = request.json
    item = data.get('item')
    if not item:
        return jsonify({"error": "no item"}), 400
    
    # 生成唯一标签
    tag = f"{MY_ID}-{str(uuid.uuid4())[:8]}"
    if item not in cart:
        cart[item] = []
    cart[item].append(tag)
    
    # 更新自己的版本向量
    if MY_ID:
        vv[MY_ID] += 1
        
    return jsonify({"status": "ok", "cart": cart})

@app.route('/remove', methods=['POST'])
def remove_item():
    data = request.json
    item = data.get('item')
    if item in cart:
        del cart[item]
    return jsonify({"status": "ok", "cart": cart})

@app.route('/get', methods=['GET'])
def get_cart():
    return jsonify(cart)

# ================= 核心：同步与合并逻辑 =================

@app.route('/sync', methods=['POST'])
def sync_data():
    """接收其他节点发来的数据，进行合并"""
    global cart
    remote_data = request.json.get('cart', {})
    
    # OR-Set 合并规则：取双方 tag 的并集
    for item, tags in remote_data.items():
        if item not in cart:
            cart[item] = list(set(tags))
        else:
            # 合并标签并去重
            merged_tags = list(set(cart[item] + tags))
            cart[item] = merged_tags
    return jsonify({"status": "ok"})

def background_sync():
    """后台线程：每5秒向其他所有节点推送一次数据"""
    global MY_ID
    time.sleep(2) # 等待所有节点启动
    # 获取自己的主机名作为 ID
    import socket
    MY_ID = socket.gethostname()
    print(f"当前节点 ID 是: {MY_ID}", flush=True)

    while True:
        for node_url in NODES:
            # 不给自己发
            if MY_ID in node_url:
                continue
            try:
                # 发送本地数据给其他节点
                requests.post(f"{node_url}/sync", json={"cart": cart}, timeout=2)
            except Exception:
                pass # 网络断开时这里会报错，忽略即可，正好用来模拟分区
        time.sleep(5)

# 启动后台同步线程
threading.Thread(target=background_sync, daemon=True).start()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
