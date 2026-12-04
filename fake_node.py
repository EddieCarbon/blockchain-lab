from argparse import ArgumentParser
from time import perf_counter

from flask import Flask, jsonify

from blockchain import Blockchain

app = Flask(__name__)
fake = None
fake_declared_length = 999


def build_fake_chain(variant="A", blocks=5):
    start = perf_counter()

    if variant == "A":
        # Wariant A: zmiana kwoty w bloku 2 BEZ ponownego wydobycia + falszywa dlugosc 999
        bc = Blockchain(difficulty=4)
        for _ in range(blocks):
            bc.mine("attacker")
        bc.chain[1]["transactions"][0]["amount"] = 1000
        declared_length = 999

    elif variant == "B":
        # Wariant B: wydobycie lancucha z nizsza trudnoscia (2 zamiast 4)
        bc = Blockchain(difficulty=2)
        for _ in range(blocks):
            bc.mine("attacker")
        declared_length = len(bc.chain)

    elif variant == "C":
        # Wariant C: modyfikacja bloku 2 i ponowne wydobycie wszystkich kolejnych blokow
        # z wlasciwa trudnoscia (4), budujac dluzszy poprawny lancuch (symulacja ataku 51%)
        bc = Blockchain(difficulty=4)
        for _ in range(blocks):
            bc.mine("attacker")

        bc.chain[1]["transactions"][0]["amount"] = 1000
        for i in range(1, len(bc.chain)):
            block = bc.chain[i]
            block["merkle_root"] = bc.compute_merkle_root(block["transactions"])
            block["previous_hash"] = bc.hash(bc.chain[i - 1])
            bc.proof_of_work(block)
        declared_length = len(bc.chain)

    else:
        raise ValueError(f"Nieznany wariant: {variant}")

    elapsed = perf_counter() - start
    return bc, declared_length, elapsed


@app.get("/chain")
def chain():
    return jsonify({"chain": fake.chain, "length": fake_declared_length}), 200


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("-p", "--port", default=5003, type=int)
    parser.add_argument(
        "-v", "--variant", default="A", choices=["A", "B", "C"], help="Wariant ataku"
    )
    parser.add_argument(
        "-b", "--blocks", default=5, type=int, help="Liczba wydobytych blokow"
    )
    args = parser.parse_args()

    fake, fake_declared_length, elapsed = build_fake_chain(args.variant, args.blocks)
    print(
        f"[fake_node] Wariant {args.variant}: zbudowano {len(fake.chain)} blokow "
        f"(zadeklarowana dlugosc={fake_declared_length}) w {elapsed:.3f} s"
    )
    app.run(host="127.0.0.1", port=args.port, debug=False)
