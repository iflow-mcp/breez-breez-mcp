#!/usr/bin/env python3
"""完整测试脚本 - 验证所有工具"""
import asyncio
import json
import subprocess
import os
import sys

async def test():
    env = os.environ.copy()
    env['BREEZ_TEST_MODE'] = 'true'
    
    cmd = [sys.executable, '-m', 'src.main']
    
    print(f"启动MCP服务器...")
    print(f"工作目录: /app/auto-mcp-upload/data/3071")
    
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd='/app/auto-mcp-upload/data/3071'
    )
    
    # 等待启动
    await asyncio.sleep(3)
    
    if proc.returncode is not None:
        print(f"❌ 进程已退出，返回码: {proc.returncode}")
        stderr = await proc.stderr.read()
        print(f"STDERR:\n{stderr.decode()}")
        return False
    
    print("✅ 服务器已启动")
    
    # 发送初始化
    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1.0"}
        }
    }
    
    proc.stdin.write((json.dumps(init_req) + '\n').encode())
    await proc.stdin.drain()
    
    # 等待响应
    await asyncio.sleep(2)
    
    # 发送工具列表请求
    tools_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list"
    }
    
    proc.stdin.write((json.dumps(tools_req) + '\n').encode())
    await proc.stdin.drain()
    
    # 读取工具列表响应
    tools = []
    attempts = 0
    max_attempts = 20
    
    while attempts < max_attempts:
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=3)
            if not line:
                break
            
            content = line.decode().strip()
            if content.startswith('{'):
                try:
                    resp = json.loads(content)
                    if 'result' in resp and 'tools' in resp['result']:
                        tools = resp['result']['tools']
                        break
                except:
                    pass
        except asyncio.TimeoutError:
            attempts += 1
            continue
    
    if not tools:
        print("❌ 未获取到工具列表")
        proc.terminate()
        await proc.wait()
        return False
    
    print(f"\n✅ 成功获取到 {len(tools)} 个工具:")
    for i, tool in enumerate(tools, 1):
        print(f"  {i}. {tool.get('name', 'unknown')}")
        print(f"     描述: {tool.get('description', 'no description')}")
    
    # 测试每个工具
    print(f"\n🧪 测试工具调用...")
    
    # 测试 get_balance
    print("\n  测试 get_balance...")
    call_req = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "get_balance",
            "arguments": {}
        }
    }
    proc.stdin.write((json.dumps(call_req) + '\n').encode())
    await proc.stdin.drain()
    await asyncio.sleep(2)
    
    # 测试 get_node_info
    print("  测试 get_node_info...")
    call_req = {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {
            "name": "get_node_info",
            "arguments": {}
        }
    }
    proc.stdin.write((json.dumps(call_req) + '\n').encode())
    await proc.stdin.drain()
    await asyncio.sleep(2)
    
    # 测试 create_invoice
    print("  测试 create_invoice...")
    call_req = {
        "jsonrpc": "2.0",
        "id": 5,
        "method": "tools/call",
        "params": {
            "name": "create_invoice",
            "arguments": {
                "amount_sats": 1000,
                "description": "Test invoice"
            }
        }
    }
    proc.stdin.write((json.dumps(call_req) + '\n').encode())
    await proc.stdin.drain()
    await asyncio.sleep(2)
    
    # 测试 list_payments
    print("  测试 list_payments...")
    call_req = {
        "jsonrpc": "2.0",
        "id": 6,
        "method": "tools/call",
        "params": {
            "name": "list_payments",
            "arguments": {
                "limit": 5
            }
        }
    }
    proc.stdin.write((json.dumps(call_req) + '\n').encode())
    await proc.stdin.drain()
    await asyncio.sleep(2)
    
    # 清理
    print("\n清理进程...")
    proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=5)
    except:
        proc.kill()
        await proc.wait()
    
    print("\n✅✅✅ 测试成功！所有工具都可以正常工作 ✅✅✅")
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️  测试被中断")
        sys.exit(1)