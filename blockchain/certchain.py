import os
import json
from web3 import Web3
from dotenv import load_dotenv

load_dotenv()

# Configuration
RPC_URL = os.getenv("WEB3_PROVIDER_URI", "http://127.0.0.1:7545")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")
PRIVATE_KEY = os.getenv("WALLET_PRIVATE_KEY")

w3 = Web3(Web3.HTTPProvider(RPC_URL))

ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "internalType": "uint256", "name": "certId", "type": "uint256"},
            {"indexed": True, "internalType": "address", "name": "user", "type": "address"},
            {"indexed": False, "internalType": "string", "name": "ipfsHash", "type": "string"}
        ],
        "name": "CertificateIssued",
        "type": "event"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "_user", "type": "address"},
            {"internalType": "string", "name": "_ipfsHash", "type": "string"}
        ],
        "name": "issueCertificate",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "certificateCount",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "name": "certificates",
        "outputs": [
            {"internalType": "address", "name": "user", "type": "address"},
            {"internalType": "string", "name": "ipfsHash", "type": "string"},
            {"internalType": "uint256", "name": "issuedAt", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]

def issue_certificate_on_chain(user_wallet, ipfs_hash):
    # Reload environment variables to catch dynamic updates
    load_dotenv(override=True)
    current_contract = os.getenv("CONTRACT_ADDRESS")
    current_key = os.getenv("WALLET_PRIVATE_KEY")
    
    if not current_contract or not current_key:
        raise ValueError("Missing blockchain configuration. Set CONTRACT_ADDRESS and WALLET_PRIVATE_KEY in .env")

    # Initialize contract with fresh config
    contract = w3.eth.contract(address=current_contract, abi=ABI)
    
    # Get the account (derived from private key)
    account = w3.eth.account.from_key(current_key)
    sender_address = account.address

    # Build transaction
    # Note: Gas limit is hardcoded but in prod should be estimated
    tx = contract.functions.issueCertificate(user_wallet, ipfs_hash).build_transaction({
        'from': sender_address,
        'nonce': w3.eth.get_transaction_count(sender_address),
        'gas': 2000000,
        'gasPrice': w3.to_wei('20', 'gwei')
    })
    
    # Sign and send
    signed_tx = w3.eth.account.sign_transaction(tx, private_key=current_key)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
    
    return w3.to_hex(tx_hash)
