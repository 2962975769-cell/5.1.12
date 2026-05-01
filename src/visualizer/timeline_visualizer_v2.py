import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date, timedelta
from typing import Optional, Dict, List, Any, Callable
from pathlib import Path

from src.core.constants import (
    UI, FONTS, COLORS, MESSAGES,
    get_emotion_color_map, get_emotion_emoji_map, get_emotion_name_cn_map,
    get_weather_color_map, get_weather_emoji_map
)
from src.core.exceptions import (
    error_handler, MemoryArchiveBaseError,
    MissingDependencyError, ValidationError
)
from src.services.timeline_service import TimelineService
from src.services.base import ServiceResult

try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class TimelineVisualizerV2:
    def __init__(
        self,
        timeline_service: TimelineService,
        master: tk.Tk = None,
        on_error: Optional[Callable[[str, str], None]] = None
    ):
        self._service = timeline_service
        self._master = master or tk.Tk()
        self._on_error = on_error or self._default_error_handler
        
        self._current_date = date.today()
        self._selected_date: Optional[date] = None
        self._timeline_data: Optional[Dict[str, Any]] = None
        self._date_details: Optional[Dict[str, Any]] = None
        
        self._emotion_color_map = get_emotion_color_map()
        self._emotion_emoji_map = get_emotion_emoji_map()
        self._emotion_name_map = get_emotion_name_cn_map()
        self._weather_emoji_map = get_weather_emoji_map()
        
        self._photo_images: List[Any] = []
        
        self._setup_window()
        self._setup_styles()
        self._create_ui()
        
        if HAS_MATPLOTLIB:
            self._initialize_timeline()
        
        self._update_date_display()
    
    def _default_error_handler(self, user_message: str, error_details: str):
        messagebox.showerror("错误", user_message)
    
    def _handle_service_error(self, result: ServiceResult) -> bool:
        if not result.success:
            user_msg = result.user_message or MESSAGES.ERROR_DATABASE
            self._on_error(user_msg, str(result.error))
            return True
        return False
    
    def _setup_window(self):
        self._master.title("🌌 沉浸式个人历史档案馆 - 时空穿梭")
        self._master.geometry(
            f"{UI.WINDOW_DEFAULT_WIDTH}x{UI.WINDOW_DEFAULT_HEIGHT}"
        )
        self._master.minsize(UI.WINDOW_MIN_WIDTH, UI.WINDOW_MIN_HEIGHT)
        
        self._master.columnconfigure(0, weight=1)
        self._master.rowconfigure(0, weight=0)
        self._master.rowconfigure(1, weight=3)
        self._master.rowconfigure(2, weight=2)
    
    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure(
            'Title.TLabel',
            font=(FONTS.DEFAULT_FAMILY, FONTS.TITLE_SIZE, FONTS.WEIGHT_BOLD),
            foreground=COLORS.TEXT_DARK
        )
        style.configure(
            'Date.TLabel',
            font=(FONTS.DEFAULT_FAMILY, FONTS.SUBTITLE_SIZE),
            foreground=COLORS.TEXT_MEDIUM
        )
        style.configure(
            'Info.TLabel',
            font=(FONTS.DEFAULT_FAMILY, FONTS.NORMAL_SIZE),
            foreground=COLORS.TEXT_LIGHT
        )
        style.configure(
            'Emotion.TLabel',
            font=(FONTS.DEFAULT_FAMILY, FONTS.HEADER_SIZE, FONTS.WEIGHT_BOLD)
        )
        
        style.configure(
            'Nav.TButton',
            font=(FONTS.DEFAULT_FAMILY, FONTS.HEADER_SIZE),
            padding=UI.PADDING_LARGE
        )
        style.configure(
            'Action.TButton',
            font=(FONTS.DEFAULT_FAMILY, FONTS.NORMAL_SIZE),
            padding=UI.PADDING_MEDIUM
        )
        
        style.configure('Timeline.TFrame', background=COLORS.GRAY_200)
        style.configure('Detail.TFrame', background=COLORS.GRAY_100)
        style.configure('Header.TFrame', background=COLORS.PRIMARY_BLUE)
    
    def _create_ui(self):
        self._create_header()
        self._create_timeline_area()
        self._create_detail_area()
    
    def _create_header(self):
        header_frame = ttk.Frame(self._master, style='Header.TFrame')
        header_frame.grid(
            row=0, column=0,
            sticky='ew',
            padx=UI.MARGIN_SMALL,
            pady=UI.MARGIN_SMALL
        )
        header_frame.columnconfigure(1, weight=1)
        
        title_label = ttk.Label(
            header_frame,
            text="🌌 时空穿梭 - 个人历史档案馆",
            style='Title.TLabel'
        )
        title_label.grid(
            row=0, column=0,
            padx=UI.PADDING_XLARGE,
            pady=UI.PADDING_LARGE,
            sticky='w'
        )
        
        nav_frame = ttk.Frame(header_frame)
        nav_frame.grid(
            row=0, column=1,
            padx=UI.PADDING_XLARGE,
            pady=UI.PADDING_LARGE,
            sticky='e'
        )
        
        self._prev_year_btn = ttk.Button(
            nav_frame,
            text="◀◀ 上一年",
            style='Nav.TButton',
            command=self._on_prev_year
        )
        self._prev_year_btn.pack(side='left', padx=UI.MARGIN_SMALL)
        
        self._prev_btn = ttk.Button(
            nav_frame,
            text="◀ 前一天",
            style='Nav.TButton',
            command=self._on_prev_day
        )
        self._prev_btn.pack(side='left', padx=UI.MARGIN_SMALL)
        
        self._date_display = ttk.Label(
            nav_frame,
            text=self._current_date.strftime(UI.DATE_FORMAT_DISPLAY),
            style='Date.TLabel'
        )
        self._date_display.pack(side='left', padx=UI.PADDING_LARGE)
        
        self._next_btn = ttk.Button(
            nav_frame,
            text="下一天 ▶",
            style='Nav.TButton',
            command=self._on_next_day
        )
        self._next_btn.pack(side='left', padx=UI.MARGIN_SMALL)
        
        self._next_year_btn = ttk.Button(
            nav_frame,
            text="下一年 ▶▶",
            style='Nav.TButton',
            command=self._on_next_year
        )
        self._next_year_btn.pack(side='left', padx=UI.MARGIN_SMALL)
        
        self._today_btn = ttk.Button(
            nav_frame,
            text="回到今天",
            style='Action.TButton',
            command=self._on_go_today
        )
        self._today_btn.pack(side='left', padx=UI.PADDING_MEDIUM)
    
    def _create_timeline_area(self):
        timeline_frame = ttk.LabelFrame(
            self._master,
            text="🌍 时间轴 - 点击节点探索历史",
            padding=UI.PADDING_MEDIUM
        )
        timeline_frame.grid(
            row=1, column=0,
            sticky='nsew',
            padx=UI.PADDING_LARGE,
            pady=UI.MARGIN_SMALL
        )
        timeline_frame.columnconfigure(0, weight=1)
        timeline_frame.rowconfigure(0, weight=1)
        
        if HAS_MATPLOTLIB:
            self._fig = Figure(
                figsize=(12, 5),
                dpi=100,
                facecolor=COLORS.GRAY_200
            )
            self._ax = self._fig.add_subplot(111, projection='3d')
            self._fig.patch.set_facecolor(COLORS.GRAY_200)
            
            self._canvas = FigureCanvasTkAgg(self._fig, master=timeline_frame)
            self._canvas.draw()
            self._canvas.get_tk_widget().pack(fill='both', expand=True)
            
            self._canvas.mpl_connect('button_press_event', self._on_canvas_click)
            self._canvas.mpl_connect('scroll_event', self._on_canvas_scroll)
        else:
            self._create_fallback_ui(timeline_frame)
    
    def _create_fallback_ui(self, parent: ttk.Frame):
        fallback_label = ttk.Label(
            parent,
            text="请安装 matplotlib 以启用3D时间轴可视化\n\n"
                 "运行命令: pip install matplotlib",
            style='Info.TLabel',
            justify='center'
        )
        fallback_label.pack(expand=True)
        
        quick_nav_frame = ttk.Frame(parent)
        quick_nav_frame.pack(pady=UI.PADDING_LARGE)
        
        self._create_simple_date_picker(quick_nav_frame)
    
    def _create_simple_date_picker(self, parent: ttk.Frame):
        years = list(range(2000, date.today().year + 1))
        
        ttk.Label(parent, text="年份:", style='Info.TLabel').pack(
            side='left', padx=UI.MARGIN_SMALL
        )
        
        self._year_var = tk.StringVar(value=str(self._current_date.year))
        self._year_cb = ttk.Combobox(
            parent,
            textvariable=self._year_var,
            values=[str(y) for y in years],
            width=8,
            state='readonly'
        )
        self._year_cb.pack(side='left', padx=UI.MARGIN_SMALL)
        
        months = list(range(1, 13))
        ttk.Label(parent, text="月份:", style='Info.TLabel').pack(
            side='left', padx=UI.MARGIN_SMALL
        )
        
        self._month_var = tk.StringVar(value=str(self._current_date.month))
        self._month_cb = ttk.Combobox(
            parent,
            textvariable=self._month_var,
            values=[str(m) for m in months],
            width=5,
            state='readonly'
        )
        self._month_cb.pack(side='left', padx=UI.MARGIN_SMALL)
        
        go_btn = ttk.Button(
            parent,
            text="跳转",
            command=self._on_jump_to_date
        )
        go_btn.pack(side='left', padx=UI.PADDING_MEDIUM)
    
    def _create_detail_area(self):
        detail_frame = ttk.LabelFrame(
            self._master,
            text="📜 今日回忆 - 多媒体摘要",
            padding=UI.PADDING_MEDIUM
        )
        detail_frame.grid(
            row=2, column=0,
            sticky='nsew',
            padx=UI.PADDING_LARGE,
            pady=UI.MARGIN_SMALL
        )
        
        detail_frame.columnconfigure(0, weight=1)
        detail_frame.columnconfigure(1, weight=1)
        detail_frame.columnconfigure(2, weight=1)
        detail_frame.rowconfigure(0, weight=1)
        
        self._create_photo_panel(detail_frame)
        self._create_music_panel(detail_frame)
        self._create_emotion_panel(detail_frame)
    
    def _create_photo_panel(self, parent: ttk.Frame):
        self._photo_frame = ttk.LabelFrame(
            parent,
            text="📷 照片回忆",
            padding=UI.PADDING_SMALL
        )
        self._photo_frame.grid(
            row=0, column=0,
            sticky='nsew',
            padx=UI.MARGIN_SMALL,
            pady=UI.MARGIN_SMALL
        )
        
        self._photo_canvas = tk.Canvas(
            self._photo_frame,
            bg=COLORS.GRAY_100,
            highlightthickness=UI.BORDER_WIDTH,
            highlightbackground=COLORS.GRAY_300
        )
        self._photo_canvas.pack(fill='both', expand=True)
        
        self._photo_info_label = ttk.Label(
            self._photo_frame,
            text="暂无照片记录",
            style='Info.TLabel'
        )
        self._photo_info_label.pack(pady=UI.MARGIN_SMALL)
    
    def _create_music_panel(self, parent: ttk.Frame):
        self._music_frame = ttk.LabelFrame(
            parent,
            text="🎵 当时听的歌",
            padding=UI.PADDING_SMALL
        )
        self._music_frame.grid(
            row=0, column=1,
            sticky='nsew',
            padx=UI.MARGIN_SMALL,
            pady=UI.MARGIN_SMALL
        )
        
        self._music_listbox = tk.Listbox(
            self._music_frame,
            font=(FONTS.DEFAULT_FAMILY, FONTS.NORMAL_SIZE),
            bg=COLORS.GRAY_100,
            selectbackground=COLORS.PRIMARY_BLUE,
            activestyle='none'
        )
        self._music_listbox.pack(fill='both', expand=True)
        
        scrollbar = ttk.Scrollbar(
            self._music_listbox,
            orient='vertical',
            command=self._music_listbox.yview
        )
        self._music_listbox.configure(yscrollcommand=scrollbar.set)
    
    def _create_emotion_panel(self, parent: ttk.Frame):
        self._emotion_frame = ttk.LabelFrame(
            parent,
            text="💭 情绪与天气",
            padding=UI.PADDING_SMALL
        )
        self._emotion_frame.grid(
            row=0, column=2,
            sticky='nsew',
            padx=UI.MARGIN_SMALL,
            pady=UI.MARGIN_SMALL
        )
        
        if HAS_MATPLOTLIB:
            self._emotion_fig = Figure(
                figsize=(4, 3),
                dpi=80,
                facecolor=COLORS.GRAY_100
            )
            self._emotion_ax = self._emotion_fig.add_subplot(111)
            self._emotion_fig.patch.set_facecolor(COLORS.GRAY_100)
            
            self._emotion_canvas = FigureCanvasTkAgg(
                self._emotion_fig,
                master=self._emotion_frame
            )
            self._emotion_canvas.draw()
            self._emotion_canvas.get_tk_widget().pack(fill='both', expand=True)
        else:
            self._emotion_label = ttk.Label(
                self._emotion_frame,
                text="情绪分析\n\n请安装 matplotlib",
                style='Info.TLabel',
                justify='center'
            )
            self._emotion_label.pack(expand=True)
        
        self._weather_label = ttk.Label(
            self._emotion_frame,
            text="☀️ 天气: 未知",
            style='Emotion.TLabel'
        )
        self._weather_label.pack(pady=UI.MARGIN_SMALL)
    
    def _initialize_timeline(self):
        if not HAS_MATPLOTLIB:
            return
        
        timeline_result = self._service.get_timeline_data()
        if self._handle_service_error(timeline_result):
            return
        
        self._timeline_data = timeline_result.unwrap()
        self._render_timeline_plot()
    
    def _render_timeline_plot(self):
        if not HAS_MATPLOTLIB or self._timeline_data is None:
            return
        
        self._ax.clear()
        self._ax.set_facecolor(COLORS.GRAY_200)
        
        points = self._timeline_data.get("points", [])
        labels = self._timeline_data.get("labels", [])
        
        if points:
            x_coords = [p["x"] for p in points]
            y_coords = [p["y"] for p in points]
            z_coords = [p["z"] for p in points]
            colors = [p["color"] for p in points]
            sizes = [p["size"] for p in points]
            
            self._ax.scatter(
                x_coords, y_coords, z_coords,
                c=colors,
                s=sizes,
                alpha=0.7,
                edgecolors=COLORS.WHITE,
                linewidths=0.5
            )
            
            for label in labels:
                self._ax.text(
                    label["x"], label["y"], label["z"],
                    label["text"],
                    fontsize=FONTS.SMALL_SIZE,
                    ha='center',
                    va='center',
                    alpha=0.8
                )
        
        self._draw_current_date_marker()
        
        self._ax.set_xlabel('年份', fontsize=FONTS.NORMAL_SIZE, labelpad=UI.PADDING_MEDIUM)
        self._ax.set_ylabel('月份', fontsize=FONTS.NORMAL_SIZE, labelpad=UI.PADDING_MEDIUM)
        self._ax.set_zlabel('日期', fontsize=FONTS.NORMAL_SIZE, labelpad=UI.PADDING_MEDIUM)
        self._ax.set_title(
            '🌌 时空隧道 - 点击节点探索你的记忆',
            fontsize=FONTS.SUBTITLE_SIZE,
            pad=UI.PADDING_LARGE
        )
        
        self._ax.grid(True, alpha=0.3)
        
        self._canvas.draw()
    
    def _draw_current_date_marker(self):
        if self._timeline_data is None:
            return
        
        start_date = self._timeline_data.get("start_date")
        if start_date is None:
            return
        
        marker_result = self._service.get_marker_position(
            self._current_date,
            start_date,
            self._timeline_data.get("end_date", date.today())
        )
        
        if not marker_result.success:
            return
        
        marker = marker_result.unwrap()
        
        summary_result = self._service.get_date_summary(self._current_date)
        if summary_result.success and summary_result.data:
            color = summary_result.data.get("emotions", {}).get("dominant", {}).get("color", COLORS.ERROR)
        else:
            color = marker.get("color", COLORS.ERROR)
        
        self._ax.scatter(
            [marker["x"]], [marker["y"]], [marker["z"]],
            c=[color],
            s=[UI.TIMELINE_MARKER_SIZE],
            marker='*',
            edgecolors=COLORS.GOLD,
            linewidths=2,
            zorder=100
        )
        
        self._ax.text(
            marker["x"], marker["y"], marker["z"] + 5,
            self._current_date.strftime("%Y-%m-%d"),
            fontsize=FONTS.NORMAL_SIZE,
            fontweight=FONTS.WEIGHT_BOLD,
            ha='center',
            color=color,
            zorder=101
        )
    
    def _on_canvas_click(self, event):
        if not HAS_MATPLOTLIB or self._timeline_data is None:
            return
        
        if event.inaxes != self._ax:
            return
        
        click_x, click_y = event.xdata, event.ydata
        if click_x is None or click_y is None:
            return
        
        find_result = self._service.find_closest_date(
            click_x, click_y, self._timeline_data
        )
        
        if self._handle_service_error(find_result):
            return
        
        closest_date = find_result.unwrap()
        if closest_date:
            self._select_date(closest_date)
    
    def _on_canvas_scroll(self, event):
        if event.button == 'up':
            self._on_next_day()
        else:
            self._on_prev_day()
    
    def _select_date(self, selected_date: date):
        self._selected_date = selected_date
        self._current_date = selected_date
        self._update_date_display()
        self._load_date_details()
        
        if HAS_MATPLOTLIB:
            self._render_timeline_plot()
    
    def _update_date_display(self):
        self._date_display.config(
            text=self._current_date.strftime(UI.DATE_FORMAT_DISPLAY)
        )
    
    def _load_date_details(self):
        details_result = self._service.get_date_summary(self._current_date)
        
        if details_result.success:
            self._date_details = details_result.unwrap()
        else:
            self._date_details = self._get_empty_details()
        
        self._update_photo_panel()
        self._update_music_panel()
        self._update_emotion_panel()
    
    def _get_empty_details(self) -> Dict[str, Any]:
        return {
            "date": self._current_date,
            "date_str": self._current_date.strftime(UI.DATE_FORMAT_DISPLAY),
            "weather": {"available": False, "display_text": "未知", "emoji": "❓"},
            "photos": [],
            "music": [],
            "events": [],
            "emotions": {"available": False},
            "keywords": [],
            "has_data": False
        }
    
    def _update_photo_panel(self):
        self._photo_canvas.delete('all')
        self._photo_images.clear()
        
        if self._date_details is None:
            self._photo_info_label.config(text="暂无照片记录")
            return
        
        photos = self._date_details.get("photos", [])
        
        if not photos:
            self._photo_info_label.config(text="暂无照片记录")
            return
        
        self._photo_info_label.config(text=f"共 {len(photos)} 张照片")
        
        canvas_width = self._photo_canvas.winfo_width()
        canvas_height = self._photo_canvas.winfo_height()
        
        if canvas_width < 10:
            canvas_width = UI.CANVAS_MIN_WIDTH
            canvas_height = UI.CANVAS_MIN_HEIGHT
        
        thumb_size = min(UI.PHOTO_THUMBNAIL_SIZE, canvas_width // 4)
        
        x_start = UI.PADDING_MEDIUM
        y_start = UI.PADDING_MEDIUM
        x = x_start
        y = y_start
        spacing = UI.PADDING_MEDIUM
        
        for photo_data in photos[:UI.PHOTO_DISPLAY_LIMIT]:
            file_path = photo_data.get("file_path", "")
            
            if HAS_PIL and file_path and Path(file_path).exists():
                try:
                    img = Image.open(file_path)
                    img.thumbnail((thumb_size, thumb_size))
                    
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    photo_img = ImageTk.PhotoImage(img)
                    self._photo_images.append(photo_img)
                    
                    self._photo_canvas.create_image(
                        x + thumb_size // 2,
                        y + thumb_size // 2,
                        image=photo_img,
                        anchor='center'
                    )
                    
                    filename = photo_data.get("filename", "")
                    display_name = (filename[:15] + '...') if len(filename) > 15 else filename
                    
                    self._photo_canvas.create_text(
                        x + thumb_size // 2,
                        y + thumb_size + UI.PADDING_LARGE,
                        text=display_name,
                        font=(FONTS.DEFAULT_FAMILY, FONTS.SMALL_SIZE),
                        anchor='center'
                    )
                    
                except Exception as e:
                    self._draw_photo_placeholder(x, y, thumb_size)
            else:
                self._draw_photo_placeholder(x, y, thumb_size)
            
            x += thumb_size + spacing
            if x + thumb_size > canvas_width - UI.PADDING_LARGE:
                x = x_start
                y += thumb_size + 40
    
    def _draw_photo_placeholder(self, x: int, y: int, size: int):
        self._photo_canvas.create_rectangle(
            x, y, x + size, y + size,
            fill=COLORS.GRAY_200,
            outline=COLORS.GRAY_300
        )
        self._photo_canvas.create_text(
            x + size // 2, y + size // 2,
            text="📷",
            font=('Arial', 20),
            anchor='center'
        )
    
    def _update_music_panel(self):
        self._music_listbox.delete(0, tk.END)
        
        if self._date_details is None:
            self._music_listbox.insert(tk.END, "  暂无音乐记录")
            return
        
        music_records = self._date_details.get("music", [])
        
        if not music_records:
            self._music_listbox.insert(tk.END, "  暂无音乐记录")
            return
        
        for record in music_records[:UI.MUSIC_DISPLAY_LIMIT]:
            title = record.get("title", "未知曲目")
            artist = record.get("artist", "未知艺术家")
            album = record.get("album", "")
            
            display_text = f"  🎵 {title} - {artist}"
            if album:
                display_text += f" ({album})"
            
            self._music_listbox.insert(tk.END, display_text)
    
    def _update_emotion_panel(self):
        if self._date_details is None:
            self._weather_label.config(text="☀️ 天气: 未知")
            return
        
        weather = self._date_details.get("weather", {})
        weather_emoji = weather.get("emoji", "❓")
        weather_text = weather.get("display_text", "未知")
        self._weather_label.config(text=f"{weather_emoji} 天气: {weather_text}")
        
        if not HAS_MATPLOTLIB:
            return
        
        self._emotion_ax.clear()
        
        emotions = self._date_details.get("emotions", {})
        emotion_list = emotions.get("list", [])
        
        if emotion_list:
            labels = []
            sizes = []
            colors = []
            
            for emotion_data in emotion_list:
                labels.append(emotion_data.get("name", emotion_data.get("type", "")))
                sizes.append(emotion_data.get("score", 0))
                colors.append(emotion_data.get("color", COLORS.GRAY_600))
            
            if sizes and sum(sizes) > 0:
                self._emotion_ax.pie(
                    sizes,
                    labels=labels,
                    colors=colors,
                    autopct='%1.1f%%',
                    startangle=90,
                    textprops={
                        'fontsize': FONTS.NORMAL_SIZE,
                        'fontfamily': FONTS.DEFAULT_FAMILY
                    }
                )
                self._emotion_ax.set_title(
                    '情绪分布',
                    fontsize=FONTS.HEADER_SIZE,
                    fontweight=FONTS.WEIGHT_BOLD
                )
            else:
                self._draw_emotion_placeholder()
        else:
            self._draw_emotion_placeholder()
        
        self._emotion_ax.axis('equal')
        self._emotion_canvas.draw()
    
    def _draw_emotion_placeholder(self):
        self._emotion_ax.text(
            0.5, 0.5,
            '暂无情绪分析数据',
            ha='center', va='center',
            fontsize=FONTS.HEADER_SIZE,
            transform=self._emotion_ax.transAxes
        )
    
    def _on_prev_year(self):
        try:
            self._current_date = self._current_date.replace(
                year=self._current_date.year - 1
            )
        except ValueError:
            self._current_date = self._current_date - timedelta(days=365)
        
        self._navigate_to_date()
    
    def _on_next_year(self):
        try:
            self._current_date = self._current_date.replace(
                year=self._current_date.year + 1
            )
        except ValueError:
            self._current_date = self._current_date + timedelta(days=365)
        
        self._navigate_to_date()
    
    def _on_prev_day(self):
        self._current_date = self._current_date - timedelta(days=1)
        self._navigate_to_date()
    
    def _on_next_day(self):
        self._current_date = self._current_date + timedelta(days=1)
        self._navigate_to_date()
    
    def _on_go_today(self):
        self._current_date = date.today()
        self._navigate_to_date()
    
    def _navigate_to_date(self):
        self._update_date_display()
        self._load_date_details()
        
        if HAS_MATPLOTLIB and self._timeline_data is not None:
            self._render_timeline_plot()
    
    def _on_jump_to_date(self):
        try:
            year = int(self._year_var.get())
            month = int(self._month_var.get())
            day = min(self._current_date.day, 28)
            
            self._current_date = date(year, month, day)
            self._update_date_display()
            self._load_date_details()
        except ValueError as e:
            error = ValidationError(
                message="无效的日期格式",
                field="date",
                value=f"{self._year_var.get()}-{self._month_var.get()}"
            )
            self._on_error("无效的日期", str(error))
    
    def run(self):
        self._load_date_details()
        self._master.mainloop()
