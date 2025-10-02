import sys
import matplotlib
# 确保使用正确的后端
matplotlib.use('QtAgg')

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                            QTableWidget, QTableWidgetItem, QFileDialog, 
                            QMessageBox, QTabWidget, QGroupBox, QFormLayout)
from PyQt6.QtCore import Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np
import json
import csv

class FloorplanCanvas(FigureCanvas):
    """Matplotlib画布类，用于在PyQt6中显示户型图"""
    
    def __init__(self, parent=None, width=8, height=6, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        
        super(FloorplanCanvas, self).__init__(self.fig)
        self.setParent(parent)
        
        # 初始化空白画布
        self.clear_plot()
    
    def clear_plot(self):
        """清除画布内容"""
        self.axes.clear()
        self.axes.set_xticks([])
        self.axes.set_yticks([])
        self.axes.set_title('户型图预览')
        self.draw()
    
    def plot_floorplan(self, modules_data):
        """根据模块数据绘制户型图"""
        self.clear_plot()
        
        if not modules_data:
            return
        
        # 计算总面积以确定比例
        total_area = sum(module['area'] for module in modules_data)
        
        # 设置画布边界
        self.axes.set_xlim(0, 100)
        self.axes.set_ylim(0, 100)
        
        # 简单的矩形打包算法
        x, y = 10, 10
        max_height = 0
        row_width = 0
        
        colors = plt.cm.tab10.colors  # 使用Matplotlib的颜色循环
        
        for i, module in enumerate(modules_data):
            # 计算模块的宽度和高度（基于面积的平方根，保持一定的纵横比）
            area_ratio = module['area'] / total_area
            width = np.sqrt(area_ratio) * 80  # 80是可用宽度的百分比
            height = width * (0.8 + 0.4 * np.random.random())  # 添加一些随机性使布局更自然
            
            # 检查是否需要换行
            if x + width > 90:
                x = 10
                y += max_height + 5
                max_height = 0
                row_width = 0
            
            # 绘制模块矩形
            color_idx = i % len(colors)
            rect = plt.Rectangle((x, y), width, height, 
                                linewidth=1, 
                                edgecolor='black', 
                                facecolor=colors[color_idx],
                                alpha=0.7)
            self.axes.add_patch(rect)
            
            # 添加模块名称和面积标签
            self.axes.text(x + width/2, y + height/2, 
                          f"{module['name']}\n{module['area']}㎡", 
                          ha='center', va='center')
            
            # 更新位置
            x += width + 2
            row_width += width + 2
            max_height = max(max_height, height)
        
        self.axes.set_title('户型图预览')
        self.fig.tight_layout()
        self.draw()


class FloorplanApp(QMainWindow):
    """户型图应用程序主窗口"""
    
    def __init__(self):
        super().__init__()
        self.modules_data = []  # 存储模块数据
        self.initUI()
    
    def initUI(self):
        """初始化用户界面"""
        self.setWindowTitle('户型图生成工具')
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建中央部件和主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        # 创建左侧控制面板
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        
        # 创建标签页
        tab_widget = QTabWidget()
        
        # 数据输入标签页
        data_input_tab = QWidget()
        data_input_layout = QVBoxLayout(data_input_tab)
        
        # 模块数据输入组
        module_input_group = QGroupBox("添加模块")
        module_input_layout = QFormLayout(module_input_group)
        
        self.module_name_input = QLineEdit()
        self.module_area_input = QLineEdit()
        add_module_btn = QPushButton("添加模块")
        add_module_btn.clicked.connect(self.add_module)
        
        module_input_layout.addRow("模块名称:", self.module_name_input)
        module_input_layout.addRow("面积(㎡):", self.module_area_input)
        module_input_layout.addRow("", add_module_btn)
        
        data_input_layout.addWidget(module_input_group)
        
        # 模块数据表格
        self.modules_table = QTableWidget(0, 3)
        self.modules_table.setHorizontalHeaderLabels(["模块名称", "面积(㎡)", "操作"])
        self.modules_table.horizontalHeader().setStretchLastSection(True)
        data_input_layout.addWidget(QLabel("已添加的模块:"))
        data_input_layout.addWidget(self.modules_table)
        
        # 数据导入/导出按钮
        io_buttons_layout = QHBoxLayout()
        import_btn = QPushButton("导入数据")
        export_btn = QPushButton("导出数据")
        clear_btn = QPushButton("清除所有")
        
        import_btn.clicked.connect(self.import_data)
        export_btn.clicked.connect(self.export_data)
        clear_btn.clicked.connect(self.clear_data)
        
        io_buttons_layout.addWidget(import_btn)
        io_buttons_layout.addWidget(export_btn)
        io_buttons_layout.addWidget(clear_btn)
        data_input_layout.addLayout(io_buttons_layout)
        
        # 生成户型图按钮
        generate_btn = QPushButton("生成户型图")
        generate_btn.clicked.connect(self.generate_floorplan)
        data_input_layout.addWidget(generate_btn)
        
        # 设置标签页
        settings_tab = QWidget()
        settings_layout = QVBoxLayout(settings_tab)
        
        # 添加设置选项（可以根据需要扩展）
        settings_layout.addWidget(QLabel("户型图设置:"))
        
        # 保存设置按钮
        save_settings_btn = QPushButton("保存设置")
        settings_layout.addWidget(save_settings_btn)
        settings_layout.addStretch()
        
        # 添加标签页到标签页控件
        tab_widget.addTab(data_input_tab, "数据输入")
        tab_widget.addTab(settings_tab, "设置")
        
        control_layout.addWidget(tab_widget)
        
        # 创建右侧预览面板
        preview_panel = QWidget()
        preview_layout = QVBoxLayout(preview_panel)
        
        preview_layout.addWidget(QLabel("户型图预览:"))
        
        # 添加Matplotlib画布
        self.canvas = FloorplanCanvas(self, width=6, height=6)
        preview_layout.addWidget(self.canvas)
        
        # 添加保存图像按钮
        save_image_btn = QPushButton("保存为图片")
        save_image_btn.clicked.connect(self.save_image)
        preview_layout.addWidget(save_image_btn)
        
        # 设置左右两侧的宽度比例
        main_layout.addWidget(control_panel, 1)
        main_layout.addWidget(preview_panel, 2)
    
    def add_module(self):
        """添加新模块到数据列表和表格"""
        name = self.module_name_input.text().strip()
        area_text = self.module_area_input.text().strip()
        
        if not name or not area_text:
            QMessageBox.warning(self, "输入错误", "模块名称和面积不能为空")
            return
        
        try:
            area = float(area_text)
            if area <= 0:
                raise ValueError("面积必须大于0")
        except ValueError:
            QMessageBox.warning(self, "输入错误", "面积必须是大于0的数字")
            return
        
        # 添加到数据列表
        module = {"name": name, "area": area}
        self.modules_data.append(module)
        
        # 更新表格
        row = self.modules_table.rowCount()
        self.modules_table.insertRow(row)
        self.modules_table.setItem(row, 0, QTableWidgetItem(name))
        self.modules_table.setItem(row, 1, QTableWidgetItem(str(area)))
        
        # 添加删除按钮
        delete_btn = QPushButton("删除")
        delete_btn.clicked.connect(lambda: self.delete_module(row))
        self.modules_table.setCellWidget(row, 2, delete_btn)
        
        # 清空输入框
        self.module_name_input.clear()
        self.module_area_input.clear()
        self.module_name_input.setFocus()
        
        # 更新户型图
        self.generate_floorplan()
    
    def delete_module(self, row):
        """删除指定行的模块"""
        if 0 <= row < len(self.modules_data):
            del self.modules_data[row]
            self.modules_table.removeRow(row)
            
            # 更新删除按钮的行索引
            for i in range(row, self.modules_table.rowCount()):
                delete_btn = QPushButton("删除")
                delete_btn.clicked.connect(lambda r=i: self.delete_module(r))
                self.modules_table.setCellWidget(i, 2, delete_btn)
            
            # 更新户型图
            self.generate_floorplan()
    
    def import_data(self):
        """从文件导入模块数据"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入数据", "", "JSON文件 (*.json);;CSV文件 (*.csv);;所有文件 (*.*)"
        )
        
        if not file_path:
            return
        
        try:
            if file_path.lower().endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.modules_data = json.load(f)
            elif file_path.lower().endswith('.csv'):
                self.modules_data = []
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            module = {
                                "name": row['name'],
                                "area": float(row['area'])
                            }
                            self.modules_data.append(module)
                        except (KeyError, ValueError) as e:
                            QMessageBox.warning(self, "导入错误", f"CSV格式错误: {str(e)}")
                            return
            else:
                QMessageBox.warning(self, "导入错误", "不支持的文件格式")
                return
            
            # 更新表格
            self.update_table()
            
            # 更新户型图
            self.generate_floorplan()
            
            QMessageBox.information(self, "导入成功", f"成功导入 {len(self.modules_data)} 个模块")
        
        except Exception as e:
            QMessageBox.critical(self, "导入错误", f"导入数据时出错: {str(e)}")
    
    def export_data(self):
        """导出模块数据到文件"""
        if not self.modules_data:
            QMessageBox.warning(self, "导出错误", "没有数据可导出")
            return
        
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self, "导出数据", "", "JSON文件 (*.json);;CSV文件 (*.csv)"
        )
        
        if not file_path:
            return
        
        try:
            if selected_filter == "JSON文件 (*.json)" or file_path.lower().endswith('.json'):
                if not file_path.lower().endswith('.json'):
                    file_path += '.json'
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.modules_data, f, ensure_ascii=False, indent=2)
            elif selected_filter == "CSV文件 (*.csv)" or file_path.lower().endswith('.csv'):
                if not file_path.lower().endswith('.csv'):
                    file_path += '.csv'
                with open(file_path, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=["name", "area"])
                    writer.writeheader()
                    writer.writerows(self.modules_data)
            else:
                QMessageBox.warning(self, "导出错误", "不支持的文件格式")
                return
            
            QMessageBox.information(self, "导出成功", f"数据已成功导出到 {file_path}")
        
        except Exception as e:
            QMessageBox.critical(self, "导出错误", f"导出数据时出错: {str(e)}")
    
    def clear_data(self):
        """清除所有模块数据"""
        if not self.modules_data:
            return
        
        reply = QMessageBox.question(
            self, "确认清除", "确定要清除所有模块数据吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.modules_data = []
            self.modules_table.setRowCount(0)
            self.canvas.clear_plot()
    
    def update_table(self):
        """更新表格显示"""
        self.modules_table.setRowCount(0)
        
        for i, module in enumerate(self.modules_data):
            row = self.modules_table.rowCount()
            self.modules_table.insertRow(row)
            self.modules_table.setItem(row, 0, QTableWidgetItem(module['name']))
            self.modules_table.setItem(row, 1, QTableWidgetItem(str(module['area'])))
            
            delete_btn = QPushButton("删除")
            delete_btn.clicked.connect(lambda r=i: self.delete_module(r))
            self.modules_table.setCellWidget(row, 2, delete_btn)
    
    def generate_floorplan(self):
        """生成户型图"""
        if not self.modules_data:
            self.canvas.clear_plot()
            return
        
        self.canvas.plot_floorplan(self.modules_data)
    
    def save_image(self):
        """保存户型图为图片文件"""
        if not self.modules_data:
            QMessageBox.warning(self, "保存错误", "没有户型图可保存")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存图片", "", "PNG图片 (*.png);;JPEG图片 (*.jpg);;PDF文档 (*.pdf);;所有文件 (*.*)"
        )
        
        if not file_path:
            return
        
        try:
            self.canvas.fig.savefig(file_path, dpi=300, bbox_inches='tight')
            QMessageBox.information(self, "保存成功", f"户型图已保存到 {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "保存错误", f"保存图片时出错: {str(e)}")


def main():
    app = QApplication(sys.argv)
    window = FloorplanApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()