#!/usr/bin/env python3
"""简单的MCP协议测试"""
import asyncio
import json
import subprocess
import os

async def main():
    env = os.environ.copy()
    env['BREEZ_TEST_MODE'] = 'true'
    
    # 启动进程
    proc = await asyncio.create_subprocess_exec(
        'uvx', '--from', '.', 'iflow-mcp_breez-breez-mcp',
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd='/app/auto-mcp-upload/data/3071'
    )
    
    # 等待进程启动
    await asyncio.sleep(3)
    
    # 检查进程状态
    if proc.returncode is not None:
        print(f"进程已退出，返回码: {proc.returncode}")
        stderr = await proc.stderr.read()
        print(f"STDERR: {stderr.decode()}")
        return False
    
    print("✅ 进程正在运行")
    
    # 发送初始化请求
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
    
    try:
        proc.stdin.write((json.dumps(init_req) + '\n').encode())
        await proc.stdin.drain()
    except Exception as e:
        print(f"写入失败: {e}")
        return False
    
    # 读取输出
    all_output = []
    timeout_count = 0
    max_timeouts = 30
    
    while timeout_count < max_timeouts:
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=2)
            if not line:
                break
            
            content = line.decode().strip()
            all_output.append(content)
            
            if content.startswith('{'):
                try:
                    resp = json.loads(content)
                    print(f"收到JSON: {resp.get('method', resp.get('id', 'unknown'))}")
                    
                    if 'result' in resp and 'tools' in resp['result']:
                        tools = resp['result']['tools']
                        print(f"\n✅ 找到 {len(tools)} 个工具")
                        for t in tools:
                            print(f"  - {t.get('name')}")
                        
                        proc.terminate()
                        await proc.wait()
                        return True
                    
                    # 发送工具列表请求
                    if resp.get('id') == 1 or resp.get('method') == 'notifications/initialized':
                        tools_req = {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "tools/list"
                        }
                        proc.stdin.write((json.dumps(tools_req) + '\n').encode())
                        await proc.stdin.drain()
                except:
                    pass
        except asyncio.TimeoutError:
            timeout_count += 1
            print(f"等待响应... ({timeout_count}/{max_timeouts})")
            continue
    
    # 读取所有stderr
    stderr = await proc.stderr.read()
    print(f"\n所有输出:")
    for line in all_output:
        print(f"  {line[:100]}")
    
    proc.terminate()
    await proc.wait()
    print("\n❌ 测试失败")
    return False

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)