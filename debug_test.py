#!/usr/bin/env python3
"""调试测试脚本"""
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
    print(f"测试模式: {env['BREEZ_TEST_MODE']}")
    
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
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
    
    # 创建读取stdout的任务
    async def read_stdout():
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            content = line.decode().strip()
            print(f"[STDOUT] {content[:200]}")
    
    # 启动读取任务
    stderr_task = asyncio.create_task(read_stderr())
    stdout_task = asyncio.create_task(read_stdout())
    
    # 等待启动
    await asyncio.sleep(3)
    
    # 检查进程状态
    if proc.returncode is not None:
        print(f"\n❌ 进程已退出，返回码: {proc.returncode}")
        return False
    
    print(f"\n✅ 进程正在运行 (PID: {proc.pid})")
    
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
    
    # 等待响应
    await asyncio.sleep(5)
    
    # 发送工具列表请求
    tools_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list"
    }
    
    try:
        proc.stdin.write((json.dumps(tools_req) + '\n').encode())
        await proc.stdin.drain()
        print("✅ 发送工具列表请求")
    except Exception as e:
        print(f"❌ 写入失败: {e}")
        return False
    
    # 等待更多响应
    await asyncio.sleep(5)
    
    # 清理
    print("\n清理进程...")
    proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=5)
        print("✅ 进程已正常退出")
    except asyncio.TimeoutError:
        print("⚠️  进程未响应，强制终止")
        proc.kill()
        await proc.wait()
    
    # 取消读取任务
    stderr_task.cancel()
    stdout_task.cancel()
    
    print("✅ 测试完成")
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️  测试被中断")
        sys.exit(1)
