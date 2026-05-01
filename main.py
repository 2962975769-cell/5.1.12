#!/usr/bin/env python3
"""
沉浸式个人历史档案馆 - 主程序入口

打破传统日记的线性束缚，构建一个具有情感温度的数字化记忆宫殿。

功能特性：
- 自动抓取数字足迹（照片元数据、音乐播放记录、日历行程）
- NLP情绪分析与关键词提取
- 3D时空穿梭时间轴
- 多媒体回忆摘要生成

作者：沉浸式个人历史档案馆团队
"""

import sys
import os
from pathlib import Path
from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Any
import argparse
import tkinter as tk
from tkinter import messagebox, filedialog

sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from src.utils import PhotoData, MusicRecord, CalendarEvent, DailySummary, WeatherCondition
from src.data_capture.photo_extractor import PhotoExtractor
from src.data_capture.music_extractor import MusicExtractor
from src.data_capture.calendar_extractor import CalendarExtractor
from src.data_storage.database import MemoryArchiveDB
from src.visualizer.timeline_visualizer import TimelineVisualizer
from src.summary_generator.summary_generator import SummaryGenerator


class MemoryArchiveApp:
    def __init__(self):
        self.db = MemoryArchiveDB(Config.DB_PATH)
        self.photo_extractor = PhotoExtractor(Config.PHOTO_DIRS)
        self.music_extractor = MusicExtractor(Config.MUSIC_APPS)
        self.calendar_extractor = CalendarExtractor(Config.CALENDAR_SOURCES)
        self.summary_generator = SummaryGenerator(
            language=Config.NLP_CONFIG["language"],
            template_type=Config.DAILY_SUMMARY["template"]
        )
        
        self.root: Optional[tk.Tk] = None
        self.visualizer: Optional[TimelineVisualizer] = None
    
    def scan_all_data(self) -> Dict[str, int]:
        print("=" * 50)
        print("开始扫描数字足迹...")
        print("=" * 50)
        
        results = {
            "photos": 0,
            "music": 0,
            "events": 0
        }
        
        print("\n[1/3] 扫描照片...")
        photos = self.photo_extractor.extract_all_photos()
        if photos:
            count = self.db.save_photos(photos)
            results["photos"] = count
            print(f"  发现并保存了 {count} 张照片")
        else:
            print("  未发现照片")
        
        print("\n[2/3] 扫描音乐播放记录...")
        music_records = self.music_extractor.extract_all_records()
        if music_records:
            count = self.db.save_music_records(music_records)
            results["music"] = count
            print(f"  发现并保存了 {count} 条音乐记录")
        else:
            print("  未发现音乐记录")
        
        print("\n[3/3] 扫描日历行程...")
        events = self.calendar_extractor.extract_all_events()
        if events:
            count = self.db.save_calendar_events(events)
            results["events"] = count
            print(f"  发现并保存了 {count} 条日历事件")
        else:
            print("  未发现日历事件")
        
        print("\n" + "=" * 50)
        print("扫描完成！")
        print(f"  照片: {results['photos']} 张")
        print(f"  音乐: {results['music']} 条")
        print(f"  日历: {results['events']} 条")
        print("=" * 50)
        
        return results
    
    def generate_daily_summary(self, target_date: date = None) -> Optional[DailySummary]:
        if target_date is None:
            target_date = date.today()
        
        print(f"\n正在生成 {target_date} 的回忆摘要...")
        
        photos = self.db.get_photos_by_date(target_date)
        music = self.db.get_music_records_by_date(target_date)
        events = self.db.get_events_by_date(target_date)
        
        if not photos and not music and not events:
            print(f"  {target_date} 没有找到任何数据")
            return None
        
        summary = self.summary_generator.generate_summary(
            target_date=target_date,
            photos=photos,
            music=music,
            events=events
        )
        
        self.db.save_daily_summary(summary)
        
        print("\n" + "-" * 50)
        print(summary.generated_text)
        print("-" * 50)
        
        return summary
    
    def generate_date_range_summaries(self, start_date: date, end_date: date) -> int:
        print(f"\n生成从 {start_date} 到 {end_date} 的回忆摘要...")
        
        count = 0
        current_date = start_date
        
        while current_date <= end_date:
            summary = self.generate_daily_summary(current_date)
            if summary:
                count += 1
            current_date += timedelta(days=1)
        
        print(f"\n共生成了 {count} 天的回忆摘要")
        return count
    
    def launch_visualizer(self):
        print("\n启动时空穿梭可视化界面...")
        
        self.root = tk.Tk()
        self.visualizer = TimelineVisualizer(self.db, self.root)
        self.visualizer.run()
    
    def add_photo_directory(self, directory: str):
        dir_path = Path(directory)
        if not dir_path.exists() or not dir_path.is_dir():
            print(f"错误: 目录不存在或不是有效目录: {directory}")
            return False
        
        self.photo_extractor.add_photo_directory(dir_path)
        print(f"已添加照片目录: {directory}")
        return True
    
    def show_statistics(self):
        print("\n" + "=" * 50)
        print("档案馆统计信息")
        print("=" * 50)
        
        photos = self.db.get_all_photos()
        print(f"\n照片总数: {len(photos)}")
        
        if photos:
            dates = [p.capture_time.date() for p in photos if p.capture_time]
            if dates:
                print(f"  最早照片: {min(dates)}")
                print(f"  最新照片: {max(dates)}")
            
            locations = [p.location.city for p in photos if p.location and p.location.city]
            if locations:
                unique_locations = set(locations)
                print(f"  拍摄地点: {len(unique_locations)} 个城市")
        
        min_date, max_date = self.db.get_date_range()
        print(f"\n数据时间范围: {min_date} 到 {max_date}")
        
        print("\n" + "=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="沉浸式个人历史档案馆 - 构建你的数字化记忆宫殿",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python main.py scan                    # 扫描所有数字足迹
  python main.py summary --date 2024-01-15  # 生成指定日期的摘要
  python main.py visualize               # 启动可视化界面
  python main.py stats                   # 显示统计信息
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    scan_parser = subparsers.add_parser("scan", help="扫描所有数字足迹")
    scan_parser.add_argument("--photos-only", action="store_true", help="只扫描照片")
    scan_parser.add_argument("--music-only", action="store_true", help="只扫描音乐")
    scan_parser.add_argument("--calendar-only", action="store_true", help="只扫描日历")
    
    summary_parser = subparsers.add_parser("summary", help="生成回忆摘要")
    summary_parser.add_argument("--date", type=str, help="指定日期 (格式: YYYY-MM-DD)")
    summary_parser.add_argument("--start-date", type=str, help="开始日期")
    summary_parser.add_argument("--end-date", type=str, help="结束日期")
    summary_parser.add_argument("--template", type=str, choices=["detailed", "narrative"], 
                                default="detailed", help="摘要模板类型")
    
    visualize_parser = subparsers.add_parser("visualize", help="启动可视化界面")
    
    stats_parser = subparsers.add_parser("stats", help="显示统计信息")
    
    add_parser = subparsers.add_parser("add", help="添加数据源")
    add_parser.add_argument("--photo-dir", type=str, help="添加照片目录")
    
    args = parser.parse_args()
    
    app = MemoryArchiveApp()
    
    if args.command == "scan":
        app.scan_all_data()
    
    elif args.command == "summary":
        if args.template:
            app.summary_generator.set_template(args.template)
        
        if args.start_date and args.end_date:
            try:
                start_date = date.fromisoformat(args.start_date)
                end_date = date.fromisoformat(args.end_date)
                app.generate_date_range_summaries(start_date, end_date)
            except ValueError as e:
                print(f"日期格式错误: {e}")
                sys.exit(1)
        else:
            target_date = None
            if args.date:
                try:
                    target_date = date.fromisoformat(args.date)
                except ValueError as e:
                    print(f"日期格式错误: {e}")
                    sys.exit(1)
            
            app.generate_daily_summary(target_date)
    
    elif args.command == "visualize":
        app.launch_visualizer()
    
    elif args.command == "stats":
        app.show_statistics()
    
    elif args.command == "add":
        if args.photo_dir:
            app.add_photo_directory(args.photo_dir)
    
    else:
        print("=" * 60)
        print("🌌 沉浸式个人历史档案馆")
        print("=" * 60)
        print("\n欢迎来到你的数字化记忆宫殿！")
        print("\n可用命令:")
        print("  python main.py scan      - 扫描所有数字足迹")
        print("  python main.py summary   - 生成回忆摘要")
        print("  python main.py visualize - 启动时空穿梭可视化")
        print("  python main.py stats     - 显示统计信息")
        print("\n使用 -h 参数查看详细帮助")
        print("  例如: python main.py scan -h")
        print("\n" + "=" * 60)
        
        print("\n是否启动可视化界面？(y/n)")
        try:
            choice = input().strip().lower()
            if choice == 'y' or choice == 'yes':
                app.launch_visualizer()
        except KeyboardInterrupt:
            print("\n再见！")


if __name__ == "__main__":
    main()
