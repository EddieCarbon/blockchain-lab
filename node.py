import os
from argparse import ArgumentParser
from functools import wraps
from uuid import uuid4

from flask import Flask, jsonify, request

from blockchain import Blockchain

app = Flask(__name__)
node_identifier = str(uuid4()).replace("-", "")
blockchain = Blockchain()

API_KEY = os.environ.get("NODE_API_KEY", "tajny-klucz-lab3")


def require_api_key(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        provided_key = request.headers.get("X-API-Key")
        if not provided_key or provided_key != API_KEY:
            return jsonify({"error": "Brak lub nieprawidłowy nagłówek X-API-Key"}), 401
        return func(*args, **kwargs)

    return wrapper


@app.get("/chain")
def full_chain():
    return jsonify(
        {
            "chain": blockchain.chain,
            "length": len(blockchain.chain),
            "cumulative_work": blockchain.cumulative_work(blockchain.chain),
        }
    ), 200


@app.post("/transactions/new")
def new_transaction():
    if not request.data or not request.data.strip():
        return jsonify({"error": "Treść żądania nie może być pusta"}), 400

    values = request.get_json(silent=True)
    if not isinstance(values, dict):
        return jsonify({"error": "Niepoprawny format JSON"}), 400

    try:
        sender, recipient, amount = blockchain.validate_transaction_payload(values)
        index = blockchain.new_transaction(sender, recipient, amount)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"message": f"Transakcja zostanie dodana do bloku {index}"}), 201


@app.post("/mine")
@require_api_key
def mine():
    block = blockchain.mine(node_identifier)
    return jsonify(
        {
            "message": "Wydobyto nowy blok",
            "block": block,
            "hash": blockchain.hash(block),
        }
    ), 200


@app.get("/transactions/pending")
def pending_transactions():
    return jsonify(
        {
            "pending_transactions": blockchain.current_transactions,
            "count": len(blockchain.current_transactions),
        }
    ), 200


@app.get("/block/<int:index>")
def get_block(index):
    for block in blockchain.chain:
        if block["index"] == index:
            return jsonify({"block": block, "hash": blockchain.hash(block)}), 200

    return jsonify({"error": f"Blok o indeksie {index} nie istnieje"}), 404


@app.post("/nodes/register")
def register_nodes():
    values = request.get_json(silent=True) or {}
    nodes = values.get("nodes")
    if not nodes or not isinstance(nodes, list):
        return jsonify({"error": "Podaj liste wezlow w polu 'nodes'"}), 400
    try:
        for node in nodes:
            blockchain.register_node(node)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(
        {"message": "Dodano wezly", "total_nodes": sorted(blockchain.nodes)}
    ), 201


@app.post("/nodes/resolve")
def consensus():
    replaced = blockchain.resolve_conflicts()
    message = (
        "Lancuch zostal zastapiony" if replaced else "Lancuch lokalny jest aktualny"
    )
    return jsonify(
        {
            "message": message,
            "chain": blockchain.chain,
            "pending_transactions": blockchain.current_transactions,
            "cumulative_work": blockchain.cumulative_work(blockchain.chain),
        }
    ), 200


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("-p", "--port", default=5000, type=int)
    parser.add_argument("-d", "--difficulty", default=4, type=int)
    parser.add_argument("--max-reorg-depth", default=None, type=int)
    args = parser.parse_args()
    blockchain = Blockchain(
        difficulty=args.difficulty, max_reorg_depth=args.max_reorg_depth
    )
    app.run(host="127.0.0.1", port=args.port, debug=False)
