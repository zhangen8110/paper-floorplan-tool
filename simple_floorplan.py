import matplotlib.pyplot as plt
import matplotlib.patches as patches

def create_simple_floorplan():
    # 创建图形和坐标轴
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # 设置坐标轴范围
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 80)
    
    # 绘制外墙
    outer_wall = patches.Rectangle((10, 10), 80, 60, linewidth=2, edgecolor='black', facecolor='none')
    ax.add_patch(outer_wall)
    
    # 绘制内墙
    # 水平内墙
    ax.plot([10, 90], [40, 40], 'k-', linewidth=2)
    # 垂直内墙
    ax.plot([50, 50], [10, 40], 'k-', linewidth=2)
    ax.plot([50, 50], [40, 70], 'k-', linewidth=2)
    
    # 绘制门
    # 前门
    ax.plot([50, 60], [10, 10], 'r-', linewidth=3)
    # 卧室门
    ax.plot([50, 50], [30, 35], 'r-', linewidth=3)
    # 厨房门
    ax.plot([40, 45], [40, 40], 'r-', linewidth=3)
    # 浴室门
    ax.plot([70, 75], [40, 40], 'r-', linewidth=3)
    
    # 添加房间标签
    ax.text(30, 25, '客厅', fontsize=12)
    ax.text(70, 25, '卧室', fontsize=12)
    ax.text(30, 55, '厨房', fontsize=12)
    ax.text(70, 55, '浴室', fontsize=12)
    
    # 添加标题
    ax.set_title('简单房屋平面图', fontsize=16)
    
    # 隐藏坐标轴
    ax.set_xticks([])
    ax.set_yticks([])
    
    # 保存图像
    plt.savefig('floorplan.png')
    
    # 不显示图像，只保存
    # plt.show()
    
    print("平面图已生成并保存为 'floorplan.png'")

if __name__ == "__main__":
    create_simple_floorplan()