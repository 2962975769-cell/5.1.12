import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date, timedelta
from typing import Optional, Dict, List, Any
import math
import random

from src.utils import EmotionType, WeatherCondition, DailySummary
from src.data_storage.database import MemoryArchiveDB

try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
    from matplotlib.dates import date2num, DateFormatter
    import matplotlib.colors as mcolors
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

try:
    from PIL import Image, ImageTk, ImageDraw
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class EmotionColorMapper:
    EMOTION_COLORS = {
        EmotionType.HAPPY: '#FFD700',
        EmotionType.SAD: '#4169E1',
        EmotionType.ANGRY: '#FF4500',
        EmotionType.FEARFUL: '#9932CC',
        EmotionType.SURPRISED: '#00CED1',
        EmotionType.DISGUSTED: '#228B22',
        EmotionType.NEUTRAL: '#808080',
        EmotionType.EXCITED: '#FF69B4',
        EmotionType.CALM: '#87CEEB',
        EmotionType.NOSTALGIC: '#DEB887',
    }
    
    WEATHER_COLORS = {
        WeatherCondition.SUNNY: '#FFD700',
        WeatherCondition.CLOUDY: '#B0C4DE',
        WeatherCondition.RAINY: '#4682B4',
        WeatherCondition.SNOWY: '#FFFFFF',
        WeatherCondition.STORMY: '#483D8B',
        WeatherCondition.FOGGY: '#D3D3D3',
        WeatherCondition.WINDY: '#87CEEB',
        WeatherCondition.UNKNOWN: '#808080',
    }
    
    @classmethod
    def get_emotion_color(cls, emotion: EmotionType) -> str:
        return cls.EMOTION_COLORS.get(emotion, '#808080')
    
    @classmethod
    def get_weather_color(cls, weather: WeatherCondition) -> str:
        return cls.WEATHER_COLORS.get(weather, '#808080')
    
    @classmethod
    def blend_emotion_colors(cls, emotions: Dict[EmotionType, float]) -> str:
        if not emotions:
            return '#808080'
        
        total_weight = sum(emotions.values())
        if total_weight == 0:
            return '#808080'
        
        r, g, b = 0, 0, 0
        for emotion, weight in emotions.items():
            color = cls.get_emotion_color(emotion)
            hex_color = color.lstrip('#')
            color_r = int(hex_color[0:2], 16)
            color_g = int(hex_color[2:4], 16)
            color_b = int(hex_color[4:6], 16)
            
            normalized_weight = weight / total_weight
            r += color_r * normalized_weight
            g += color_g * normalized_weight
            b += color_b * normalized_weight
        
        return f'#{int(r):02x}{int(g):02x}{int(b):02x}'


class TimelineVisualizer:
    def __init__(self, db: MemoryArchiveDB, master: tk.Tk = None):
        self.db = db
        self.master = master or tk.Tk()
        self.master.title("沉浸式个人历史档案馆 - 时空穿梭")
        self.master.geometry("1400x900")
        self.master.minsize(1200, 700)
        
        self.current_date = date.today()
        self.selected_date: Optional[date] = None
        self.animation_active = False
        
        self.min_date, self.max_date = self.db.get_date_range()
        
        self._setup_styles()
        self._create_ui()
        
        if HAS_MATPLOTLIB:
            self._create_timeline_plot()
        
        self._update_date_display()
    
    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 18, 'bold'), foreground='#2C3E50')
        style.configure('Date.TLabel', font=('Microsoft YaHei UI', 14), foreground='#34495E')
        style.configure('Info.TLabel', font=('Microsoft YaHei UI', 10), foreground='#7F8C8D')
        style.configure('Emotion.TLabel', font=('Microsoft YaHei UI', 11, 'bold'))
        
        style.configure('Nav.TButton', font=('Microsoft YaHei UI', 12), padding=10)
        style.configure('Action.TButton', font=('Microsoft YaHei UI', 10), padding=5)
        
        style.configure('Timeline.TFrame', background='#ECF0F1')
        style.configure('Detail.TFrame', background='#F8F9FA')
        style.configure('Header.TFrame', background='#3498DB')
    
    def _create_ui(self):
        self.master.columnconfigure(0, weight=1)
        self.master.rowconfigure(0, weight=0)
        self.master.rowconfigure(1, weight=3)
        self.master.rowconfigure(2, weight=2)
        
        self._create_header()
        self._create_timeline_area()
        self._create_detail_area()
    
    def _create_header(self):
        header_frame = ttk.Frame(self.master, style='Header.TFrame')
        header_frame.grid(row=0, column=0, sticky='ew', padx=5, pady=5)
        header_frame.columnconfigure(1, weight=1)
        
        title_label = ttk.Label(
            header_frame, 
            text="🌌 时空穿梭 - 个人历史档案馆",
            style='Title.TLabel'
        )
        title_label.grid(row=0, column=0, padx=20, pady=15, sticky='w')
        
        nav_frame = ttk.Frame(header_frame)
        nav_frame.grid(row=0, column=1, padx=20, pady=15, sticky='e')
        
        self.prev_year_btn = ttk.Button(
            nav_frame, text="◀◀ 上一年", style='Nav.TButton',
            command=self._go_prev_year
        )
        self.prev_year_btn.pack(side='left', padx=5)
        
        self.prev_btn = ttk.Button(
            nav_frame, text="◀ 前一天", style='Nav.TButton',
            command=self._go_prev_day
        )
        self.prev_btn.pack(side='left', padx=5)
        
        self.date_display = ttk.Label(
            nav_frame, 
            text=self.current_date.strftime("%Y年%m月%d日"),
            style='Date.TLabel'
        )
        self.date_display.pack(side='left', padx=15)
        
        self.next_btn = ttk.Button(
            nav_frame, text="下一天 ▶", style='Nav.TButton',
            command=self._go_next_day
        )
        self.next_btn.pack(side='left', padx=5)
        
        self.next_year_btn = ttk.Button(
            nav_frame, text="下一年 ▶▶", style='Nav.TButton',
            command=self._go_next_year
        )
        self.next_year_btn.pack(side='left', padx=5)
        
        self.today_btn = ttk.Button(
            nav_frame, text="回到今天", style='Action.TButton',
            command=self._go_today
        )
        self.today_btn.pack(side='left', padx=10)
    
    def _create_timeline_area(self):
        timeline_frame = ttk.LabelFrame(
            self.master, 
            text="🌍 时间轴 - 拖动鼠标探索历史",
            padding=10
        )
        timeline_frame.grid(row=1, column=0, sticky='nsew', padx=10, pady=5)
        timeline_frame.columnconfigure(0, weight=1)
        timeline_frame.rowconfigure(0, weight=1)
        
        if HAS_MATPLOTLIB:
            self.fig = Figure(figsize=(12, 5), dpi=100, facecolor='#ECF0F1')
            self.ax = self.fig.add_subplot(111, projection='3d' if True else None)
            self.fig.patch.set_facecolor('#ECF0F1')
            
            self.canvas = FigureCanvasTkAgg(self.fig, master=timeline_frame)
            self.canvas.draw()
            self.canvas.get_tk_widget().pack(fill='both', expand=True)
            
            self.canvas.mpl_connect('button_press_event', self._on_canvas_click)
            self.canvas.mpl_connect('motion_notify_event', self._on_canvas_hover)
            self.canvas.mpl_connect('scroll_event', self._on_canvas_scroll)
        else:
            fallback_label = ttk.Label(
                timeline_frame,
                text="请安装 matplotlib 以启用3D时间轴可视化\n\npip install matplotlib",
                style='Info.TLabel',
                justify='center'
            )
            fallback_label.pack(expand=True)
            
            self.quick_nav_frame = ttk.Frame(timeline_frame)
            self.quick_nav_frame.pack(pady=20)
            
            self._create_simple_date_picker()
    
    def _create_simple_date_picker(self):
        years = list(range(self.min_date.year, self.max_date.year + 1))
        if not years:
            years = [date.today().year]
        
        ttk.Label(self.quick_nav_frame, text="年份:", style='Info.TLabel').pack(side='left', padx=5)
        self.year_var = tk.StringVar(value=str(self.current_date.year))
        self.year_cb = ttk.Combobox(
            self.quick_nav_frame, 
            textvariable=self.year_var,
            values=[str(y) for y in years],
            width=8,
            state='readonly'
        )
        self.year_cb.pack(side='left', padx=5)
        self.year_cb.bind('<<ComboboxSelected>>', self._on_year_change)
        
        months = list(range(1, 13))
        ttk.Label(self.quick_nav_frame, text="月份:", style='Info.TLabel').pack(side='left', padx=5)
        self.month_var = tk.StringVar(value=str(self.current_date.month))
        self.month_cb = ttk.Combobox(
            self.quick_nav_frame,
            textvariable=self.month_var,
            values=[str(m) for m in months],
            width=5,
            state='readonly'
        )
        self.month_cb.pack(side='left', padx=5)
        self.month_cb.bind('<<ComboboxSelected>>', self._on_month_change)
        
        go_btn = ttk.Button(
            self.quick_nav_frame,
            text="跳转",
            command=self._jump_to_selected_date
        )
        go_btn.pack(side='left', padx=10)
    
    def _create_detail_area(self):
        detail_frame = ttk.LabelFrame(
            self.master,
            text="📜 今日回忆 - 多媒体摘要",
            padding=10
        )
        detail_frame.grid(row=2, column=0, sticky='nsew', padx=10, pady=5)
        
        detail_frame.columnconfigure(0, weight=1)
        detail_frame.columnconfigure(1, weight=1)
        detail_frame.columnconfigure(2, weight=1)
        detail_frame.rowconfigure(0, weight=1)
        
        self._create_photo_panel(detail_frame)
        self._create_music_panel(detail_frame)
        self._create_emotion_panel(detail_frame)
    
    def _create_photo_panel(self, parent):
        self.photo_frame = ttk.LabelFrame(parent, text="📷 照片回忆", padding=5)
        self.photo_frame.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
        
        self.photo_canvas = tk.Canvas(
            self.photo_frame, 
            bg='#F8F9FA',
            highlightthickness=1,
            highlightbackground='#BDC3C7'
        )
        self.photo_canvas.pack(fill='both', expand=True)
        
        self.photo_info_label = ttk.Label(
            self.photo_frame,
            text="暂无照片记录",
            style='Info.TLabel'
        )
        self.photo_info_label.pack(pady=5)
    
    def _create_music_panel(self, parent):
        self.music_frame = ttk.LabelFrame(parent, text="🎵 当时听的歌", padding=5)
        self.music_frame.grid(row=0, column=1, sticky='nsew', padx=5, pady=5)
        
        self.music_listbox = tk.Listbox(
            self.music_frame,
            font=('Microsoft YaHei UI', 10),
            bg='#F8F9FA',
            selectbackground='#3498DB',
            activestyle='none'
        )
        self.music_listbox.pack(fill='both', expand=True)
        
        scrollbar = ttk.Scrollbar(self.music_listbox, orient='vertical', command=self.music_listbox.yview)
        self.music_listbox.configure(yscrollcommand=scrollbar.set)
    
    def _create_emotion_panel(self, parent):
        self.emotion_frame = ttk.LabelFrame(parent, text="💭 情绪与天气", padding=5)
        self.emotion_frame.grid(row=0, column=2, sticky='nsew', padx=5, pady=5)
        
        if HAS_MATPLOTLIB:
            self.emotion_fig = Figure(figsize=(4, 3), dpi=80, facecolor='#F8F9FA')
            self.emotion_ax = self.emotion_fig.add_subplot(111)
            self.emotion_fig.patch.set_facecolor('#F8F9FA')
            
            self.emotion_canvas = FigureCanvasTkAgg(self.emotion_fig, master=self.emotion_frame)
            self.emotion_canvas.draw()
            self.emotion_canvas.get_tk_widget().pack(fill='both', expand=True)
        else:
            self.emotion_label = ttk.Label(
                self.emotion_frame,
                text="情绪分析\n\n请安装 matplotlib",
                style='Info.TLabel',
                justify='center'
            )
            self.emotion_label.pack(expand=True)
        
        self.weather_label = ttk.Label(
            self.emotion_frame,
            text="☀️ 天气: 未知",
            style='Emotion.TLabel'
        )
        self.weather_label.pack(pady=5)
    
    def _create_timeline_plot(self):
        if not HAS_MATPLOTLIB:
            return
        
        self.ax.clear()
        self.ax.set_facecolor('#ECF0F1')
        
        self._draw_3d_spiral_timeline()
        
        self.ax.set_xlabel('年份', fontsize=10, labelpad=10)
        self.ax.set_ylabel('月份', fontsize=10, labelpad=10)
        self.ax.set_zlabel('日期', fontsize=10, labelpad=10)
        self.ax.set_title('🌌 时空隧道 - 拖动探索你的记忆', fontsize=14, pad=20)
        
        self.ax.grid(True, alpha=0.3)
        
        self._draw_current_date_marker()
        
        self.canvas.draw()
    
    def _draw_3d_spiral_timeline(self):
        start_date = self.min_date
        end_date = self.max_date
        
        if start_date == end_date:
            start_date = end_date - timedelta(days=365)
            end_date = end_date + timedelta(days=365)
        
        total_days = (end_date - start_date).days
        if total_days < 1:
            total_days = 1
        
        num_points = min(total_days, 365)
        theta = []
        x = []
        y = []
        z = []
        colors = []
        sizes = []
        
        for i in range(num_points):
            day_offset = int(total_days * i / num_points)
            current_point_date = start_date + timedelta(days=day_offset)
            
            angle = (current_point_date.year - start_date.year) * 2 * math.pi
            angle += (current_point_date.month - 1) * (2 * math.pi / 12)
            angle += (current_point_date.day - 1) * (2 * math.pi / 365)
            
            radius = 5 + (current_point_date.year - start_date.year) * 0.5
            
            theta.append(angle)
            x.append(radius * math.cos(angle))
            y.append(radius * math.sin(angle))
            z.append((current_point_date - start_date).days)
            
            summary = self.db.get_daily_summary(current_point_date)
            if summary and summary.emotions:
                color = EmotionColorMapper.blend_emotion_colors(summary.emotions)
                colors.append(color)
                has_data = bool(summary.photos or summary.music or summary.events)
                sizes.append(30 if has_data else 10)
            else:
                colors.append('#BDC3C7')
                sizes.append(10)
        
        self.ax.scatter(
            x, y, z,
            c=colors,
            s=sizes,
            alpha=0.7,
            edgecolors='white',
            linewidths=0.5
        )
        
        for i in range(0, num_points, max(1, num_points // 20)):
            day_offset = int(total_days * i / num_points)
            current_point_date = start_date + timedelta(days=day_offset)
            
            if current_point_date.day == 1:
                angle = (current_point_date.year - start_date.year) * 2 * math.pi
                angle += (current_point_date.month - 1) * (2 * math.pi / 12)
                
                radius = 5 + (current_point_date.year - start_date.year) * 0.5
                
                label_x = radius * 1.2 * math.cos(angle)
                label_y = radius * 1.2 * math.sin(angle)
                label_z = (current_point_date - start_date).days
                
                label_text = current_point_date.strftime("%Y-%m")
                self.ax.text(
                    label_x, label_y, label_z,
                    label_text,
                    fontsize=8,
                    ha='center',
                    va='center',
                    alpha=0.8
                )
        
        self.timeline_start = start_date
        self.timeline_end = end_date
        self.timeline_x = x
        self.timeline_y = y
        self.timeline_z = z
        self.timeline_dates = [
            start_date + timedelta(days=int(total_days * i / num_points))
            for i in range(num_points)
        ]
    
    def _draw_current_date_marker(self):
        if not hasattr(self, 'timeline_start'):
            return
        
        start_date = self.timeline_start
        current_date = self.current_date
        
        angle = (current_date.year - start_date.year) * 2 * math.pi
        angle += (current_date.month - 1) * (2 * math.pi / 12)
        angle += (current_date.day - 1) * (2 * math.pi / 365)
        
        radius = 5 + (current_date.year - start_date.year) * 0.5
        
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        z = (current_date - start_date).days
        
        summary = self.db.get_daily_summary(current_date)
        if summary and summary.emotions:
            color = EmotionColorMapper.blend_emotion_colors(summary.emotions)
        else:
            color = '#E74C3C'
        
        self.ax.scatter(
            [x], [y], [z],
            c=[color],
            s=[150],
            marker='*',
            edgecolors='gold',
            linewidths=2,
            zorder=100
        )
        
        self.ax.text(
            x, y, z + 5,
            current_date.strftime("%Y-%m-%d"),
            fontsize=10,
            fontweight='bold',
            ha='center',
            color=color,
            zorder=101
        )
    
    def _on_canvas_click(self, event):
        if not hasattr(self, 'timeline_dates'):
            return
        
        if event.inaxes != self.ax:
            return
        
        click_x, click_y, click_z = event.xdata, event.ydata, None
        
        if click_x is None or click_y is None:
            return
        
        min_dist = float('inf')
        closest_date = None
        
        for i, (x, y, z, d) in enumerate(zip(
            self.timeline_x, self.timeline_y, self.timeline_z, self.timeline_dates
        )):
            dist = math.sqrt((x - click_x) ** 2 + (y - click_y) ** 2)
            if dist < min_dist:
                min_dist = dist
                closest_date = d
        
        if closest_date and min_dist < 2:
            self._select_date(closest_date)
    
    def _on_canvas_hover(self, event):
        pass
    
    def _on_canvas_scroll(self, event):
        if event.button == 'up':
            self._go_next_day()
        else:
            self._go_prev_day()
    
    def _select_date(self, selected_date: date):
        self.selected_date = selected_date
        self.current_date = selected_date
        self._update_date_display()
        self._load_date_details()
        
        if HAS_MATPLOTLIB:
            self._create_timeline_plot()
    
    def _update_date_display(self):
        self.date_display.config(text=self.current_date.strftime("%Y年%m月%d日"))
    
    def _load_date_details(self):
        summary = self.db.get_daily_summary(self.current_date)
        
        if summary is None:
            photos = self.db.get_photos_by_date(self.current_date)
            music = self.db.get_music_records_by_date(self.current_date)
            events = self.db.get_events_by_date(self.current_date)
            
            summary = DailySummary(
                date=self.current_date,
                photos=photos,
                music=music,
                events=events
            )
        
        self._update_photo_panel(summary)
        self._update_music_panel(summary)
        self._update_emotion_panel(summary)
    
    def _update_photo_panel(self, summary: DailySummary):
        self.photo_canvas.delete('all')
        
        photos = summary.photos if summary.photos else []
        
        if not photos:
            self.photo_info_label.config(text="暂无照片记录")
            return
        
        self.photo_info_label.config(text=f"共 {len(photos)} 张照片")
        
        canvas_width = self.photo_canvas.winfo_width()
        canvas_height = self.photo_canvas.winfo_height()
        
        if canvas_width < 10:
            canvas_width = 300
            canvas_height = 200
        
        thumb_size = min(100, canvas_width // 4)
        
        x_start = 10
        y_start = 10
        x = x_start
        y = y_start
        spacing = 10
        
        for i, photo in enumerate(photos[:8]):
            if HAS_PIL and Path(photo.file_path).exists():
                try:
                    img = Image.open(photo.file_path)
                    img.thumbnail((thumb_size, thumb_size))
                    
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    photo_img = ImageTk.PhotoImage(img)
                    
                    self.photo_canvas.create_image(
                        x + thumb_size // 2, 
                        y + thumb_size // 2,
                        image=photo_img,
                        anchor='center'
                    )
                    
                    self.photo_canvas.create_text(
                        x + thumb_size // 2,
                        y + thumb_size + 15,
                        text=photo.filename[:15] + '...' if len(photo.filename) > 15 else photo.filename,
                        font=('Microsoft YaHei UI', 8),
                        anchor='center'
                    )
                    
                    if not hasattr(self, '_photo_images'):
                        self._photo_images = []
                    self._photo_images.append(photo_img)
                    
                except Exception as e:
                    self.photo_canvas.create_rectangle(
                        x, y, x + thumb_size, y + thumb_size,
                        fill='#ECF0F1', outline='#BDC3C7'
                    )
                    self.photo_canvas.create_text(
                        x + thumb_size // 2, y + thumb_size // 2,
                        text="📷", font=('Arial', 20), anchor='center'
                    )
            else:
                self.photo_canvas.create_rectangle(
                    x, y, x + thumb_size, y + thumb_size,
                    fill='#ECF0F1', outline='#BDC3C7'
                )
                self.photo_canvas.create_text(
                    x + thumb_size // 2, y + thumb_size // 2,
                    text="📷", font=('Arial', 20), anchor='center'
                )
            
            x += thumb_size + spacing
            if x + thumb_size > canvas_width - 20:
                x = x_start
                y += thumb_size + 40
    
    def _update_music_panel(self, summary: DailySummary):
        self.music_listbox.delete(0, tk.END)
        
        music = summary.music if summary.music else []
        
        if not music:
            self.music_listbox.insert(tk.END, "  暂无音乐记录")
            return
        
        for record in music:
            display_text = f"  🎵 {record.title} - {record.artist}"
            if record.album:
                display_text += f" ({record.album})"
            self.music_listbox.insert(tk.END, display_text)
    
    def _update_emotion_panel(self, summary: DailySummary):
        if not HAS_MATPLOTLIB:
            weather_text = "☀️ 天气: "
            if summary.weather:
                weather_emoji = {
                    WeatherCondition.SUNNY: '☀️',
                    WeatherCondition.CLOUDY: '☁️',
                    WeatherCondition.RAINY: '🌧️',
                    WeatherCondition.SNOWY: '❄️',
                    WeatherCondition.STORMY: '⛈️',
                    WeatherCondition.FOGGY: '🌫️',
                    WeatherCondition.WINDY: '💨',
                    WeatherCondition.UNKNOWN: '❓'
                }.get(summary.weather, '❓')
                weather_text += f"{weather_emoji} {summary.weather.value}"
            else:
                weather_text += "未知"
            
            self.weather_label.config(text=weather_text)
            return
        
        self.emotion_ax.clear()
        
        emotions = summary.emotions if summary.emotions else {}
        
        if emotions:
            labels = []
            sizes = []
            colors = []
            
            for emotion, score in sorted(emotions.items(), key=lambda x: x[1], reverse=True):
                if score > 0.05:
                    labels.append(emotion.value)
                    sizes.append(score)
                    colors.append(EmotionColorMapper.get_emotion_color(emotion))
            
            if sizes:
                self.emotion_ax.pie(
                    sizes,
                    labels=labels,
                    colors=colors,
                    autopct='%1.1f%%',
                    startangle=90,
                    textprops={'fontsize': 9, 'fontfamily': 'Microsoft YaHei UI'}
                )
                self.emotion_ax.set_title('情绪分布', fontsize=12, fontweight='bold')
            else:
                self.emotion_ax.text(
                    0.5, 0.5,
                    '暂无情绪分析数据',
                    ha='center', va='center',
                    fontsize=11,
                    transform=self.emotion_ax.transAxes
                )
        else:
            self.emotion_ax.text(
                0.5, 0.5,
                '暂无情绪分析数据',
                ha='center', va='center',
                fontsize=11,
                transform=self.emotion_ax.transAxes
            )
        
        self.emotion_ax.axis('equal')
        
        weather_text = "☀️ 天气: "
        if summary.weather:
            weather_emoji = {
                WeatherCondition.SUNNY: '☀️',
                WeatherCondition.CLOUDY: '☁️',
                WeatherCondition.RAINY: '🌧️',
                WeatherCondition.SNOWY: '❄️',
                WeatherCondition.STORMY: '⛈️',
                WeatherCondition.FOGGY: '🌫️',
                WeatherCondition.WINDY: '💨',
                WeatherCondition.UNKNOWN: '❓'
            }.get(summary.weather, '❓')
            weather_text += f"{weather_emoji} {summary.weather.value}"
        else:
            weather_text += "未知"
        
        self.weather_label.config(text=weather_text)
        
        self.emotion_canvas.draw()
    
    def _go_prev_year(self):
        try:
            self.current_date = self.current_date.replace(year=self.current_date.year - 1)
        except ValueError:
            self.current_date = self.current_date - timedelta(days=365)
        
        self._update_date_display()
        self._load_date_details()
        if HAS_MATPLOTLIB:
            self._create_timeline_plot()
    
    def _go_next_year(self):
        try:
            self.current_date = self.current_date.replace(year=self.current_date.year + 1)
        except ValueError:
            self.current_date = self.current_date + timedelta(days=365)
        
        self._update_date_display()
        self._load_date_details()
        if HAS_MATPLOTLIB:
            self._create_timeline_plot()
    
    def _go_prev_day(self):
        self.current_date = self.current_date - timedelta(days=1)
        self._update_date_display()
        self._load_date_details()
        if HAS_MATPLOTLIB:
            self._create_timeline_plot()
    
    def _go_next_day(self):
        self.current_date = self.current_date + timedelta(days=1)
        self._update_date_display()
        self._load_date_details()
        if HAS_MATPLOTLIB:
            self._create_timeline_plot()
    
    def _go_today(self):
        self.current_date = date.today()
        self._update_date_display()
        self._load_date_details()
        if HAS_MATPLOTLIB:
            self._create_timeline_plot()
    
    def _on_year_change(self, event=None):
        pass
    
    def _on_month_change(self, event=None):
        pass
    
    def _jump_to_selected_date(self):
        try:
            year = int(self.year_var.get())
            month = int(self.month_var.get())
            day = min(self.current_date.day, 28)
            
            self.current_date = date(year, month, day)
            self._update_date_display()
            self._load_date_details()
        except ValueError:
            messagebox.showerror("错误", "无效的日期")
    
    def run(self):
        self._load_date_details()
        self.master.mainloop()
