#!/usr/bin/env python3
"""使用uvx方式测试"""
import asyncio
import json
import subprocess
import os

async def test():
    env = os.environ.copy()
    env['BREEZ_TEST_MODE'] = 'true'
    
    print("启动MCP服务器 (使用uvx)...")
    
    proc = await asyncio.create_subprocess_exec(
        'uvx', '--from', '.', 'iflow-mcp_breez-breez-mcp',
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd='/app/auto-mcp-upload/data/3071'
    )
    
    # 等待启动
    await asyncio.sleep(5)
    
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
    max_attempts = 30
    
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
                        print(f"\n✅ 成功获取到 {len(tools)} 个工具:")
                        for i, tool in enumerate(tools, 1):
                            print(f"  {i}. {tool.get('name', 'unknown')}")
                        break
                except:
                    pass
        except asyncio.TimeoutError:
            attempts += 1
            continue
    
    # 清理
    proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=5)
    except:
        proc.kill()
        await proc.wait()
    
    if tools:
        print("\n✅✅✅ UVX测试成功！✅✅✅")
        return True
    else:
        print("\n❌ UVX测试失败")
        return False

if __name__ == "__main__":
    success = asyncio.run(test())
    exit(0 if success else 1)