#!/usr/bin/env python3
"""
MCP协议测试脚本 - 用于测试Breez MCP服务
"""
import asyncio
import json
import subprocess
import os

async def test_mcp_server():
    """测试MCP服务器"""
    # 设置测试模式环境变量
    env = os.environ.copy()
    env['BREEZ_TEST_MODE'] = 'true'
    
    # 启动服务器进程
    proc = await asyncio.create_subprocess_exec(
        'uvx', '--from', '.', 'iflow-mcp_breez-breez-mcp',
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env,
        cwd='/app/auto-mcp-upload/data/3071'
    )
    
    # 等待服务器启动
    await asyncio.sleep(2)
    
    # 发送初始化请求
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "clientInfo": {"name": "test-client", "version": "1.0.0"}
        }
    }
    
    print("发送初始化请求...")
    proc.stdin.write((json.dumps(init_request) + '\n').encode())
    await proc.stdin.drain()
    
    # 读取响应（跳过FastMCP的调试输出）
    tools_found = False
    attempts = 0
    max_attempts = 20
    
    while attempts < max_attempts:
        line = await asyncio.wait_for(proc.stdout.readline(), timeout=10)
        if not line:
            break
        
        content = line.decode().strip()
        if not content:
            continue
        
        # 跳过非JSON行（FastMCP的调试输出）
        if not content.startswith('{'):
            attempts += 1
            continue
        
        try:
            response = json.loads(content)
            print(f"收到响应: {response.get('method', response.get('id', 'unknown'))}")
            
            if 'result' in response:
                if 'tools' in response['result']:
                    tools = response['result']['tools']
                    print(f"\n✅ 找到 {len(tools)} 个工具:")
                    for i, tool in enumerate(tools, 1):
                        print(f"  {i}. {tool.get('name', 'unknown')} - {tool.get('description', 'no description')}")
                    tools_found = True
                    break
            
            # 如果是初始化响应，发送工具列表请求
            if response.get('method') == 'notifications/initialized' or response.get('id') == 1:
                print("发送工具列表请求...")
                tools_request = {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/list"
                }
                proc.stdin.write((json.dumps(tools_request) + '\n').encode())
                await proc.stdin.drain()
        
        except json.JSONDecodeError:
            attempts += 1
            continue
    
    # 清理
    proc.terminate()
    await proc.wait()
    
    if tools_found:
        print("\n✅ 测试成功！")
        return True
    else:
        print("\n❌ 测试失败！未找到工具")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_mcp_server())
    exit(0 if success else 1)