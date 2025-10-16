# main.py
#!/usr/bin/env python3
"""
翁法罗斯传奇十二因子 - 主入口文件
"""

import argparse
import asyncio
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_interface.app import run_web_app
from auto_handler.auto_train import main as auto_train_main
from utils.system_check import SystemChecker

def setup_argparse():
    """设置命令行参数解析"""
    parser = argparse.ArgumentParser(description="翁法罗斯传奇十二因子平台")
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # Web界面命令
    web_parser = subparsers.add_parser("web", help="启动Web界面")
    web_parser.add_argument("--host", default="0.0.0.0", help="绑定地址")
    web_parser.add_argument("--port", type=int, default=8000, help="绑定端口")
    
    # 训练命令
    train_parser = subparsers.add_parser("train", help="启动训练")
    train_parser.add_argument("--cycles", type=int, default=100, help="训练轮回数")
    train_parser.add_argument("--episodes", type=int, default=10, help="每轮回回合数")
    
    # 检查命令
    check_parser = subparsers.add_parser("check", help="系统检查")
    
    # 生成命令
    generate_parser = subparsers.add_parser("generate", help="生成代码")
    generate_parser.add_argument("--component", required=True, help="要生成的组件")
    
    return parser

async def main():
    """主函数"""
    parser = setup_argparse()
    args = parser.parse_args()
    
    # 系统检查
    checker = SystemChecker()
    if not checker.check_system():
        print("系统检查失败，请解决上述问题后重试")
        return
    
    if args.command == "web":
        print(f"启动Web界面: http://{args.host}:{args.port}")
        run_web_app(args.host, args.port)
        
    elif args.command == "train":
        print(f"开始训练 - 轮回数: {args.cycles}, 每轮回合数: {args.episodes}")
        await auto_train_main(args.cycles, args.episodes)
        
    elif args.command == "check":
        checker.full_system_check()
        
    elif args.command == "generate":
        print(f"生成组件: {args.component}")
        # 这里可以调用代码生成器
        
    else:
        parser.print_help()

if __name__ == "__main__":
    asyncio.run(main())