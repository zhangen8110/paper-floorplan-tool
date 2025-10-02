def create_ascii_floorplan():
    """
    创建一个简单的ASCII字符平面图
    """
    # 定义平面图
    floorplan = [
        "┌────────────────────────────────────────────┐",
        "│                                            │",
        "│                 浴室                       │",
        "│                                            │",
        "│                                            │",
        "├───────────────────┬────────────────────────┤",
        "│                   │                        │",
        "│                   │                        │",
        "│      厨房         │         卧室           │",
        "│                   │                        │",
        "│                   │                        │",
        "│                   │                        │",
        "├───────────────────┤                        │",
        "│                   │                        │",
        "│                   │                        │",
        "│      客厅         │                        │",
        "│                   │                        │",
        "│                   │                        │",
        "└───────────────────┴────────────────────────┘"
    ]
    
    # 打印平面图
    print("\n简单房屋平面图:\n")
    for line in floorplan:
        print(line)
    
    # 保存到文件
    with open("ascii_floorplan.txt", "w", encoding="utf-8") as f:
        f.write("简单房屋平面图:\n\n")
        for line in floorplan:
            f.write(line + "\n")
    
    print("\n平面图已保存到 'ascii_floorplan.txt'")

if __name__ == "__main__":
    create_ascii_floorplan()