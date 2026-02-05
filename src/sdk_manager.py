import asyncio
import logging
import os
from breez_sdk_spark import (
    BreezSdk,
    connect,
    ConnectRequest,
    default_config,
    Seed
)
from .config import Config

# Mock SDK for testing
class MockBreezSdk:
    def __init__(self):
        self.connected = True

    async def disconnect(self):
        self.connected = False

    async def get_info(self, request=None):
        return MockNodeInfo()

    async def prepare_send_payment(self, request=None):
        return MockPrepareResponse()

    async def send_payment(self, request=None):
        return MockSendPaymentResponse()

    async def receive_payment(self, request=None):
        return MockReceivePaymentResponse()

    async def list_payments(self, request=None):
        return MockListPaymentsResponse()

class MockNodeInfo:
    def __init__(self):
        self.id = "test_node_id_123456789"
        self.balance_sats = 1000000
        self.pending_incoming_sats = 0
        self.pending_outgoing_sats = 50000
        self.max_payable_sats = 950000
        self.max_receivable_sats = 2000000
        self.network = "mainnet"
        self.channels = []
        self.synced = True
        self.block_height = 800000

class MockPrepareResponse:
    def __init__(self):
        pass

class MockSendPaymentResponse:
    def __init__(self):
        self.payment = MockPayment()
        self.payment_hash = "test_payment_hash_123"

class MockReceivePaymentResponse:
    def __init__(self):
        self.payment_request = "lnbc1000n1p3knh2dpp5jfqh5..."
        self.payment_hash = "test_invoice_hash_456"
        self.fee_sats = 1

class MockPayment:
    def __init__(self):
        self.id = "test_payment_id_123"
        self.timestamp = 1234567890
        self.amount = 1000
        self.fees = 10
        self.payment_type = "PaymentType.SEND"
        self.status = "PaymentStatus.COMPLETED"
        self.destination = "lnbc..."
        self.tx_id = "test_tx_id_789"
        self.details = MockPaymentDetails()

class MockPaymentDetails:
    def __init__(self):
        self.payment_hash = "test_payment_hash_123"
        self.preimage = "test_preimage_abc"
        self.description = "Test payment"
        self.invoice = "lnbc1000n1p3knh2d..."

class MockListPaymentsResponse:
    def __init__(self):
        self.payments = [MockPayment()]

class SDKManager:
    def __init__(self):
        self.config = Config()
        self.sdk: BreezSdk = None
        self.test_mode = os.getenv("BREEZ_TEST_MODE", "false").lower() == "true"

    async def connect(self):
        try:
            if self.test_mode:
                # Use mock SDK for testing
                self.sdk = MockBreezSdk()
                logging.info("Connected to Mock Breez SDK (test mode)")
            else:
                # Use real SDK
                seed = Seed.MNEMONIC(mnemonic=self.config.mnemonic, passphrase=None)
                config = default_config(network=self.config.network)
                config.api_key = self.config.api_key

                self.sdk = await connect(
                    request=ConnectRequest(
                        config=config,
                        seed=seed,
                        storage_dir=self.config.data_dir
                    )
                )
                logging.info("Connected to Breez SDK")
        except Exception as e:
            logging.error(f"Failed to connect: {e}")
            raise

    async def disconnect(self):
        if self.sdk:
            await self.sdk.disconnect()
            logging.info("Disconnected from Breez SDK")

    def get_sdk(self) -> BreezSdk:
        if not self.sdk:
            raise RuntimeError("SDK not connected")
        return self.sdk