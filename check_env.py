from dotenv import load_dotenv
import os

load_dotenv()

contract = os.getenv("CONTRACT_ADDRESS")
key = os.getenv("WALLET_PRIVATE_KEY")

print(f"Contract Address Present: {bool(contract)}")
print(f"Private Key Present: {bool(key)}")

if not contract or not key:
    print("\n❌ MISSING CONFIGURATION")
    print("Please add the following to your .env file:")
    print("CONTRACT_ADDRESS=0x... (from Remix/Ganache)")
    print("WALLET_PRIVATE_KEY=0x... (from Ganache Account)")
else:
    print("\n✅ Configuration looks good! (Make sure to restart your Flask app)")
