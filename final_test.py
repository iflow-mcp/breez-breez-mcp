#!/usr/bin/env python3
"""最终测试脚本"""
import asyncio
import json
import subprocess
import os
import sys

async def test():
    env = os.environ.copy()
    env['BREEZ_TEST_MODE'] = 'true'
    
    # 直接运行Python模块
    cmd = [sys.executable, '-m', 'src.main']
    
    print(f"启动命令: {' '.join(cmd)}")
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
    
    print("✅ 进程正在运行")
    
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
    
    try:
        proc.stdin.write((json.dumps(init_req) + '\n').encode())
        await proc.stdin.drain()
        print("✅ 发送初始化请求")
    except Exception as e:
        print(f"❌ 写入失败: {e}")
        return False
    
    # 读取响应
    tools_found = False
    line_count = 0
    max_lines = 50
    
    while line_count < max_lines:
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=3)
            if not line:
                break
            
            content = line.decode().strip()
            line_count += 1
            
            if not content:
                continue
            
            if content.startswith('{'):
                try:
                    resp = json.loads(content)
                    print(f"📥 收到JSON: {resp.get('method', resp.get('id', 'unknown'))}")
                    
                    if 'result' in resp and 'tools' in resp['result']:
                        tools = resp['result']['tools']
                        print(f"\n✅ 成功找到 {len(tools)} 个工具:")
                        for i, t in enumerate(tools, 1):
                            print(f"  {i}. {t.get('name', 'unknown')}")
                        tools_found = True
                        break
                    
                    # 发送工具列表请求
                    if resp.get('id') == 1 or 'initialized' in str(resp.get('method', '')):
                        tools_req = {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "tools/list"
                        }
                        proc.stdin.write((json.dumps(tools_req) + '\n').encode())
                        await proc.stdin.drain()
                        print("📤 发送工具列表请求")
                except json.JSONDecodeError:
                    pass
        
        except asyncio.TimeoutError:
            print(f"⏱️  等待超时 ({line_count}/{max_lines})")
            continue
    
    # 清理
    proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=5)
    except:
        proc.kill()
        await proc.wait()
    
    if tools_found:
        print("\n✅✅✅ 测试成功！✅✅✅")
        return True
    else:
        print("\n❌ 测试失败")
        return False

if __name__ == "__main__":
    success = asyncio.run(test())
    sys.exit(0 if success else 1)