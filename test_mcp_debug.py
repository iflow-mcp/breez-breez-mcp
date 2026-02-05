#!/usr/bin/env python3
"""
MCP协议测试脚本 - 带调试输出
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
    
    # 创建读取stderr的任务
    async def read_stderr():
        while True:
            line = await proc.stderr.readline()
            if not line:
                break
            print(f"[STDERR] {line.decode().strip()}")
    
    # 启动stderr读取
    asyncio.create_task(read_stderr())
    
    # 等待服务器启动
    await asyncio.sleep(3)
    
    # 检查进程是否还在运行
    if proc.returncode is not None:
        print(f"❌ 进程已退出，返回码: {proc.returncode}")
        return False
    
    print("✅ 进程正在运行")
    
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
    try:
        proc.stdin.write((json.dumps(init_request) + '\n').encode())
        await proc.stdin.drain()
    except Exception as e:
        print(f"❌ 发送请求失败: {e}")
        proc.terminate()
        await proc.wait()
        return False
    
    # 读取响应
    tools_found = False
    attempts = 0
    max_attempts = 30
    
    while attempts < max_attempts:
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=5)
        except asyncio.TimeoutError:
            print("❌ 读取响应超时")
            break
        
        if not line:
            print("❌ 没有更多输出")
            break
        
        content = line.decode().strip()
        print(f"[STDOUT] {content[:100]}...")
        
        if not content:
            continue
        
        # 跳过非JSON行
        if not content.startswith('{'):
            attempts += 1
            continue
        
        try:
            response = json.loads(content)
            print(f"✅ 解析到JSON响应: {response.get('method', response.get('id', 'unknown'))}")
            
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
    try:
        await asyncio.wait_for(proc.wait(), timeout=5)
    except asyncio.TimeoutError:
        proc.kill()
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