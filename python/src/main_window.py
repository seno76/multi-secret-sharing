"""
Главное окно приложения Multi-Secret Sharing.
Современный UI на tkinter с темной темой.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import shutil
import tempfile
from datetime import datetime
from typing import List, Optional
import threading

from .multi_secret_sharing_core import MultiSecretSharingCore


class ModernStyle:
    """Определение стилей для современного UI."""
    
    # Цветовая палитра - светлая тема
    BG_LIGHT = "#ffffff"
    BG_MEDIUM = "#f5f5f5"
    BG_DARK = "#e8e8e8"
    
    ACCENT_PRIMARY = "#0078d4"
    ACCENT_SUCCESS = "#107c10"
    ACCENT_WARNING = "#f7630c"
    ACCENT_ERROR = "#d13438"
    
    TEXT_PRIMARY = "#000000"
    TEXT_SECONDARY = "#323130"
    TEXT_MUTED = "#605e5c"
    
    BORDER = "#d1d1d1"
    
    # Шрифты
    FONT_FAMILY = "Segoe UI"
    FONT_SIZE = 10
    FONT_SIZE_HEADER = 12
    FONT_SIZE_TITLE = 14
    
    @classmethod
    def apply_styles(cls, root: tk.Tk):
        """Применить стили к приложению."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Основной фон
        style.configure(".", 
                       background=cls.BG_LIGHT,
                       foreground=cls.TEXT_PRIMARY,
                       font=(cls.FONT_FAMILY, cls.FONT_SIZE))
        
        # Кнопки
        style.configure("TButton",
                       background=cls.ACCENT_PRIMARY,
                       foreground="#ffffff",
                       padding=(15, 8),
                       font=(cls.FONT_FAMILY, cls.FONT_SIZE, "bold"))
        
        style.map("TButton",
                 background=[("active", "#005a9e"), ("pressed", "#004578")],
                 foreground=[("active", "#ffffff")])
        
        # Accent кнопка
        style.configure("Accent.TButton",
                       background=cls.ACCENT_PRIMARY,
                       foreground="#ffffff")
        
        # Success кнопка
        style.configure("Success.TButton",
                       background=cls.ACCENT_SUCCESS,
                       foreground="#ffffff")
        
        # Warning кнопка
        style.configure("Warning.TButton",
                       background=cls.ACCENT_WARNING,
                       foreground="#ffffff")
        
        # Фреймы
        style.configure("TFrame", background=cls.BG_LIGHT)
        style.configure("Card.TFrame", background=cls.BG_MEDIUM)
        
        # Метки
        style.configure("TLabel",
                       background=cls.BG_LIGHT,
                       foreground=cls.TEXT_PRIMARY,
                       font=(cls.FONT_FAMILY, cls.FONT_SIZE))
        
        style.configure("Header.TLabel",
                       font=(cls.FONT_FAMILY, cls.FONT_SIZE_HEADER, "bold"),
                       foreground=cls.ACCENT_PRIMARY)
        
        style.configure("Title.TLabel",
                       font=(cls.FONT_FAMILY, cls.FONT_SIZE_TITLE, "bold"),
                       foreground=cls.TEXT_PRIMARY)
        
        style.configure("Muted.TLabel",
                       foreground=cls.TEXT_MUTED)
        
        # LabelFrame
        style.configure("TLabelframe",
                       background=cls.BG_LIGHT,
                       foreground=cls.TEXT_PRIMARY,
                       borderwidth=1,
                       relief="solid")
        style.configure("TLabelframe.Label",
                       background=cls.BG_LIGHT,
                       foreground=cls.ACCENT_PRIMARY,
                       font=(cls.FONT_FAMILY, cls.FONT_SIZE_HEADER, "bold"))
        
        # Entry
        style.configure("TEntry",
                       fieldbackground="#ffffff",
                       foreground=cls.TEXT_PRIMARY,
                       insertcolor=cls.TEXT_PRIMARY,
                       bordercolor=cls.BORDER,
                       padding=8)
        
        # Spinbox
        style.configure("TSpinbox",
                       fieldbackground="#ffffff",
                       foreground=cls.TEXT_PRIMARY,
                       arrowcolor=cls.TEXT_PRIMARY,
                       bordercolor=cls.BORDER,
                       padding=5)
        
        # Separator
        style.configure("TSeparator", background=cls.BORDER)
        
        return style


class MainWindow:
    """Главное окно приложения."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Multi-Secret Sharing - Схема разделения мультисекретов")
        self.root.geometry("1100x700")
        self.root.minsize(900, 500)
        self.root.configure(bg=ModernStyle.BG_LIGHT)
        
        # Применяем стили
        ModernStyle.apply_styles(self.root)
        
        # Ядро
        self._core = MultiSecretSharingCore()
        self._core.set_log_callback(self._append_log)
        
        # Переменные
        self._selected_files: List[str] = []
        self._recovery_files: List[str] = []  # Файлы для восстановления секрета
        
        # Создаём интерфейс
        self._create_ui()
        
        # Проверка предыдущего сеанса при запуске
        self.root.after(100, self._check_previous_session)
    
    def _create_ui(self):
        """Создание пользовательского интерфейса."""
        # Главный контейнер с отступами
        main_container = ttk.Frame(self.root, padding=15)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Заголовок
        header_frame = ttk.Frame(main_container)
        header_frame.pack(fill=tk.X, pady=(0, 15))
        
        title_label = ttk.Label(
            header_frame, 
            text="🔐 Multi-Secret Sharing",
            style="Title.TLabel"
        )
        title_label.pack(side=tk.LEFT)
        
        subtitle_label = ttk.Label(
            header_frame,
            text="Схема разделения мультисекретов на основе полиномов Лагранжа",
            style="Muted.TLabel"
        )
        subtitle_label.pack(side=tk.LEFT, padx=(15, 0))
        
        # Горизонтальный разделитель
        ttk.Separator(main_container, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 15))
        
        # Основной контент - две колонки
        content_frame = ttk.Frame(main_container)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Левая панель (фиксированная ширина)
        self._create_left_panel(content_frame)
        
        # Правая панель (растягивается)
        self._create_right_panel(content_frame)
    
    def _create_left_panel(self, parent):
        """Создание левой панели с управлением и прокруткой."""
        # Контейнер для левой панели
        left_container = ttk.Frame(parent, width=380)
        left_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 15))
        left_container.pack_propagate(False)
        
        # Canvas для прокрутки
        canvas = tk.Canvas(
            left_container, 
            bg=ModernStyle.BG_LIGHT,
            highlightthickness=0,
            width=365
        )
        scrollbar = ttk.Scrollbar(left_container, orient=tk.VERTICAL, command=canvas.yview)
        
        # Внутренний фрейм
        left_frame = ttk.Frame(canvas)
        
        # Настройка прокрутки
        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        def on_canvas_configure(event):
            canvas.itemconfig(frame_window, width=event.width)
        
        left_frame.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)
        
        frame_window = canvas.create_window((0, 0), window=left_frame, anchor=tk.NW)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Прокрутка колёсиком мыши
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        # Размещение
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # === Блок параметров схемы ===
        params_frame = ttk.LabelFrame(left_frame, text=" ПАРАМЕТРЫ СХЕМЫ ", padding=12)
        params_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Количество долей (n)
        row1 = ttk.Frame(params_frame)
        row1.pack(fill=tk.X, pady=5)
        
        ttk.Label(row1, text="Количество долей (n):").pack(side=tk.LEFT)
        self._n_var = tk.StringVar(value="5")
        self._n_spinbox = ttk.Spinbox(
            row1, from_=2, to=100, width=8,
            textvariable=self._n_var
        )
        self._n_spinbox.pack(side=tk.RIGHT)
        
        # Порог (t)
        row2 = ttk.Frame(params_frame)
        row2.pack(fill=tk.X, pady=5)
        
        ttk.Label(row2, text="Порог (t):").pack(side=tk.LEFT)
        self._t_var = tk.StringVar(value="3")
        self._t_spinbox = ttk.Spinbox(
            row2, from_=2, to=100, width=8,
            textvariable=self._t_var
        )
        self._t_spinbox.pack(side=tk.RIGHT)
        
        # Количество секретов
        row3 = ttk.Frame(params_frame)
        row3.pack(fill=tk.X, pady=5)
        
        ttk.Label(row3, text="Секреты загружено:").pack(side=tk.LEFT)
        self._secrets_count_label = ttk.Label(row3, text="0", style="Header.TLabel")
        self._secrets_count_label.pack(side=tk.RIGHT)
        
        ttk.Separator(params_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        # Файлы секретов
        ttk.Label(params_frame, text="Файлы секретов:").pack(anchor=tk.W)
        
        files_frame = ttk.Frame(params_frame)
        files_frame.pack(fill=tk.X, pady=5)
        
        self._files_entry = ttk.Entry(files_frame, state='readonly')
        self._files_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        browse_btn = ttk.Button(
            files_frame, text="📁 Обзор", width=10,
            command=self._browse_secrets
        )
        browse_btn.pack(side=tk.RIGHT)
        
        # Кнопка загрузки
        load_btn = ttk.Button(
            params_frame, text="📥 ЗАГРУЗИТЬ СЕКРЕТЫ",
            style="Accent.TButton",
            command=self._load_secrets
        )
        load_btn.pack(fill=tk.X, pady=(10, 0))
        
        # === Блок ГЕНЕРАЦИЯ ДОЛЕЙ ===
        ops_frame = ttk.LabelFrame(left_frame, text=" ГЕНЕРАЦИЯ ДОЛЕЙ ", padding=10)
        ops_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(
            ops_frame,
            text="Шаг 1: Сгенерировать доли для всех участников",
            style="Muted.TLabel"
        ).pack(anchor=tk.W, pady=(0, 8))
        
        # Генерация долей
        gen_btn = ttk.Button(
            ops_frame, text="⚡ СГЕНЕРИРОВАТЬ ДОЛИ",
            style="Success.TButton",
            command=self._generate_shares
        )
        gen_btn.pack(fill=tk.X)
        
        # === Блок ВОССТАНОВЛЕНИЕ СЕКРЕТА ===
        recovery_frame = ttk.LabelFrame(left_frame, text=" ВОССТАНОВЛЕНИЕ СЕКРЕТА ", padding=10)
        recovery_frame.pack(fill=tk.X, pady=(0, 8))
        
        # Восстановление индивидуальной доли
        ttk.Label(
            recovery_frame, 
            text="Восстановление индивидуальной доли",
            style="Header.TLabel"
        ).pack(anchor=tk.W, pady=(0, 5))
        
        ttk.Label(
            recovery_frame, 
            text="Восстановить долю (α, z) для указанного секрета:",
            style="Muted.TLabel"
        ).pack(anchor=tk.W, pady=(0, 5))
        
        # Номер секрета для восстановления доли
        row_rec1 = ttk.Frame(recovery_frame)
        row_rec1.pack(fill=tk.X, pady=3)
        
        ttk.Label(row_rec1, text="Секрет №:").pack(side=tk.LEFT)
        self._secret_idx_var = tk.StringVar(value="1")
        self._secret_idx_spinbox = ttk.Spinbox(
            row_rec1, from_=1, to=100, width=8,
            textvariable=self._secret_idx_var
        )
        self._secret_idx_spinbox.pack(side=tk.RIGHT)
        
        # Номер участника для восстановления доли
        row_rec2 = ttk.Frame(recovery_frame)
        row_rec2.pack(fill=tk.X, pady=3)
        
        ttk.Label(row_rec2, text="Участник №:").pack(side=tk.LEFT)
        self._participant_idx_var = tk.StringVar(value="1")
        self._participant_idx_spinbox = ttk.Spinbox(
            row_rec2, from_=1, to=100, width=8,
            textvariable=self._participant_idx_var
        )
        self._participant_idx_spinbox.pack(side=tk.RIGHT)
        
        # Кнопка создания индивидуальной доли
        create_individual_btn = ttk.Button(
            recovery_frame, text="📤 ВОССТАНОВИТЬ ДОЛЮ",
            style="Accent.TButton",
            command=self._create_individual_share
        )
        create_individual_btn.pack(fill=tk.X, pady=(8, 0))
        
        # Разделитель
        ttk.Separator(recovery_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=12)
        
        # Восстановление выбранного секрета
        ttk.Label(
            recovery_frame, 
            text="Восстановление выбранного секрета",
            style="Header.TLabel"
        ).pack(anchor=tk.W, pady=(0, 5))
        
        ttk.Label(
            recovery_frame, 
            text="Собрать файлы долей и восстановить секрет:",
            style="Muted.TLabel"
        ).pack(anchor=tk.W, pady=(0, 5))
        
        # Номер секрета для восстановления
        row_rec3 = ttk.Frame(recovery_frame)
        row_rec3.pack(fill=tk.X, pady=3)
        
        ttk.Label(row_rec3, text="Секрет №:").pack(side=tk.LEFT)
        self._recovery_secret_idx_var = tk.StringVar(value="1")
        self._recovery_secret_idx_spinbox = ttk.Spinbox(
            row_rec3, from_=1, to=100, width=8,
            textvariable=self._recovery_secret_idx_var
        )
        self._recovery_secret_idx_spinbox.pack(side=tk.RIGHT)
        
        # Список загруженных файлов
        self._recovery_files_listbox = tk.Listbox(
            recovery_frame,
            height=4,
            bg="#ffffff",
            fg=ModernStyle.TEXT_PRIMARY,
            selectbackground=ModernStyle.ACCENT_PRIMARY,
            selectforeground="#ffffff",
            relief=tk.SOLID,
            borderwidth=1,
            font=(ModernStyle.FONT_FAMILY, 9)
        )
        self._recovery_files_listbox.pack(fill=tk.X, pady=3)
        
        # Кнопки для работы с файлами - первая строка
        files_btn_frame1 = ttk.Frame(recovery_frame)
        files_btn_frame1.pack(fill=tk.X, pady=(3, 2))
        
        add_file_btn = ttk.Button(
            files_btn_frame1, text="➕ Добавить",
            command=self._add_recovery_file
        )
        add_file_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        
        remove_file_btn = ttk.Button(
            files_btn_frame1, text="➖ Удалить",
            command=self._remove_recovery_file
        )
        remove_file_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 2))
        
        clear_files_btn = ttk.Button(
            files_btn_frame1, text="🗑 Очистить",
            command=self._clear_recovery_files
        )
        clear_files_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0))
        
        # Кнопка автосбора из папки shares - вторая строка
        files_btn_frame2 = ttk.Frame(recovery_frame)
        files_btn_frame2.pack(fill=tk.X, pady=(2, 3))
        
        auto_collect_btn = ttk.Button(
            files_btn_frame2, text="📂 АВТОСБОР ДОЛЕЙ ИЗ ПАПКИ SHARES",
            command=self._auto_collect_shares,
            style="Accent.TButton"
        )
        auto_collect_btn.pack(fill=tk.X)
        
        # Кнопка восстановления
        recover_btn = ttk.Button(
            recovery_frame, text="🔓 ВОССТАНОВИТЬ СЕКРЕТ",
            style="Warning.TButton",
            command=self._recover_secret
        )
        recover_btn.pack(fill=tk.X, pady=(10, 0))
    
    def _create_right_panel(self, parent):
        """Создание правой панели с данными и логами."""
        right_frame = ttk.Frame(parent)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # === Верхний блок: просмотр данных (3/4 высоты) ===
        data_frame = ttk.LabelFrame(right_frame, text=" ПРОСМОТР ДАННЫХ СХЕМЫ ", padding=10)
        data_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Текстовое поле для данных
        self._data_text = tk.Text(
            data_frame,
            wrap=tk.WORD,
            font=(ModernStyle.FONT_FAMILY, 10),
            bg="#ffffff",
            fg=ModernStyle.TEXT_PRIMARY,
            insertbackground=ModernStyle.TEXT_PRIMARY,
            selectbackground=ModernStyle.ACCENT_PRIMARY,
            selectforeground="#ffffff",
            relief=tk.SOLID,
            borderwidth=1,
            padx=10,
            pady=10
        )
        self._data_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Скроллбар для данных
        data_scroll = ttk.Scrollbar(data_frame, command=self._data_text.yview)
        data_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._data_text.configure(yscrollcommand=data_scroll.set)
        
        # === Нижний блок: логи (1/4 высоты) ===
        log_frame = ttk.LabelFrame(right_frame, text=" ЛОГИ СИСТЕМЫ ", padding=10)
        log_frame.pack(fill=tk.X, ipady=60)
        
        # Текстовое поле для логов
        self._log_text = tk.Text(
            log_frame,
            wrap=tk.WORD,
            font=(ModernStyle.FONT_FAMILY, 9),
            bg="#ffffff",
            fg=ModernStyle.TEXT_SECONDARY,
            insertbackground=ModernStyle.TEXT_PRIMARY,
            selectbackground=ModernStyle.ACCENT_PRIMARY,
            selectforeground="#ffffff",
            relief=tk.SOLID,
            borderwidth=1,
            height=8,
            padx=10,
            pady=10
        )
        self._log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Настройка тегов для цветного вывода
        self._log_text.tag_config("timestamp", foreground=ModernStyle.TEXT_MUTED)
        self._log_text.tag_config("info", foreground=ModernStyle.ACCENT_PRIMARY)
        self._log_text.tag_config("success", foreground=ModernStyle.ACCENT_SUCCESS)
        self._log_text.tag_config("warning", foreground=ModernStyle.ACCENT_WARNING)
        self._log_text.tag_config("error", foreground=ModernStyle.ACCENT_ERROR)
        
        # Скроллбар для логов
        log_scroll = ttk.Scrollbar(log_frame, command=self._log_text.yview)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._log_text.configure(yscrollcommand=log_scroll.set)
    
    # ========== Обработчики событий ==========
    
    def _check_previous_session(self):
        """Проверка предыдущего сеанса при запуске."""
        try:
            if os.path.exists("state"):
                result = messagebox.askyesno(
                    "Выбор сеанса",
                    "Обнаружены файлы предыдущего сеанса.\n\n"
                    "Хотите попробовать продолжить его?\n\n"
                    "Да — загрузить сохранённое состояние.\n"
                    "Нет — начать новый сеанс."
                )
                
                if result:
                    try:
                        self._core.load_state()
                        self._append_log("Предыдущий сеанс успешно загружен из папки 'state'.", "success")
                        self._fill_params_from_core()
                    except Exception as ex:
                        self._append_log(f"Не удалось загрузить сохранённый сеанс: {ex}", "error")
                else:
                    self._clear_state_folder()
                    self._append_log("Начат новый сеанс. Старые данные на диске игнорируются.", "info")
            else:
                self._append_log("Сохранённый сеанс не найден. Начат новый.", "info")
        except Exception as ex:
            self._append_log(f"Ошибка при инициализации: {ex}", "error")
    
    def _clear_state_folder(self):
        """Очистка папки состояния."""
        try:
            if os.path.exists("state"):
                shutil.rmtree("state")
        except Exception as ex:
            self._append_log(f"Не удалось удалить папку 'state': {ex}", "warning")
    
    def _fill_params_from_core(self):
        """Заполнение параметров из ядра."""
        if self._core.n > 0:
            self._n_var.set(str(self._core.n))
        if self._core.t > 0:
            self._t_var.set(str(self._core.t))
        
        self._selected_files = self._core.secret_file_names.copy()
        if self._selected_files:
            self._files_entry.configure(state='normal')
            self._files_entry.delete(0, tk.END)
            self._files_entry.insert(0, "; ".join(os.path.basename(f) for f in self._selected_files))
            self._files_entry.configure(state='readonly')
        
        self._secrets_count_label.configure(text=str(self._core.secret_count))
        
        # Обновляем просмотр данных
        self._refresh_data_view()
    
    def _append_log(self, message: str, tag: str = "info"):
        """Добавление сообщения в лог."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        self._log_text.configure(state='normal')
        self._log_text.insert(tk.END, f"[{timestamp}] ", "timestamp")
        self._log_text.insert(tk.END, f"{message}\n", tag)
        self._log_text.configure(state='disabled')
        self._log_text.see(tk.END)
    
    def _show_error(self, message: str):
        """Показать сообщение об ошибке."""
        self._append_log(f"Ошибка: {message}", "error")
        messagebox.showerror("Ошибка", message)
    
    def _browse_secrets(self):
        """Выбор файлов секретов."""
        files = filedialog.askopenfilenames(
            title="Выберите файлы секретов",
            filetypes=[
                ("Текстовые файлы", "*.txt"),
                ("Бинарные файлы", "*.bin"),
                ("Все файлы", "*.*")
            ]
        )
        
        if files:
            self._selected_files = list(files)
            display_names = "; ".join(os.path.basename(f) for f in self._selected_files)
            
            self._files_entry.configure(state='normal')
            self._files_entry.delete(0, tk.END)
            self._files_entry.insert(0, display_names)
            self._files_entry.configure(state='readonly')
            
            # Обновляем счётчик выбранных файлов
            self._secrets_count_label.configure(text=f"{len(self._selected_files)} (выбрано)")
            
            self._append_log(f"Выбрано файлов: {len(self._selected_files)}. Нажмите 'Загрузить секреты' для загрузки.", "info")
    
    def _load_secrets(self):
        """Загрузка секретов."""
        try:
            n_str = self._n_var.get()
            t_str = self._t_var.get()
            
            if not n_str.isdigit() or int(n_str) <= 0:
                self._show_error("Некорректное значение n.")
                return
            
            if not t_str.isdigit() or int(t_str) <= 0:
                self._show_error("Некорректное значение t.")
                return
            
            n = int(n_str)
            t = int(t_str)
            
            if not self._selected_files:
                self._show_error("Не выбраны файлы секретов.")
                return
            
            # Проверка размера файлов (рекомендуется < 1KB для секретов)
            total_size = 0
            for f in self._selected_files:
                if os.path.exists(f):
                    total_size += os.path.getsize(f)
            
            if total_size > 1024:  # > 1KB
                result = messagebox.askyesno(
                    "Предупреждение о размере",
                    f"Общий размер файлов секретов: {total_size} байт.\n\n"
                    f"Для файлов > 1KB генерация простого числа может занять\n"
                    f"ОЧЕНЬ МНОГО ВРЕМЕНИ (минуты или часы)!\n\n"
                    f"Рекомендуется использовать небольшие секреты\n"
                    f"(пароли, ключи до 100 символов).\n\n"
                    f"Продолжить?"
                )
                if not result:
                    return
            
            # Выполняем в отдельном потоке
            def load_task():
                try:
                    self._core.set_parameters(n, t, self._selected_files)
                    self._core.save_state()
                    
                    self.root.after(0, self._on_secrets_loaded)
                except Exception as e:
                    error_msg = str(e)
                    self.root.after(0, lambda msg=error_msg: self._show_error(msg))
            
            self._append_log("Загрузка секретов...", "info")
            threading.Thread(target=load_task, daemon=True).start()
            
        except Exception as ex:
            self._show_error(str(ex))
    
    def _on_secrets_loaded(self):
        """Callback после загрузки секретов."""
        self._append_log(
            f"Параметры заданы: n={self._core.n}, t={self._core.t}. "
            f"Секретов загружено: {self._core.secret_count}.",
            "success"
        )
        self._fill_params_from_core()
    
    def _generate_shares(self):
        """Генерация долей."""
        try:
            if not self._core.data_loaded:
                self._show_error("Сначала загрузите секреты.")
                return
            
            def generate_task():
                try:
                    self._core.generate_shares()
                    self._core.save_shares_to_files()
                    self._core.save_state()
                    
                    self.root.after(0, self._on_shares_generated)
                except Exception as e:
                    error_msg = str(e)
                    self.root.after(0, lambda msg=error_msg: self._show_error(msg))
            
            self._append_log("Генерация долей...", "info")
            threading.Thread(target=generate_task, daemon=True).start()
            
        except Exception as e:
            self._show_error(str(e))
    
    def _on_shares_generated(self):
        """Callback после генерации долей."""
        self._append_log("Доли участников сгенерированы и сохранены в папку 'shares'.", "success")
        self._refresh_data_view()
    
    def _refresh_data_view(self):
        """Обновление просмотра данных."""
        self._data_text.configure(state='normal')
        self._data_text.delete(1.0, tk.END)
        
        lines = []
        lines.append(f"═══════════════════════════════════════════════════════")
        lines.append(f"  ПАРАМЕТРЫ СХЕМЫ")
        lines.append(f"═══════════════════════════════════════════════════════")
        lines.append(f"  Количество участников (n): {self._core.n}")
        lines.append(f"  Порог (t): {self._core.t}")
        lines.append(f"  Количество секретов: {self._core.secret_count}")
        
        if self._core.q > 0:
            q_str = str(self._core.q)
            if len(q_str) > 50:
                q_str = q_str[:25] + "..." + q_str[-25:]
            lines.append(f"  Простое поле: GF(q)")
            lines.append(f"    q = {q_str}")
        lines.append("")
        
        if self._core.secret_count > 0:
            lines.append(f"═══════════════════════════════════════════════════════")
            lines.append(f"  СЕКРЕТЫ")
            lines.append(f"═══════════════════════════════════════════════════════")
            secrets = self._core.secrets
            for i in range(self._core.secret_count):
                s_str = str(secrets[i])
                if len(s_str) > 60:
                    s_str = s_str[:30] + "..." + s_str[-30:]
                lines.append(f"  s_{i + 1} = {s_str}")
            lines.append("")
        
        alpha = self._core.alpha
        if alpha:
            lines.append(f"═══════════════════════════════════════════════════════")
            lines.append(f"  ИДЕНТИФИКАТОРЫ УЧАСТНИКОВ (alpha_i)")
            lines.append(f"═══════════════════════════════════════════════════════")
            for i, a in enumerate(alpha):
                a_str = str(a)
                if len(a_str) > 60:
                    a_str = a_str[:30] + "..." + a_str[-30:]
                lines.append(f"  alpha_{i + 1} = {a_str}")
            lines.append("")
        
        beta = self._core.beta
        if beta:
            lines.append(f"═══════════════════════════════════════════════════════")
            lines.append(f"  МЕТКИ СЕКРЕТОВ (beta_k)")
            lines.append(f"═══════════════════════════════════════════════════════")
            for i, b in enumerate(beta):
                b_str = str(b)
                if len(b_str) > 60:
                    b_str = b_str[:30] + "..." + b_str[-30:]
                lines.append(f"  beta_{i + 1} = {b_str}")
            lines.append("")
        
        shares = self._core.participant_shares
        if shares:
            lines.append(f"═══════════════════════════════════════════════════════")
            lines.append(f"  ПОЛИНОМЫ УЧАСТНИКОВ f_i(x)")
            lines.append(f"═══════════════════════════════════════════════════════")
            for i, coeffs in enumerate(shares):
                lines.append(f"  P_{i + 1} (alpha={alpha[i] if i < len(alpha) else '?'}):")
                poly_str = "    f_{i + 1}(x) = "
                terms = []
                for j, c in enumerate(coeffs):
                    c_str = str(c)
                    if len(c_str) > 20:
                        c_str = c_str[:10] + "..." + c_str[-10:]
                    if j == 0:
                        terms.append(c_str)
                    else:
                        terms.append(f"{c_str}·x^{j}")
                lines.append(f"    f_{i + 1}(x) = " + " + ".join(terms[:3]) + 
                           (" + ..." if len(terms) > 3 else ""))
            lines.append("")
        
        self._data_text.insert(tk.END, "\n".join(lines))
        self._data_text.configure(state='disabled')
    
    def _create_individual_share(self):
        """Создание индивидуальной доли участника (alpha, z) для секрета."""
        try:
            # Проверяем, что доли сгенерированы
            if not self._core.shares_generated:
                self._show_error("Сначала сгенерируйте доли участников!")
                return
            
            # Получаем номер секрета
            secret_idx_str = self._secret_idx_var.get()
            if not secret_idx_str.isdigit():
                self._show_error("Неверный номер секрета.")
                return
            
            secret_idx = int(secret_idx_str)
            if secret_idx < 1 or secret_idx > self._core.t:
                self._show_error(f"Неверный номер секрета. Допустимо от 1 до {self._core.t}.")
                return
            
            # Получаем номер участника
            participant_idx_str = self._participant_idx_var.get()
            if not participant_idx_str.isdigit():
                self._show_error("Неверный номер участника.")
                return
            
            participant_idx = int(participant_idx_str)
            if participant_idx < 1 or participant_idx > self._core.n:
                self._show_error(f"Неверный номер участника. Допустимо от 1 до {self._core.n}.")
                return
            
            # Выбираем файл для сохранения
            filename = filedialog.asksaveasfilename(
                title="Сохранить индивидуальную долю",
                defaultextension=".txt",
                filetypes=[
                    ("Текстовые файлы", "*.txt"),
                    ("Все файлы", "*.*")
                ],
                initialfile=f"share_p{participant_idx}_s{secret_idx}.txt"
            )
            
            if not filename:
                return
            
            # Создаём индивидуальную долю
            self._core.export_shares_for_recovery(secret_idx, [participant_idx], filename)
            
            self._append_log(
                f"✅ Индивидуальная доля создана:\n"
                f"   Участник: P_{participant_idx}\n"
                f"   Секрет: s_{secret_idx}\n"
                f"   Файл: {os.path.basename(filename)}",
                "success"
            )
            
            messagebox.showinfo(
                "Доля создана",
                f"Индивидуальная доля участника #{participant_idx}\n"
                f"для секрета #{secret_idx} сохранена в:\n\n{filename}"
            )
            
        except Exception as ex:
            self._show_error(str(ex))
    
    def _add_recovery_file(self):
        """Добавление файла доли в список для восстановления."""
        try:
            filenames = filedialog.askopenfilenames(
                title="Выберите файлы с долями (alpha, z)",
                filetypes=[
                    ("Текстовые файлы", "*.txt"),
                    ("Все файлы", "*.*")
                ]
            )
            
            if not filenames:
                return
            
            for filename in filenames:
                if filename not in self._recovery_files:
                    self._recovery_files.append(filename)
                    self._recovery_files_listbox.insert(tk.END, os.path.basename(filename))
                    self._append_log(f"➕ Добавлен файл: {os.path.basename(filename)}", "info")
            
            self._append_log(f"📋 Всего файлов для восстановления: {len(self._recovery_files)}", "info")
            
        except Exception as ex:
            self._show_error(str(ex))
    
    def _remove_recovery_file(self):
        """Удаление выбранного файла из списка."""
        try:
            selection = self._recovery_files_listbox.curselection()
            if not selection:
                return
            
            idx = selection[0]
            filename = self._recovery_files[idx]
            
            self._recovery_files.pop(idx)
            self._recovery_files_listbox.delete(idx)
            
            self._append_log(f"➖ Удалён файл: {os.path.basename(filename)}", "info")
            
        except Exception as ex:
            self._show_error(str(ex))
    
    def _clear_recovery_files(self):
        """Очистка списка файлов для восстановления."""
        self._cleanup_temp_files()
        self._recovery_files.clear()
        self._recovery_files_listbox.delete(0, tk.END)
        self._append_log("🗑 Список файлов очищен", "info")
    
    def _cleanup_temp_files(self):
        """Удаление временных файлов _temp_* из папки shares/."""
        shares_folder = "shares"
        if not os.path.exists(shares_folder):
            return
        
        deleted = 0
        for filename in os.listdir(shares_folder):
            if filename.startswith("_temp_") and filename.endswith(".txt"):
                filepath = os.path.join(shares_folder, filename)
                try:
                    os.remove(filepath)
                    deleted += 1
                except:
                    pass
        
        if deleted > 0:
            self._append_log(f"🧹 Удалено временных файлов: {deleted}", "info")
    
    def _auto_collect_shares(self):
        """Автоматический сбор всех долей из папки shares/."""
        try:
            # Проверяем, что доли сгенерированы
            if not self._core.shares_generated:
                self._show_error("Сначала сгенерируйте доли участников!")
                return
            
            # Получаем номер секрета из ползунка восстановления секрета
            secret_idx_str = self._recovery_secret_idx_var.get()
            if not secret_idx_str.isdigit():
                self._show_error("Укажите номер секрета для восстановления.")
                return
            
            secret_idx = int(secret_idx_str)
            if secret_idx < 1 or secret_idx > self._core.t:
                self._show_error(f"Неверный номер секрета. Допустимо от 1 до {self._core.t}.")
                return
            
            # Очищаем текущий список
            self._recovery_files.clear()
            self._recovery_files_listbox.delete(0, tk.END)
            
            # Собираем точки (alpha, z) для всех участников
            shares_folder = "shares"
            if not os.path.exists(shares_folder):
                self._show_error(f"Папка '{shares_folder}' не найдена!")
                return
            
            collected = 0
            beta_s = self._core.beta[secret_idx - 1]
            
            # Создаём временные файлы с точками для каждого участника
            for i in range(self._core.n):
                share_file = os.path.join(shares_folder, f"share_{i + 1}.txt")
                if os.path.exists(share_file):
                    # Читаем данные участника и вычисляем точку (alpha, z)
                    alpha = self._core.alpha[i]
                    z = self._core._evaluate_polynomial(self._core.participant_shares[i], beta_s)
                    
                    # Создаём временный файл с точкой
                    temp_file = os.path.join(shares_folder, f"_temp_p{i+1}_s{secret_idx}.txt")
                    with open(temp_file, 'w', encoding='utf-8') as f:
                        f.write(f"{alpha},{z}\n")
                    
                    self._recovery_files.append(temp_file)
                    self._recovery_files_listbox.insert(tk.END, f"P_{i+1} → s_{secret_idx}")
                    collected += 1
            
            if collected == 0:
                self._show_error("Не найдено ни одного файла доли в папке 'shares/'!")
                return
            
            self._append_log(
                f"📂 Автоматически собраны доли:\n"
                f"   Секрет: s_{secret_idx}\n"
                f"   Участников: {collected}",
                "success"
            )
            
        except Exception as ex:
            self._show_error(str(ex))
    
    def _recover_secret(self):
        """Восстановление секрета из загруженных файлов долей."""
        try:
            # Проверяем, что поле инициализировано
            if self._core.field is None:
                # Пробуем загрузить состояние
                if os.path.exists("state"):
                    try:
                        self._core.load_state()
                        self._append_log("Состояние автоматически загружено из папки 'state'.", "info")
                    except Exception as e:
                        self._show_error(
                            f"Для восстановления секрета необходимо сначала загрузить состояние схемы.\n"
                            f"Загрузите секреты или используйте существующий сеанс.\n\n"
                            f"Ошибка: {e}"
                        )
                        return
                else:
                    self._show_error(
                        "Для восстановления секрета необходимо:\n"
                        "1. Загрузить секреты и сгенерировать доли, ИЛИ\n"
                        "2. Иметь сохранённое состояние схемы в папке 'state'"
                    )
                    return
            
            # Проверяем, что есть файлы для восстановления
            if not self._recovery_files:
                self._show_error(
                    "Добавьте файлы с долями участников!\n\n"
                    "Нажмите '➕ Добавить' и выберите файлы\n"
                    "с индивидуальными долями (alpha, z)."
                )
                return
            
            # Проверяем минимальное количество файлов
            if len(self._recovery_files) < self._core.t:
                result = messagebox.askyesno(
                    "Предупреждение",
                    f"Добавлено файлов: {len(self._recovery_files)}\n"
                    f"Порог восстановления: {self._core.t}\n\n"
                    f"Для корректного восстановления нужно минимум {self._core.t} долей.\n\n"
                    f"Попробовать восстановить?"
                )
                if not result:
                    return
            
            self._append_log("🔓 Восстановление секрета...", "info")
            self._append_log(f"   Файлов: {len(self._recovery_files)}", "info")
            
            # Объединяем все точки из файлов в один временный файл
            all_points = []
            for filepath in self._recovery_files:
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        for line in f:
                            line = line.strip()
                            if ',' in line and not line.startswith('#'):
                                all_points.append(line)
                except Exception as e:
                    self._append_log(f"⚠️ Ошибка чтения {os.path.basename(filepath)}: {e}", "warning")
            
            if not all_points:
                self._show_error("Не найдено ни одной точки (alpha, z) в загруженных файлах!")
                return
            
            self._append_log(f"   Найдено точек: {len(all_points)}", "info")
            
            # Создаём временный файл со всеми точками
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as tmp:
                tmp.write('\n'.join(all_points))
                tmp_path = tmp.name
            
            try:
                recovered = self._core.recover_secret_from_recovery_file(tmp_path)
            finally:
                os.unlink(tmp_path)  # Удаляем временный файл
            
            self._append_log(
                f"✅ Секрет успешно восстановлен!\n"
                f"   Использовано точек: {len(all_points)}",
                "success"
            )
            
            # Предложить сохранить
            save_path = filedialog.asksaveasfilename(
                title="Сохранить восстановленный секрет",
                defaultextension=".bin",
                filetypes=[
                    ("Бинарные файлы", "*.bin"),
                    ("Текстовые файлы", "*.txt"),
                    ("Все файлы", "*.*")
                ],
                initialfile="recovered_secret.bin"
            )
            
            if save_path:
                MultiSecretSharingCore.save_big_integer_to_binary_file(recovered, save_path)
                self._append_log(f"💾 Восстановленный секрет сохранён: {save_path}", "success")
                
                # Показываем содержимое, если это текст
                try:
                    with open(save_path, 'rb') as f:
                        data = f.read()
                    # Пробуем декодировать как текст
                    try:
                        text = data.decode('utf-8')
                        if len(text) <= 200 and text.isprintable():
                            self._append_log(f"   Содержимое: {text}", "info")
                    except:
                        pass
                except:
                    pass
                
                messagebox.showinfo(
                    "Секрет восстановлен",
                    f"Секрет успешно восстановлен и сохранён в:\n{save_path}"
                )
            
            # Проверка корректности (если есть оригинал)
            secret_idx_str = self._recovery_secret_idx_var.get()
            if secret_idx_str.isdigit():
                secret_idx = int(secret_idx_str)
                if 1 <= secret_idx <= self._core.secret_count:
                    secrets = self._core.secrets
                    original = secrets[secret_idx - 1]
                    match = (original == recovered)
                    
                    if match:
                        msg = f"✅ Проверка: восстановленный секрет совпадает с исходным s_{secret_idx}!"
                        self._append_log(msg, "success")
                    else:
                        msg = f"⚠️ Проверка: восстановленный секрет НЕ совпадает с исходным s_{secret_idx}."
                        self._append_log(msg, "warning")
            
            # Очистка временных файлов _temp_*
            self._cleanup_temp_files()
            
            # Очищаем список
            self._recovery_files.clear()
            self._recovery_files_listbox.delete(0, tk.END)
            
        except Exception as ex:
            self._show_error(str(ex))
    
    def run(self):
        """Запуск приложения."""
        self.root.mainloop()


def main():
    """Точка входа."""
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()

