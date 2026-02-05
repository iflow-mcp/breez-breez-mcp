import asyncio
import logging
import os
import sys
import json
from contextlib import asynccontextmanager
from typing import Annotated, Dict, Any, List

# Import standard MCP SDK
from mcp.server.stdio import stdio_server
from mcp.server import Server
from mcp.types import Tool, TextContent
from pydantic import Field

from .config import Config
from .sdk_manager import SDKManager

# Global SDK manager
sdk_manager = None

# Create MCP server
server = Server("breez-mcp")

async def initialize_sdk():
    """Initialize SDK"""
    global sdk_manager
    logging.info("Starting Breez MCP server...")
    sdk_manager = SDKManager()
    await sdk_manager.connect()

async def cleanup_sdk():
    """Cleanup SDK"""
    global sdk_manager
    if sdk_manager:
        await sdk_manager.disconnect()
        logging.info("Server shutdown complete")

@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools"""
    return [
        Tool(
            name="get_balance",
            description="Get wallet balance with limits and formatted amounts",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="get_node_info", 
            description="Get detailed node information including capabilities and sync status",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="send_payment",
            description="Send a Lightning payment with complete transaction details",
            inputSchema={
                "type": "object",
                "properties": {
                    "invoice": {
                        "type": "string",
                        "description": "BOLT11 invoice to pay"
                    }
                },
                "required": ["invoice"]
            }
        ),
        Tool(
            name="create_invoice",
            description="Generate a BOLT11 invoice with all invoice data",
            inputSchema={
                "type": "object",
                "properties": {
                    "amount_sats": {
                        "type": "integer",
                        "description": "Amount in satoshis",
                        "minimum": 1
                    },
                    "description": {
                        "type": "string",
                        "description": "Payment description",
                        "default": "MCP Payment"
                    }
                },
                "required": ["amount_sats"]
            }
        ),
        Tool(
            name="list_payments",
            description="List recent payments with full details",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of payments to return",
                        "minimum": 1,
                        "maximum": 100,
                        "default": 10
                    }
                }
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Call a tool"""
    if not sdk_manager:
        return [TextContent(type="text", text="SDK not initialized")]
    
    try:
        if name == "get_balance":
            result = await get_balance()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "get_node_info":
            result = await get_node_info()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "send_payment":
            invoice = arguments.get("invoice")
            result = await send_payment(invoice)
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "create_invoice":
            amount_sats = arguments.get("amount_sats")
            description = arguments.get("description", "MCP Payment")
            result = await create_invoice(amount_sats, description)
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "list_payments":
            limit = arguments.get("limit", 10)
            result = await list_payments(limit)
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        logging.error(f"Error calling tool {name}: {e}")
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]

async def get_balance() -> Dict[str, Any]:
    """Get wallet balance"""
    from breez_sdk_spark import GetInfoRequest
    info = await sdk_manager.get_sdk().get_info(request=GetInfoRequest(ensure_synced=True))

    balance = {
        "balance_sat": getattr(info, 'balance_sats', 0) if hasattr(info, 'balance_sats') else 0,
        "pending_incoming_sat": getattr(info, 'pending_incoming_sats', 0) if hasattr(info, 'pending_incoming_sats') else 0,
        "pending_outgoing_sat": getattr(info, 'pending_outgoing_sats', 0) if hasattr(info, 'pending_outgoing_sats') else 0,
    }

    if hasattr(info, 'max_payable_sats'):
        balance["max_payable_sat"] = info.max_payable_sats
    if hasattr(info, 'max_receivable_sats'):
        balance["max_receivable_sat"] = info.max_receivable_sats

    balance["balance_formatted"] = f"{balance['balance_sat']:,} sats"
    return balance

async def get_node_info() -> Dict[str, Any]:
    """Get node information"""
    from breez_sdk_spark import GetInfoRequest
    info = await sdk_manager.get_sdk().get_info(request=GetInfoRequest(ensure_synced=True))

    node_info = {}
    for attr in ['id', 'node_id', 'nodeId', 'pubkey', 'public_key', 'node_pubkey']:
        if hasattr(info, attr):
            node_info["node_id"] = getattr(info, attr)
            break

    node_info["network"] = str(getattr(info, 'network', 'unknown')) if hasattr(info, 'network') else 'unknown'
    node_info["channels_count"] = len(info.channels) if hasattr(info, 'channels') and info.channels else 0
    node_info["synced"] = getattr(info, 'synced', True) if hasattr(info, 'synced') else True

    if hasattr(info, 'balance_sats'):
        node_info["balance_sat"] = info.balance_sats
        node_info["balance_formatted"] = f"{info.balance_sats:,} sats"

    return node_info

async def send_payment(invoice: str) -> Dict[str, Any]:
    """Send a Lightning payment"""
    from breez_sdk_spark import PrepareSendPaymentRequest, SendPaymentRequest

    sdk = sdk_manager.get_sdk()
    prepare_request = PrepareSendPaymentRequest(payment_request=invoice)
    prepare_response = await sdk.prepare_send_payment(request=prepare_request)

    send_request = SendPaymentRequest(prepare_response=prepare_response)
    send_response = await sdk.send_payment(request=send_request)

    result = {"status": "success", "message": "Payment sent successfully"}

    if hasattr(send_response, 'payment') and send_response.payment:
        payment = send_response.payment
        result["id"] = getattr(payment, 'id', None)
        result["amount_sat"] = getattr(payment, 'amount', None)
        result["tx_id"] = getattr(payment, 'tx_id', None)

    if hasattr(send_response, 'payment_hash'):
        result["txid"] = send_response.payment_hash

    return result

async def create_invoice(amount_sats: int, description: str = "MCP Payment") -> Dict[str, Any]:
    """Create a Lightning invoice"""
    from breez_sdk_spark import ReceivePaymentRequest, ReceivePaymentMethod

    sdk = sdk_manager.get_sdk()
    payment_method = ReceivePaymentMethod.BOLT11_INVOICE(
        description=description,
        amount_sats=amount_sats
    )
    request = ReceivePaymentRequest(payment_method=payment_method)
    response = await sdk.receive_payment(request=request)

    result = {
        "status": "success",
        "message": "Invoice created successfully",
        "amount_sat": amount_sats,
        "description": description
    }

    if hasattr(response, 'payment_request'):
        result["invoice"] = response.payment_request
    if hasattr(response, 'payment_hash'):
        result["payment_hash"] = response.payment_hash

    return result

async def list_payments(limit: int = 10) -> Dict[str, Any]:
    """List recent payments"""
    from breez_sdk_spark import ListPaymentsRequest

    sdk = sdk_manager.get_sdk()
    request = ListPaymentsRequest(limit=limit, sort_ascending=False)
    response = await sdk.list_payments(request=request)

    result = {"payments": [], "total_count": 0}

    if hasattr(response, 'payments') and response.payments:
        result["total_count"] = len(response.payments)
        for payment in response.payments:
            payment_data = {
                'id': getattr(payment, 'id', None),
                'timestamp': getattr(payment, 'timestamp', None),
                'amount_sat': getattr(payment, 'amount', None),
                'status': str(getattr(payment, 'status', 'UNKNOWN')),
            }
            result["payments"].append(payment_data)

    return result

def run():
    """Entry point for setuptools - runs the async main function"""
    asyncio.run(main())

async def main():
    """Main entry point"""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        stream=sys.stdout
    )

    # Initialize SDK
    await initialize_sdk()

    try:
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options()
            )
    finally:
        await cleanup_sdk()

if __name__ == "__main__":
    run()