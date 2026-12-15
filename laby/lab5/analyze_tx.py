from argparse import ArgumentParser
import math

import requests

API_URLS = {
    "mainnet": "https://mempool.space/api",
    "signet": "https://mempool.space/signet/api",
    "testnet4": "https://mempool.space/testnet4/api",
}


def get_tip_height(api_url):
    response = requests.get(f"{api_url}/blocks/tip/height", timeout=10)
    response.raise_for_status()
    return int(response.text.strip())


def analyze_transaction(txid, network="mainnet"):
    api_url = API_URLS[network]
    tx = requests.get(f"{api_url}/tx/{txid}", timeout=10)
    tx.raise_for_status()
    tx = tx.json()

    tip_height = get_tip_height(api_url)
    status = tx.get("status", {})
    block_height = status.get("block_height")
    confirmed = status.get("confirmed", False)
    confirmations = (
        tip_height - block_height + 1
        if confirmed and block_height is not None
        else 0
    )

    is_coinbase = any(
        vin.get("is_coinbase") or vin.get("prevout") is None for vin in tx["vin"]
    )
    total_out = sum(vout["value"] for vout in tx["vout"])
    vsize = math.ceil(tx["weight"] / 4)

    print(f"Sieć: {network}")
    print(f"TXID: {tx['txid']}")
    print(f"Liczba wejść: {len(tx['vin'])}, liczba wyjść: {len(tx['vout'])}")
    print(f"Rozmiar wirtualny (vsize): {vsize} vB (waga: {tx['weight']} WU)")

    if is_coinbase:
        print("Typ transakcji: COINBASE (brak prevout — emisja nowych monet + opłaty z bloku)")
        print(f"Suma wyjść (nagroda + opłaty): {total_out / 1e8:.8f} BTC ({total_out} sat)")
        scriptsig_hex = tx["vin"][0].get("scriptsig", "")
        if scriptsig_hex:
            decoded = bytes.fromhex(scriptsig_hex).decode("ascii", errors="replace")
            print(f"Coinbase scriptsig (ASCII): {decoded}")
    else:
        total_in = sum(vin["prevout"]["value"] for vin in tx["vin"])
        fee = total_in - total_out
        print(f"Suma wejść:  {total_in / 1e8:.8f} BTC ({total_in} sat)")
        print(f"Suma wyjść:  {total_out / 1e8:.8f} BTC ({total_out} sat)")
        print(f"Opłata:      {fee / 1e8:.8f} BTC ({fee} sat, {fee / vsize:.2f} sat/vB)")

    if confirmed and block_height is not None:
        print(
            f"Blok: {block_height} (wysokość najnowszego bloku: {tip_height}, "
            f"liczba potwierdzeń: {confirmations})"
        )
    else:
        print(
            f"Status: niepotwierdzona w mempoolu (wysokość najnowszego bloku: {tip_height}, "
            f"liczba potwierdzeń: 0)"
        )

    print("\nWejścia:")
    for i, vin in enumerate(tx["vin"]):
        if vin.get("is_coinbase") or vin.get("prevout") is None:
            print(f"  [{i}] coinbase (brak adresu źródłowego)")
        else:
            prev = vin["prevout"]
            print(
                f"  [{i}] {prev.get('scriptpubkey_type', 'unknown')} "
                f"{prev.get('scriptpubkey_address', '-')} "
                f"{prev['value']} sat (z {vin['txid']}:{vin['vout']})"
            )

    print("\nWyjścia:")
    for i, vout in enumerate(tx["vout"]):
        print(
            f"  [{i}] {vout.get('scriptpubkey_type', 'unknown')} "
            f"{vout.get('scriptpubkey_address', '-')} "
            f"{vout['value']} sat ({vout['value'] / 1e8:.8f} BTC)"
        )


if __name__ == "__main__":
    parser = ArgumentParser(description="Analiza transakcji Bitcoin przez API mempool.space")
    parser.add_argument(
        "txid",
        nargs="?",
        default="a1075db55d416d3ca199f55b6084e2115b9345e16c5cf302fc80e9d5fbf5d48d",
        help="Identyfikator transakcji (txid)",
    )
    parser.add_argument(
        "-n",
        "--network",
        default="mainnet",
        choices=list(API_URLS.keys()),
        help="Sieć Bitcoin (domyślnie mainnet)",
    )
    args = parser.parse_args()
    analyze_transaction(args.txid, args.network)
