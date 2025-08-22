# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox


class MetadataView:
    """元数据视图：封装元数据表格与编辑逻辑"""
    def __init__(self, parent, config):
        self.parent = parent
        self.config = config
        self.frame = None
        self.tree = None
        self.key_entry = None
        self.value_entry = None
        self._metadata_manager = None  # 延迟初始化
    
    @property
    def metadata_manager(self):
        """获取元数据管理器实例"""
        if self._metadata_manager is None:
            from src.manifest import MetadataManager
            self._metadata_manager = MetadataManager()
        return self._metadata_manager

    def build(self):
        # 主容器
        container = ttk.Frame(self.parent, padding="10")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        # 列表
        list_frame = ttk.LabelFrame(container, text="自定义元数据", padding="10")
        list_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(list_frame, columns=("key", "value"), show="headings")
        self.tree.heading("key", text="键")
        self.tree.heading("value", text="值")
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # 编辑区
        edit_frame = ttk.Frame(container, padding="10")
        edit_frame.grid(row=1, column=0, sticky=(tk.W, tk.E))
        edit_frame.columnconfigure(1, weight=1)
        ttk.Label(edit_frame, text="键:").grid(row=0, column=0, padx=(0, 5))
        self.key_entry = ttk.Entry(edit_frame)
        self.key_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))
        ttk.Label(edit_frame, text="值:").grid(row=1, column=0, padx=(0, 5), pady=(5, 0))
        self.value_entry = ttk.Entry(edit_frame)
        self.value_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(5, 0))

        # 按钮
        btn_frame = ttk.Frame(container)
        btn_frame.grid(row=2, column=0, pady=10)
        ttk.Button(btn_frame, text="添加/更新", command=self.add_or_update).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除选中", command=self.remove_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="清空条目", command=self.clear_entries).pack(side=tk.LEFT, padx=5)

        self.tree.bind('<<TreeviewSelect>>', self.on_select)

        self.frame = container
        self.load_to_tree()
        return container

    # 逻辑方法
    def load_to_tree(self):
        """加载元数据到树形视图"""
        self.tree.delete(*self.tree.get_children())
        
        # 使用MetadataManager标准化元数据
        standardized = self.metadata_manager.standardize_metadata(self.config.metadata)
        for item in standardized:
            self.tree.insert("", tk.END, values=(item['label'], item['value']))

    def add_or_update(self):
        """添加或更新元数据项"""
        key = self.key_entry.get().strip()
        value = self.value_entry.get().strip()
        
        if not key:
            messagebox.showwarning("输入错误", "元数据\"键\"不能为空。")
            return
        
        # 创建临时元数据项进行验证
        temp_metadata = self.config.metadata + [(key, value)]
        validation_result = self.metadata_manager.validate_metadata(temp_metadata)
        
        if not validation_result['valid']:
            messagebox.showwarning("验证错误", "\n".join(validation_result['errors']))
            return
        
        # 使用验证通过的标准化元数据
        self.config.metadata = self.metadata_manager.export_to_tuples(validation_result['standardized'])
        self.load_to_tree()
        self.clear_entries()

    def remove_selected(self):
        """删除选中的元数据项"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("没有选中", "请先选择要删除的元数据项。")
            return
        
        selected_key = self.tree.item(sel, "values")[0]
        
        # 使用MetadataManager移除指定标签的元数据
        self.config.metadata = self.metadata_manager.export_to_tuples(
            self.metadata_manager.remove_metadata_by_labels(
                self.config.metadata, [selected_key]
            )
        )
        self.load_to_tree()
        self.clear_entries()

    def on_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        key, value = self.tree.item(sel, "values")
        self.key_entry.delete(0, tk.END)
        self.key_entry.insert(0, key)
        self.value_entry.delete(0, tk.END)
        self.value_entry.insert(0, value)

    def clear_entries(self):
        self.key_entry.delete(0, tk.END)
        self.value_entry.delete(0, tk.END)
