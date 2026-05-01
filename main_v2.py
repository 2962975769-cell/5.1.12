#!/usr/bin/env python3
"""
沉浸式个人历史档案馆 - 重构版主程序入口

架构改进：
- 服务层架构：业务逻辑与UI分离
- 统一异常处理：用户友好的错误消息
- 集中式配置：所有常量在 core/constants.py 管理

核心服务：
- PhotoService: 照片数据管理
- MusicService: 音乐记录管理
- CalendarService: 日历事件管理
- SummaryService: 摘要生成与格式化
- TimelineService: 时间轴数据计算
- DataCaptureService: 数据扫描与采集
"""

import sys
import os
from pathlib import Path
from datetime import date, datetime, timedelta
from typing import Optional, Dict, List, Any
import argparse
import logging

sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from src.core.constants import MESSAGES, NLP, TemplateType
from src.core.exceptions import (
    error_handler, MemoryArchiveBaseError,
    DatabaseError, ValidationError, FileNotFoundError,
    MissingDependencyError
)
from src.data_storage.database import MemoryArchiveDB
from src.services.photo_service import PhotoService
from src.services.music_service import MusicService
from src.services.calendar_service import CalendarService
from src.services.summary_service import SummaryService, DataCaptureService
from src.services.timeline_service import TimelineService


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("memory_archive")


class MemoryArchiveAppV2:
    def __init__(self, db_path: Path = None):
        self._db_path = db_path or Config.DB_PATH
        self._db: Optional[MemoryArchiveDB] = None
        self._services: Dict[str, Any] = {}
    
    def _init_database(self) -> bool:
        try:
            self._db = MemoryArchiveDB(self._db_path)
            return True
        except Exception as e:
            error_handler.handle_exception(e, "初始化数据库")
            return False
    
    def _init_services(self):
        if self._db is None:
            raise RuntimeError("数据库未初始化")
        
        self._services = {
            "photo": PhotoService(self._db, Config.PHOTO_DIRS),
            "music": MusicService(self._db, Config.MUSIC_APPS),
            "calendar": CalendarService(self._db, Config.CALENDAR_SOURCES),
            "summary": SummaryService(
                self._db,
                language=Config.NLP_CONFIG["language"],
                template_type=Config.DAILY_SUMMARY["template"]
            ),
            "timeline": TimelineService(self._db),
        }
        
        self._services["data_capture"] = DataCaptureService(
            self._db,
            photo_dirs=Config.PHOTO_DIRS,
            music_config=Config.MUSIC_APPS,
            calendar_config=Config.CALENDAR_SOURCES
        )
    
    def _get_service(self, name: str) -> Any:
        return self._services.get(name)
    
    def initialize(self) -> bool:
        if not self._init_database():
            return False
        
        try:
            self._init_services()
            return True
        except Exception as e:
            error_handler.handle_exception(e, "初始化服务")
            return False
    
    def scan_all_data(self) -> Dict[str, int]:
        logger.info("开始扫描数字足迹...")
        
        capture_service = self._get_service("data_capture")
        if capture_service is None:
            logger.error("数据采集服务未初始化")
            return {"photos": 0, "music": 0, "events": 0}
        
        result = capture_service.scan_all()
        
        if result.success:
            data = result.unwrap()
            logger.info(f"扫描完成: 照片 {data.get('photos', 0)} 张, "
                       f"音乐 {data.get('music', 0)} 条, "
                       f"日历 {data.get('events', 0)} 条")
            return data
        else:
            logger.error(f"扫描失败: {result.user_message}")
            return {"photos": 0, "music": 0, "events": 0}
    
    def generate_daily_summary(self, target_date: date = None) -> Optional[Dict[str, Any]]:
        if target_date is None:
            target_date = date.today()
        
        logger.info(f"正在生成 {target_date} 的回忆摘要...")
        
        summary_service = self._get_service("summary")
        if summary_service is None:
            logger.error("摘要服务未初始化")
            return None
        
        result = summary_service.generate_summary(target_date)
        
        if not result.success:
            logger.error(f"生成摘要失败: {result.user_message}")
            return None
        
        summary = result.unwrap()
        
        display_result = summary_service.get_summary_display_data(summary)
        
        if display_result.success:
            display_data = display_result.unwrap()
            self._print_summary(display_data)
            return display_data
        else:
            logger.error(f"格式化摘要失败: {display_result.user_message}")
            return None
    
    def _print_summary(self, display_data: Dict[str, Any]):
        print("\n" + "=" * 60)
        print(f"📅 {display_data.get('date_str', '未知日期')} 的回忆")
        print("=" * 60)
        
        weather = display_data.get("weather", {})
        if weather.get("available"):
            print(f"\n🌤️ 天气: {weather.get('emoji', '❓')} {weather.get('display_text', '未知')}")
        
        photos = display_data.get("photos", [])
        if photos:
            print(f"\n📷 照片回忆 ({len(photos)} 张):")
            print("-" * 40)
            for i, photo in enumerate(photos[:5], 1):
                print(f"  {i}. {photo.get('filename', '未知文件')}")
                if photo.get('capture_time_str'):
                    print(f"     时间: {photo['capture_time_str']}")
                if photo.get('has_location'):
                    print(f"     地点: {photo.get('location', '未知')}")
        
        music = display_data.get("music", [])
        if music:
            print(f"\n🎵 当时听的歌 ({len(music)} 首):")
            print("-" * 40)
            for i, record in enumerate(music[:5], 1):
                print(f"  {i}. {record.get('display_text', '未知曲目')}")
        
        emotions = display_data.get("emotions", {})
        if emotions.get("available"):
            dominant = emotions.get("dominant")
            if dominant:
                print(f"\n💭 主导情绪: {dominant.get('emoji', '❓')} "
                     f"{dominant.get('name', '未知')} ({dominant.get('score_percent', '0%')})")
        
        keywords = display_data.get("keywords", [])
        if keywords:
            print(f"\n🔑 关键词: {' '.join(f'#{k}' for k in keywords[:8])}")
        
        print("\n" + "=" * 60 + "\n")
    
    def generate_date_range_summaries(
        self,
        start_date: date,
        end_date: date
    ) -> List[Dict[str, Any]]:
        logger.info(f"生成从 {start_date} 到 {end_date} 的回忆摘要...")
        
        summary_service = self._get_service("summary")
        if summary_service is None:
            logger.error("摘要服务未初始化")
            return []
        
        result = summary_service.generate_date_range_summaries(start_date, end_date)
        
        if result.success:
            summaries = result.unwrap()
            logger.info(f"共生成了 {len(summaries)} 天的回忆摘要")
            return summaries
        else:
            logger.error(f"生成摘要失败: {result.user_message}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        logger.info("正在获取统计信息...")
        
        stats = {
            "photos": {},
            "music": {},
            "timeline": {}
        }
        
        photo_service = self._get_service("photo")
        if photo_service:
            result = photo_service.get_statistics()
            if result.success:
                stats["photos"] = result.unwrap()
        
        music_service = self._get_service("music")
        if music_service:
            result = music_service.get_statistics()
            if result.success:
                stats["music"] = result.unwrap()
        
        timeline_service = self._get_service("timeline")
        if timeline_service:
            result = timeline_service.get_statistics()
            if result.success:
                stats["timeline"] = result.unwrap()
        
        self._print_statistics(stats)
        return stats
    
    def _print_statistics(self, stats: Dict[str, Any]):
        print("\n" + "=" * 60)
        print("📊 档案馆统计信息")
        print("=" * 60)
        
        photo_stats = stats.get("photos", {})
        if photo_stats:
            print(f"\n📷 照片统计:")
            print(f"  总数量: {photo_stats.get('total_count', 0)} 张")
            
            date_range = photo_stats.get("date_range")
            if date_range:
                print(f"  时间范围: {date_range[0]} 到 {date_range[1]}")
            
            cities = photo_stats.get("cities", [])
            if cities:
                print(f"  拍摄城市: {len(cities)} 个")
            
            cameras = photo_stats.get("camera_models", [])
            if cameras:
                print(f"  使用相机: {len(cameras)} 种")
        
        music_stats = stats.get("music", {})
        if music_stats:
            print(f"\n🎵 音乐统计:")
            print(f"  总记录: {music_stats.get('total_count', 0)} 条")
            print(f"  歌手数量: {music_stats.get('unique_artist_count', 0)} 位")
        
        timeline_stats = stats.get("timeline", {})
        date_range = timeline_stats.get("date_range", {})
        if date_range:
            print(f"\n🌌 时间轴范围:")
            print(f"  开始: {date_range.get('start_str', '未知')}")
            print(f"  结束: {date_range.get('end_str', '未知')}")
            print(f"  总天数: {date_range.get('total_days', 0)} 天")
        
        print("\n" + "=" * 60 + "\n")
    
    def launch_visualizer(self):
        logger.info("启动时空穿梭可视化界面...")
        
        timeline_service = self._get_service("timeline")
        if timeline_service is None:
            logger.error("时间轴服务未初始化")
            return
        
        try:
            import tkinter as tk
            from src.visualizer.timeline_visualizer_v2 import TimelineVisualizerV2
            
            root = tk.Tk()
            visualizer = TimelineVisualizerV2(
                timeline_service=timeline_service,
                master=root,
                on_error=self._visualizer_error_handler
            )
            visualizer.run()
            
        except ImportError as e:
            error = MissingDependencyError(
                package_name="matplotlib",
                feature_name="3D时间轴可视化",
                inner_exception=e
            )
            logger.error(str(error))
            print(f"\n❌ {error.get_user_friendly_message()}")
        except Exception as e:
            error_handler.handle_exception(e, "启动可视化器")
    
    def _visualizer_error_handler(self, user_message: str, error_details: str):
        logger.error(f"可视化器错误: {error_details}")
        print(f"\n❌ {user_message}")
    
    def add_photo_directory(self, directory: str) -> bool:
        dir_path = Path(directory)
        
        if not dir_path.exists():
            logger.error(f"目录不存在: {directory}")
            return False
        
        if not dir_path.is_dir():
            logger.error(f"路径不是目录: {directory}")
            return False
        
        photo_service = self._get_service("photo")
        if photo_service is None:
            logger.error("照片服务未初始化")
            return False
        
        result = photo_service.add_photo_directory(dir_path)
        
        if result.success:
            logger.info(f"已添加照片目录: {directory}")
            return True
        else:
            logger.error(f"添加目录失败: {result.user_message}")
            return False


def _parse_date(date_str: str) -> date:
    try:
        return date.fromisoformat(date_str)
    except ValueError:
        raise ValidationError(
            message=f"无效的日期格式: {date_str}",
            field="date",
            value=date_str
        )


def main():
    parser = argparse.ArgumentParser(
        description="沉浸式个人历史档案馆 - 构建你的数字化记忆宫殿",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python main_v2.py scan                     # 扫描所有数字足迹
  python main_v2.py summary --date 2024-01-15  # 生成指定日期的摘要
  python main_v2.py visualize                # 启动可视化界面
  python main_v2.py stats                    # 显示统计信息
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
    summary_parser.add_argument(
        "--template",
        type=str,
        choices=["detailed", "narrative"],
        default="detailed",
        help="摘要模板类型"
    )
    
    visualize_parser = subparsers.add_parser("visualize", help="启动可视化界面")
    
    stats_parser = subparsers.add_parser("stats", help="显示统计信息")
    
    add_parser = subparsers.add_parser("add", help="添加数据源")
    add_parser.add_argument("--photo-dir", type=str, required=True, help="添加照片目录")
    
    args = parser.parse_args()
    
    app = MemoryArchiveAppV2()
    
    if not app.initialize():
        print("\n❌ 初始化失败，请检查配置")
        sys.exit(1)
    
    if args.command == "scan":
        app.scan_all_data()
    
    elif args.command == "summary":
        try:
            if args.start_date and args.end_date:
                start_date = _parse_date(args.start_date)
                end_date = _parse_date(args.end_date)
                
                if start_date > end_date:
                    raise ValidationError(
                        message="开始日期必须早于结束日期",
                        field="date_range"
                    )
                
                if args.template:
                    summary_service = app._get_service("summary")
                    if summary_service:
                        summary_service.set_template(args.template)
                
                app.generate_date_range_summaries(start_date, end_date)
            else:
                target_date = None
                if args.date:
                    target_date = _parse_date(args.date)
                
                if args.template:
                    summary_service = app._get_service("summary")
                    if summary_service:
                        summary_service.set_template(args.template)
                
                app.generate_daily_summary(target_date)
                
        except ValidationError as e:
            print(f"\n❌ {e.get_user_friendly_message()}")
            sys.exit(1)
    
    elif args.command == "visualize":
        app.launch_visualizer()
    
    elif args.command == "stats":
        app.get_statistics()
    
    elif args.command == "add":
        if args.photo_dir:
            app.add_photo_directory(args.photo_dir)
    
    else:
        print("\n" + "=" * 60)
        print("🌌 沉浸式个人历史档案馆")
        print("=" * 60)
        print("\n欢迎来到你的数字化记忆宫殿！")
        print("\n可用命令:")
        print("  python main_v2.py scan      - 扫描所有数字足迹")
        print("  python main_v2.py summary   - 生成回忆摘要")
        print("  python main_v2.py visualize - 启动时空穿梭可视化")
        print("  python main_v2.py stats     - 显示统计信息")
        print("\n使用 -h 参数查看详细帮助")
        print("  例如: python main_v2.py scan -h")
        print("\n" + "=" * 60)
        
        print("\n是否启动可视化界面？(y/n)")
        try:
            choice = input().strip().lower()
            if choice in ['y', 'yes', '是']:
                app.launch_visualizer()
        except KeyboardInterrupt:
            print("\n再见！")


if __name__ == "__main__":
    main()
