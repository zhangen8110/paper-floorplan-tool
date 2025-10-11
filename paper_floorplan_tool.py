
import sys
import pandas as pd
import numpy as np
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QVBoxLayout,
    QWidget,
    QFileDialog,
    QPushButton,
    QHBoxLayout,
    QLabel)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib import rcParams

# 设置中文字体
rcParams['font.sans-serif'] = ['SimHei']
rcParams['axes.unicode_minus'] = False


class FloorPlanTool(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SOC Floorplan Tool")
        self.setGeometry(100, 100, 1000, 800)
        
        # 初始化所有实例变量
        self.resize_text = None
        self.is_selected = False
        self.main_widget: QWidget = None
        self.layout: QVBoxLayout = None
        self.data = None
        self.import_btn: QPushButton = None
        self.export_btn: QPushButton = None
        self.figure: Figure = None
        self.canvas: FigureCanvas = None
        self.ax = None
        self.rectangles = []
        self.labels = []
        self.names = []
        self.selected_rect = None
        self.adjust_mode = None
        self.highlight_rect = None
        self.is_dragging = False
        self.drag_start = None
        self.original_size = None
        self.original_area = None
        self.original_pos = None
        self.adjustable = False

        # 主控件和布局
        self.main_widget = QWidget(self)
        self.setCentralWidget(self.main_widget)
        self.layout = QVBoxLayout()
        self.main_widget.setLayout(self.layout)

        # 初始化UI
        self.setup_ui()

    def setup_ui(self):
        # 控制按钮区域
        control_layout = QHBoxLayout()

        self.import_btn = QPushButton("导入数据")
        self.import_btn.clicked.connect(self.import_data)
        control_layout.addWidget(self.import_btn)

        self.export_btn = QPushButton("导出图表")
        self.export_btn.clicked.connect(self.export_plot)
        control_layout.addWidget(self.export_btn)

        # 添加走线按钮
        self.route_btn = QPushButton("走线")
        self.route_btn.clicked.connect(self.route_connection)
        control_layout.addWidget(self.route_btn)

        # 绘图区域初始化
        self.figure = Figure(figsize=(10, 8), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.init_plot()

        # 主布局
        self.layout.addLayout(control_layout)
        self.layout.addWidget(self.canvas)

    def init_plot(self):
        """初始化绘图区域"""
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)

        # 初始化矩形和标签
        self.rectangles = []
        self.labels = []
        areas = [10, 15, 20, 18]  # 添加模块D，面积18
        self.names = ['A', 'B', 'C', 'D']

        # 初始化连线字典 { (from_idx, to_idx): line_object }
        self.connection_lines = {}

        # 创建主矩形
        main_rect = plt.Rectangle((0.2, 0.2), 15, 10,
                                facecolor='lightgray', edgecolor='black')
        self.ax.add_patch(main_rect)

        # 创建子矩形
        for i, (area, name) in enumerate(zip(areas, self.names)):
            height = min(5, np.sqrt(area) * 0.8)
            width = area / height
            rect = plt.Rectangle((0.3 + i * 5, 0.3 + i * 3), width, height,
                               facecolor='skyblue', edgecolor='black')
            self.ax.add_patch(rect)
            width = round(rect.get_width(), 1)
            height = round(rect.get_height(), 1)
            label_text = f"{name}\n{area:.1f}\n{width}x{height}"
            label = self.ax.text(0.3 + i * 5 + width / 2, 0.3 + i * 3 + height / 2,
                               label_text,
                               ha='center', va='center')
            self.rectangles.append(rect)
            self.labels.append(label)

        # 创建初始连线 (A-B和C-D)
        self.create_connection(0, 1)  # A-B
        self.create_connection(2, 3)  # C-D

        # 设置交互事件
        self.selected_rect = None
        self.adjust_mode = None
        self.highlight_rect = None

        # 绑定Matplotlib事件
        self.canvas.mpl_connect('button_press_event', self.on_click)
        self.canvas.mpl_connect('motion_notify_event', self.on_motion)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('axes_enter_event', self.on_enter)
        self.canvas.mpl_connect('axes_leave_event', self.on_leave)

        self.ax.set_xlim(0, 20)
        self.ax.set_ylim(0, 15)
        self.ax.set_aspect('equal')
        self.canvas.draw()

    def on_enter(self, event):
        """设置鼠标形状"""
        if event.inaxes != self.ax:
            return

        for rect in self.rectangles:
            contains, _ = rect.contains(event)
            if contains:
                self.canvas.setCursor(Qt.CursorShape.SizeAllCursor)
                break

    def on_leave(self, event):
        """重置鼠标形状"""
        self.canvas.setCursor(Qt.CursorShape.ArrowCursor)

    def on_click(self, event):
        """处理鼠标点击选择矩形"""
        if event.inaxes != self.ax:
            if hasattr(self, 'is_selected') and self.is_selected:
                if hasattr(self, 'highlight_rect') and self.highlight_rect:
                    self.highlight_rect.remove()
                    self.highlight_rect = None
                self.is_selected = False
                self.adjust_mode = None
                self.is_dragging = False
                self.canvas.draw()
            return

        # 重置状态
        self.is_dragging = False
        self.adjust_mode = None

        for i, rect in enumerate(self.rectangles):
            contains, _ = rect.contains(event)
            if contains:
                self.selected_rect = i
                self.drag_start = (event.xdata, event.ydata)
                
                # 计算到各边的距离
                x, y = rect.get_xy()
                width, height = rect.get_width(), rect.get_height()
                x_pos, y_pos = event.xdata, event.ydata
                border_threshold = max(width, height) * 0.05
                
                left_dist = abs(x_pos - x)
                right_dist = abs(x_pos - (x + width))
                top_dist = abs(y_pos - y)
                bottom_dist = abs(y_pos - (y + height))
                min_dist = min(left_dist, right_dist, top_dist, bottom_dist)
                near_border = min_dist < border_threshold

                # 状态初始化
                self.is_dragging = False
                self.adjust_mode = None

                # 边框调整状态判断 (优先于移动状态)
                if near_border and event.button == 1:
                    self.is_selected = True
                    if min_dist == left_dist:
                        self.adjust_mode = 'left'
                    elif min_dist == right_dist:
                        self.adjust_mode = 'right'
                    elif min_dist == top_dist:
                        self.adjust_mode = 'top'
                    elif min_dist == bottom_dist:
                        self.adjust_mode = 'bottom'
                # 位置移动状态判断 (不在边框调整状态时)
                elif event.button == 1 and not near_border:
                    self.is_dragging = True
                    self.is_selected = True

                # 添加高亮效果
                if self.highlight_rect:
                    self.highlight_rect.remove()
                self.highlight_rect = plt.Rectangle(
                    (x-0.15, y-0.15), width+0.3, height+0.3,
                    linewidth=2, edgecolor='#FF8C00', facecolor='none',
                    linestyle='-', alpha=0.8
                )
                self.ax.add_patch(self.highlight_rect)

                self.original_size = (width, height)
                self.original_area = width * height
                self.original_pos = (x, y)
                self.canvas.draw()
                break

    def on_motion(self, event):
        """处理鼠标移动调整矩形"""
        if event.inaxes != self.ax:
            if self.resize_text:
                self.resize_text.remove()
                self.resize_text = None
                self.canvas.draw()
            return

        near_border = False
        for i, rect in enumerate(self.rectangles):
            contains, _ = rect.contains(event)
            if contains:
                x, y = event.xdata, event.ydata
                rect_x, rect_y = rect.get_xy()
                width, height = rect.get_width(), rect.get_height()

                left_dist = abs(x - rect_x)
                right_dist = abs(x - (rect_x + width))
                top_dist = abs(y - rect_y)
                bottom_dist = abs(y - (rect_y + height))

                border_threshold = max(width, height) * 0.05
                near_left = left_dist < border_threshold
                near_right = right_dist < border_threshold
                near_top = top_dist < border_threshold
                near_bottom = bottom_dist < border_threshold
                near_border = near_left or near_right or near_top or near_bottom

                if near_border:
                    mouse_pressed = event.button == 1

                    if self.resize_text:
                        self.resize_text.remove()

                    if self.is_selected and near_border and mouse_pressed and self.selected_rect is not None:
                        text = "resize_adjustable"
                        color = "blue"
                        self.adjustable = True
                    elif self.is_selected and near_border:
                        text = "resize"
                        color = "red"
                        self.adjustable = False
                    else:
                        text = "adjustable"
                        color = "green"
                        self.adjustable = False

                    self.resize_text = self.ax.text(
                        x, y, text,
                        ha='center', va='center',
                        color=color, fontsize=12,
                        weight='bold',
                        bbox=dict(facecolor='white', alpha=0.8, edgecolor='none')
                    )
                    self.canvas.draw()
                    break
                elif self.resize_text:
                    self.resize_text.remove()
                    self.resize_text = None
                    self.canvas.draw()

        if self.selected_rect is None:
            return

        rect = self.rectangles[self.selected_rect]
        x, y = rect.get_xy()
        width, height = rect.get_width(), rect.get_height()
        area = width * height

        # 调整size模式
        if (self.adjust_mode and self.is_selected and event.button == 1):
            # 在边框调整状态下，无论指针是否靠近边框都保持调整状态
            near_border = True
            dx = event.xdata - self.drag_start[0]
            dy = event.ydata - self.drag_start[1]

            orig_width, orig_height = self.original_size
            orig_x, orig_y = self.original_pos

            if self.adjust_mode == 'left':
                new_width = max(0.5, orig_width - dx)
                new_height = self.original_area / new_width
                rect.set_width(new_width)
                rect.set_height(new_height)
                rect.set_xy((orig_x + dx, orig_y))
                if self.highlight_rect:
                    self.highlight_rect.set_xy((orig_x + dx - 0.15, orig_y - 0.15))
                    self.highlight_rect.set_width(new_width + 0.3)
                    self.highlight_rect.set_height(new_height + 0.3)
            elif self.adjust_mode == 'right':
                new_width = max(0.5, orig_width + dx)
                new_height = self.original_area / new_width
                rect.set_width(new_width)
                rect.set_height(new_height)
                rect.set_xy((orig_x, orig_y))
                if self.highlight_rect:
                    self.highlight_rect.set_width(new_width + 0.3)
                    self.highlight_rect.set_height(new_height + 0.3)
            elif self.adjust_mode == 'top':
                new_height = max(0.5, orig_height - dy)
                new_width = self.original_area / new_height
                rect.set_height(new_height)
                rect.set_width(new_width)
                rect.set_xy((orig_x, orig_y + dy))
                if self.highlight_rect:
                    self.highlight_rect.set_xy((orig_x - 0.15, orig_y + dy - 0.15))
                    self.highlight_rect.set_width(new_width + 0.3)
                    self.highlight_rect.set_height(new_height + 0.3)
            elif self.adjust_mode == 'bottom':
                new_height = max(0.5, orig_height + dy)
                new_width = self.original_area / new_height
                rect.set_height(new_height)
                rect.set_width(new_width)
                rect.set_xy((orig_x, orig_y))
                if self.highlight_rect:
                    self.highlight_rect.set_width(new_width + 0.3)
                    self.highlight_rect.set_height(new_height + 0.3)

        # 移动模式
        elif (self.is_dragging and self.is_selected and 
              not self.adjust_mode):
            mouse_x = event.xdata
            mouse_y = event.ydata
            center_x = x + width / 2
            center_y = y + height / 2

            offset_x = (mouse_x - center_x) * 0.5
            offset_y = (mouse_y - center_y) * 0.5

            new_x = max(0.2, min(0.2 + 15 - width, x + offset_x))
            new_y = max(0.2, min(0.2 + 10 - height, y + offset_y))
            rect.set_xy((new_x, new_y))
            
            if self.highlight_rect:
                self.highlight_rect.set_xy((new_x-0.15, new_y-0.15))

        label = self.labels[self.selected_rect]
        width = round(rect.get_width(), 1)
        height = round(rect.get_height(), 1)
        area = width * height
        label.set_text(f"{self.names[self.selected_rect]}\n{area:.1f}\n{width}x{height}")
        label.set_position((rect.get_x() + rect.get_width() / 2,
                          rect.get_y() + rect.get_height() / 2))
        
        # 仅在移动或调整大小时更新连线
        if self.is_dragging or self.adjust_mode:
            for (from_idx, to_idx), line in self.connection_lines.items():
                x1, y1 = self.rectangles[from_idx].get_xy()
                w1, h1 = self.rectangles[from_idx].get_width(), self.rectangles[from_idx].get_height()
                x2, y2 = self.rectangles[to_idx].get_xy()
                w2, h2 = self.rectangles[to_idx].get_width(), self.rectangles[to_idx].get_height()
                
                line.set_data(
                    [x1 + w1/2, x2 + w2/2],
                    [y1 + h1/2, y2 + h2/2]
                )
                print(f"已更新{self.names[from_idx]}-{self.names[to_idx]}连线")
        
        self.canvas.draw()

    def on_release(self, event):
        """处理鼠标释放"""
        self.is_dragging = False
        if self.selected_rect is not None:
            rect = self.rectangles[self.selected_rect]
            area = rect.get_width() * rect.get_height()

            if hasattr(self, 'adjust_mode') and self.adjust_mode:
                if self.adjust_mode == 'height':
                    new_height = rect.get_height()
                    new_width = area / new_height
                    rect.set_width(new_width)
                elif self.adjust_mode == 'width':
                    new_width = rect.get_width()
                    new_height = area / new_width
                    rect.set_height(new_height)

            label = self.labels[self.selected_rect]
            width = round(rect.get_width(), 1)
            height = round(rect.get_height(), 1)
            area = width * height
            label.set_text(f"{self.names[self.selected_rect]}\n{area:.1f}\n{width}x{height}")
            label.set_position((rect.get_x() + rect.get_width() / 2,
                              rect.get_y() + rect.get_height() / 2))

        # 仅在左键放开时退出边框调整状态
        if hasattr(self, 'adjust_mode') and self.adjust_mode:
            self.adjust_mode = None

        if hasattr(self, 'original_size'):
            del self.original_size
            del self.original_pos
            del self.drag_start
        self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        self.canvas.draw()

    def import_data(self):
        try:
            file_paths, _ = QFileDialog.getOpenFileNames(
                self, "选择数据文件", "", "CSV Files (*.csv)"
            )
            if file_paths:
                print(f"已选择文件: {file_paths}")
                self.update_plot()
        except Exception as e:
            print(f"导入错误: {str(e)}")
            import traceback
            traceback.print_exc()

    def update_plot(self):
        """更新绘图区域"""
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.text(0.5, 0.5, "数据加载成功\n正在生成布局...",
                ha='center', va='center', fontsize=12)
        ax.set_axis_off()
        self.canvas.draw()

    def route_connection(self):
        """自动布线功能，支持A-B和C-D连线"""
        if not hasattr(self, 'connection_lines') or not self.connection_lines:
            print("没有需要走线的连接")
            return

        # 初始化grid_status
        self.grid_status = [[0]*20 for _ in range(15)]
        
        # 预计算格子状态
        self.calculate_grid_status()

        # 移除所有连线
        for (from_idx, to_idx), line in self.connection_lines.items():
            line.remove()
            print(f"已移除{self.names[from_idx]}-{self.names[to_idx]}连线")
        self.connection_lines.clear()

        # 为每组连接计算路径
        colors = ['red', 'blue']  # 不同颜色区分不同路径
        
        # 初始化路径和格子绘制
        if hasattr(self, 'path_patches'):
            for patch in self.path_patches:
                patch.remove()
        self.path_patches = []
        
        # 绘制格子线
        self.draw_grid_lines()

        # 处理A-B和C-D连线
        connections = [(0, 1), (2, 3)]  # A-B和C-D连线
        for idx, (from_idx, to_idx) in enumerate(connections):
            if from_idx >= len(self.rectangles) or to_idx >= len(self.rectangles):
                print(f"跳过无效连接: {self.names[from_idx]}-{self.names[to_idx]}")
                continue
                
            print(f"处理 {self.names[from_idx]}-{self.names[to_idx]} 连线:")
            
            # 获取模块位置信息
            rect_from = self.rectangles[from_idx]
            rect_to = self.rectangles[to_idx]
            x1, y1 = rect_from.get_xy()
            w1, h1 = rect_from.get_width(), rect_from.get_height()
            x2, y2 = rect_to.get_xy()
            w2, h2 = rect_to.get_width(), rect_to.get_height()

            # 寻找边界点
            start_points = self.find_boundary_points(x1, y1, w1, h1)
            end_points = self.find_boundary_points(x2, y2, w2, h2)

            if not start_points or not end_points:
                print(f"警告：找不到{self.names[from_idx]}-{self.names[to_idx]}的有效边界点")
                continue

            # 选择最近的起点和终点
            start_row, start_col = start_points[0]
            end_row, end_col = end_points[0]
            min_dist = float('inf')
            for s in start_points:
                for e in end_points:
                    dist = abs(s[0]-e[0]) + abs(s[1]-e[1])
                    if dist < min_dist:
                        min_dist = dist
                        start_row, start_col = s
                        end_row, end_col = e

            print(f"起点坐标: ({start_row}, {start_col}), 状态: {self.grid_status[start_row][start_col]}")
            print(f"终点坐标: ({end_row}, {end_col}), 状态: {self.grid_status[end_row][end_col]}")

            # BFS寻路
            path = self.find_path(start_row, start_col, end_row, end_col)
            
            if path:
                # 绘制路径
                for r, c in reversed(path):
                    rect = plt.Rectangle((c, r), 1, 1, 
                                       facecolor=colors[idx % len(colors)], 
                                       alpha=0.5)
                    self.ax.add_patch(rect)
                    self.path_patches.append(rect)
            else:
                print(f"{self.names[from_idx]}-{self.names[to_idx]}连线寻路失败")

        # 重新创建连线
        self.create_connection(0, 1)  # A-B
        self.create_connection(2, 3)  # C-D

        self.canvas.draw()

    def draw_grid(self):
        """绘制格子并计算覆盖状态(仅top区域)"""
        # 清除旧格子
        if hasattr(self, 'grid_lines'):
            for line in self.grid_lines:
                line.remove()
        if hasattr(self, 'grid_texts'):
            for text in self.grid_texts:
                text.remove()

        # 定义top区域范围 (仅在此区域显示格子)
        top_xmin, top_xmax = 0, 20
        top_ymin, top_ymax = 0, 15
        grid_size = 1  # 格子大小1x1

        # 计算行列数 (确保边界完全重合)
        cols = int(top_xmax - top_xmin)  # 20列
        rows = int(top_ymax - top_ymin)  # 15行

        # 绘制格子线 (仅top区域)
        self.grid_lines = []
        # 水平线 (仅top区域)
        for y in [top_ymin + i for i in range(rows + 1)]:
            line = self.ax.axhline(y=y, xmin=top_xmin/top_xmax, xmax=1,
                                 color='gray', linestyle='--', alpha=0.5)
            self.grid_lines.append(line)
        # 垂直线 (仅top区域)
        for x in [top_xmin + i for i in range(cols + 1)]:
            line = self.ax.axvline(x=x, ymin=top_ymin/top_ymax, ymax=1,
                                 color='gray', linestyle='--', alpha=0.5)
            self.grid_lines.append(line)



        # 计算格子状态并显示 (仅top区域)
        self.grid_texts = []
        for i in range(rows):  # 行
            for j in range(cols):  # 列
                x1 = top_xmin + j * grid_size
                x2 = x1 + grid_size
                y1 = top_ymin + i * grid_size
                y2 = y1 + grid_size
                
                # 检查格子与所有矩形的重叠情况
                status = 0  # 默认无覆盖
                for rect in self.rectangles:
                    rx, ry = rect.get_xy()
                    rw, rh = rect.get_width(), rect.get_height()
                    
                    # 计算重叠区域
                    overlap_x1 = max(x1, rx)
                    overlap_x2 = min(x2, rx + rw)
                    overlap_y1 = max(y1, ry)
                    overlap_y2 = min(y2, ry + rh)
                    
                    if overlap_x1 < overlap_x2 and overlap_y1 < overlap_y2:
                        # 有重叠
                        overlap_area = (overlap_x2 - overlap_x1) * (overlap_y2 - overlap_y1)
                        grid_area = grid_size * grid_size
                        
                        if overlap_area >= grid_area * 0.95:  # 完全覆盖
                            status = 2
                            break
                        else:  # 部分覆盖
                            status = 1
                
                # 在格子中心显示状态
                x_center = x1 + grid_size/2
                y_center = y1 + grid_size/2
                
                # 检查是否是模块边界格子
                is_module_boundary = False
                for rect in self.rectangles:
                    rx, ry = rect.get_xy()
                    rw, rh = rect.get_width(), rect.get_height()
                    
                    # 更精确的边界检测
                    if ((abs(x1 - rx) < 0.6 or abs(x2 - (rx + rw)) < 0.6) and 
                        (ry <= y_center <= ry + rh)) or \
                       ((abs(y1 - ry) < 0.6 or abs(y2 - (ry + rh)) < 0.6) and 
                        (rx <= x_center <= rx + rw)):
                        is_module_boundary = True
                        break
                
                # 使用更明显的蓝色
                color = '#1E90FF' if is_module_boundary else 'gray'
                text = self.ax.text(x_center, y_center, str(status),
                                  ha='center', va='center',
                                  fontsize=8, color=color, weight='bold')
                self.grid_texts.append(text)

    def create_connection(self, from_idx, to_idx):
        """创建模块间的连线"""
        x1, y1 = self.rectangles[from_idx].get_xy()
        w1, h1 = self.rectangles[from_idx].get_width(), self.rectangles[from_idx].get_height()
        x2, y2 = self.rectangles[to_idx].get_xy()
        w2, h2 = self.rectangles[to_idx].get_width(), self.rectangles[to_idx].get_height()
        
        line, = self.ax.plot(
            [x1 + w1/2, x2 + w2/2],
            [y1 + h1/2, y2 + h2/2],
            color='gray', linewidth=1, alpha=0.7
        )
        self.connection_lines[(from_idx, to_idx)] = line
        print(f"已创建{self.names[from_idx]}-{self.names[to_idx]}连线")
        return line

    def calculate_grid_status(self):
        """计算格子状态"""
        for i in range(15):  # 行
            for j in range(20):  # 列
                x1, y1 = j, i
                x2, y2 = j+1, i+1
                
                # 检查格子与所有矩形的重叠情况
                total_overlap_area = 0
                grid_area = 1  # 格子大小1x1
                
                for rect in self.rectangles:
                    rx, ry = rect.get_xy()
                    rw, rh = rect.get_width(), rect.get_height()
                    
                    # 计算重叠区域
                    overlap_x1 = max(x1, rx)
                    overlap_x2 = min(x2, rx + rw)
                    overlap_y1 = max(y1, ry)
                    overlap_y2 = min(y2, ry + rh)
                    
                    if overlap_x1 < overlap_x2 and overlap_y1 < overlap_y2:
                        total_overlap_area += (overlap_x2 - overlap_x1) * (overlap_y2 - overlap_y1)
                
                # 判断格子状态
                if total_overlap_area >= grid_area * 0.95:  # 完全覆盖
                    self.grid_status[i][j] = 2
                elif total_overlap_area > 0:  # 部分覆盖
                    self.grid_status[i][j] = 1
                else:  # 无覆盖
                    self.grid_status[i][j] = 0

    def find_boundary_points(self, x, y, w, h):
        """寻找模块边界上可用的点"""
        points = []
        # 上边界
        for j in range(int(x), int(x + w) + 1):
            i = int(y + h)
            if 0 <= i < 15 and 0 <= j < 20 and self.grid_status[i][j] != 2:
                points.append((i, j))
        # 下边界
        for j in range(int(x), int(x + w) + 1):
            i = int(y)
            if 0 <= i < 15 and 0 <= j < 20 and self.grid_status[i][j] != 2:
                points.append((i, j))
        # 左边界
        for i in range(int(y), int(y + h) + 1):
            j = int(x)
            if 0 <= i < 15 and 0 <= j < 20 and self.grid_status[i][j] != 2:
                points.append((i, j))
        # 右边界
        for i in range(int(y), int(y + h) + 1):
            j = int(x + w)
            if 0 <= i < 15 and 0 <= j < 20 and self.grid_status[i][j] != 2:
                points.append((i, j))
        return points

    def find_path(self, start_row, start_col, end_row, end_col):
        """BFS寻路算法"""
        from collections import deque
        rows, cols = 15, 20
        visited = [[False]*cols for _ in range(rows)]
        parent = [[None]*cols for _ in range(rows)]
        directions = [(0,1),(1,0),(0,-1),(-1,0)]  # 上下左右
        
        queue = deque([(start_row, start_col)])
        visited[start_row][start_col] = True
        found = False

        while queue and not found:
            r, c = queue.popleft()
            
            for dr, dc in directions:
                nr, nc = r + dr, c + dc
                if (0 <= nr < rows and 0 <= nc < cols and 
                    not visited[nr][nc] and self.grid_status[nr][nc] != 2):
                    visited[nr][nc] = True
                    parent[nr][nc] = (r, c)
                    if nr == end_row and nc == end_col:
                        found = True
                        break
                    queue.append((nr, nc))

        if found:
            path = []
            r, c = end_row, end_col
            while (r, c) != (start_row, start_col):
                path.append((r, c))
                r, c = parent[r][c]
            path.append((start_row, start_col))
            print(f"寻路成功! 路径点: {path}")
            return path
        else:
            print("寻路失败! 可能原因:")
            print(f"- 起点状态: {self.grid_status[start_row][start_col]}")
            print(f"- 终点状态: {self.grid_status[end_row][end_col]}")
            return None

    def draw_grid_lines(self):
        """绘制格子线"""
        if hasattr(self, 'grid_lines'):
            for line in self.grid_lines:
                line.remove()
        self.grid_lines = []
        
        # 水平线
        for y in range(16):
            line = self.ax.axhline(y=y, xmin=0, xmax=20, 
                                 color='gray', linestyle='--', alpha=0.5)
            self.grid_lines.append(line)
        # 垂直线
        for x in range(21):
            line = self.ax.axvline(x=x, ymin=0, ymax=15, 
                                 color='gray', linestyle='--', alpha=0.5)
            self.grid_lines.append(line)

    def export_plot(self):
        """导出图表"""
        options = QFileDialog.Option()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存图表", "", "PNG Image (*.png)", options=options
        )
        if file_path:
            self.figure.savefig(file_path)
            print(f"图表已保存到: {file_path}")


if __name__ == "__main__":
    try:
        print("正在启动应用程序...")
        app = QApplication(sys.argv)
        window = FloorPlanTool()
        window.show()
        print("应用程序已启动")
        sys.exit(app.exec())
    except Exception as e:
        print(f"启动失败: {str(e)}")
        import traceback
        traceback.print_exc()