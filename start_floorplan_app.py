#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
户型图生成工具启动脚本
"""

import os
import sys
import subprocess

def check_dependencies():
    """检查必要的依赖项是否已安装"""
    try:
        import PyQt6
        import matplotlib
        import numpy
        return True
    except ImportError as e:
        print(f"错误: 缺少必要的依赖项 - {e}")
        print("请运行以下命令安装依赖项:")
        print("pip install PyQt6 matplotlib numpy")
        return False

def main():
    """主函数"""
    print("正在启动户型图生成工具...")
    
    # 检查依赖项
    if not check_dependencies():
        input("按回车键退出...")
        return
    
    # 检查主应用程序文件是否存在
    if not os.path.exists("floorplan_app.py"):
        print("错误: 找不到主应用程序文件 'floorplan_app.py'")
        input("按回车键退出...")
        return
    
    try:
        # 运行主应用程序
        print("正在加载应用程序...")
        subprocess.run([sys.executable, "floorplan_app.py"])
    except Exception as e:
        print(f"启动应用程序时出错: {e}")
        input("按回车键退出...")

if __name__ == "__main__":
    main()