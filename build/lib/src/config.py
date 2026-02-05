import os
from dotenv import load_dotenv
from breez_sdk_spark import Network

load_dotenv()

class Config:
    def __init__(self):
        # Check if we're in test mode
        self.test_mode = os.getenv("BREEZ_TEST_MODE", "false").lower() == "true"
        
        if self.test_mode:
            # In test mode, use dummy values
            self.api_key = "test_api_key"
            self.mnemonic = "test mnemonic word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12"
        else:
            # In production mode, require real values
            self.api_key = os.getenv("BREEZ_API_KEY")
            self.mnemonic = os.getenv("BREEZ_MNEMONIC")
            
            if not all([self.api_key, self.mnemonic]):
                raise ValueError("Missing required environment variables: BREEZ_API_KEY, BREEZ_MNEMONIC")
        
        self.network = Network.TESTNET if os.getenv("BREEZ_NETWORK", "mainnet").lower() == "testnet" else Network.MAINNET
        self.data_dir = os.getenv("BREEZ_DATA_DIR", "./data")