from flask import Flask, request, jsonify
import uuid

app = Flask(__name__)
cart = {}

@app.route('/add', methods=['POST'])
def add_item():
    data = request.json
    item = data.get('item')
    if not item:
        return jsonify({"error": "no item"}), 400
    tag = str(uuid.uuid4())
    if item not in cart:
        cart[item] = []
    cart[item].append(tag)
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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
