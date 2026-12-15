from argparse import ArgumentParser

from eth_account import Account
from eth_keys import keys
from eth_utils import keccak, to_checksum_address

Account.enable_unaudited_hdwallet_features()


def main():
    parser = ArgumentParser(
        description="Demonstracja portfela HD (BIP-39 / BIP-44) i obliczania adresu Keccak-256"
    )
    parser.add_argument(
        "--mnemonic",
        default=None,
        help="Opcjonalna istniejąca fraza BIP-39 (domyślnie generuje nową losową frazę)",
    )
    parser.add_argument(
        "--hide-mnemonic",
        action="store_true",
        help="Ukryj pełną frazę odzyskiwania na wyjściu (przydatne do zrzutów ekranu)",
    )
    parser.add_argument(
        "-n",
        "--count",
        default=3,
        type=int,
        help="Liczba wyprowadzanych kont (domyślnie 3)",
    )
    args = parser.parse_args()

    if args.mnemonic:
        mnemonic = args.mnemonic.strip()
    else:
        _, mnemonic = Account.create_with_mnemonic()

    print("Fraza odzyskiwania (BIP-39, TYLKO do celów testowych!):")
    if args.hide_mnemonic:
        words = mnemonic.split()
        print(f"{words[0]} {words[1]} ... [UKRYTO {len(words) - 2} SŁÓW]")
    else:
        print(mnemonic)

    print("\nWyprowadzone konta (ścieżka BIP-44: m/44'/60'/0'/0/n):")
    acct0 = None
    for i in range(args.count):
        path = f"m/44'/60'/0'/0/{i}"
        acct = Account.from_mnemonic(mnemonic, account_path=path)
        if i == 0:
            acct0 = acct
        print(f"Konto {i} ({path}): {acct.address}  klucz: {acct.key.hex()[:8]}...")

    # Zadanie 2.3: wypisanie 64-bajtowego klucza publicznego dla Konta 0
    # oraz samodzielne obliczenie adresu Ethereum (ostatnie 20 bajtów Keccak-256)
    priv_key = keys.PrivateKey(acct0.key)
    pub_key = priv_key.public_key
    pub_bytes = pub_key.to_bytes()  # 64 bajty (nieskompresowany klucz secp256k1 bez prefiksu 0x04)

    pub_hash = keccak(pub_bytes)
    raw_address = "0x" + pub_hash[-20:].hex()
    checksum_address = to_checksum_address(raw_address)

    print("\nWeryfikacja wyprowadzenia adresu dla Konta 0:")
    print(f"Klucz publiczny (64 B, hex): 0x{pub_bytes.hex()}")
    print(f"Keccak-256(klucz publiczny): 0x{pub_hash.hex()}")
    print(f"Ostatnie 20 bajtów (raw):    {raw_address}")
    print(f"Adres EIP-55 (obliczony):    {checksum_address}")
    print(f"Adres z eth-account:         {acct0.address}")
    print(f"Zgodność adresów:            {checksum_address == acct0.address}")


if __name__ == "__main__":
    main()
