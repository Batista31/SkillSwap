from app.blockchain.cert_chain import issue_certificate_on_chain
import os
import requests

PINATA_JWT = os.getenv("PINATA_JWT")
PINATA_URL = "https://api.pinata.cloud/pinning/pinJSONToIPFS"


def upload_certificate_to_ipfs(certificate_data: dict) -> dict:
    headers = {
        "Authorization": f"Bearer {PINATA_JWT}",
        "Content-Type": "application/json"
    }

    response = requests.post(
        PINATA_URL,
        headers=headers,
        json={
            "pinataContent": certificate_data
        }
    )

    response.raise_for_status()

    ipfs_hash = response.json()["IpfsHash"]

    # 🔗 write IPFS hash to blockchain
    tx_hash = issue_certificate_on_chain(
        user_wallet=certificate_data["wallet_address"],
        ipfs_hash=ipfs_hash
    )

    return {
        "ipfs_hash": ipfs_hash,
        "tx_hash": tx_hash
    }
