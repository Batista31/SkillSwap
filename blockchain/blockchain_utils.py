# Blockchain Integration Script
from web3 import Web3
import json
import os

# Connect to Ethereum network (use Infura or local Ganache)
w3 = Web3(Web3.HTTPProvider('https://mainnet.infura.io/v3/YOUR_INFURA_KEY'))  # Replace with your key

# Load contract ABI and address
with open('blockchain/SkillCertificate.json', 'r') as f:  # Assuming compiled contract JSON
    contract_data = json.load(f)

contract_address = '0x...'  # Deployed contract address
contract = w3.eth.contract(address=contract_address, abi=contract_data['abi'])

def issue_certificate(user_wallet, skill, ipfs_hash):
    # Build transaction
    tx = contract.functions.issueCertificate(user_wallet, skill, ipfs_hash).build_transaction({
        'from': w3.eth.accounts[0],  # Your account
        'nonce': w3.eth.get_transaction_count(w3.eth.accounts[0]),
        'gas': 200000,
        'gasPrice': w3.to_wei('20', 'gwei')
    })
    
    # Sign and send
    signed_tx = w3.eth.account.sign_transaction(tx, private_key='YOUR_PRIVATE_KEY')
    tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
    
    return w3.to_hex(tx_hash)

# Example usage
# hash = issue_certificate('0xUserAddress', 'Python Programming', 'ipfs://hash')
# print(hash)