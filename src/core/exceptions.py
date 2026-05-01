from typing import Optional, Dict, Any
from enum import Enum, auto
import logging
from datetime import datetime


class ErrorSeverity(Enum):
    LOW = auto()
    MEDIUM = auto()
    HIGH = auto()
    CRITICAL = auto()


class ErrorCategory(Enum):
    DATABASE = "数据库错误"
    FILE_IO = "文件操作错误"
    NETWORK = "网络错误"
    CONFIGURATION = "配置错误"
    VALIDATION = "数据验证错误"
    NLP_ANALYSIS = "NLP分析错误"
    VISUALIZATION = "可视化错误"
    EXTRACTION = "数据提取错误"
    UNKNOWN = "未知错误"


class MemoryArchiveBaseError(Exception):
    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        self.message = message
        self.category = category
        self.severity = severity
        self.details = details or {}
        self.inner_exception = inner_exception
        self.timestamp = datetime.now()
        
        super().__init__(self._format_message())
    
    def _format_message(self) -> str:
        parts = [f"[{self.category.value}] {self.message}"]
        
        if self.details:
            detail_str = ", ".join(f"{k}: {v}" for k, v in self.details.items())
            parts.append(f"({detail_str})")
        
        if self.inner_exception:
            parts.append(f"\n原始错误: {str(self.inner_exception)}")
        
        return "\n".join(parts)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message,
            "category": self.category.value,
            "severity": self.severity.name,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
            "inner_exception": str(self.inner_exception) if self.inner_exception else None
        }
    
    def get_user_friendly_message(self) -> str:
        return self.message


class DatabaseError(MemoryArchiveBaseError):
    def __init__(
        self,
        message: str = "数据库操作失败",
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=message,
            category=ErrorCategory.DATABASE,
            severity=ErrorSeverity.HIGH,
            details=details,
            inner_exception=inner_exception
        )
    
    def get_user_friendly_message(self) -> str:
        return "数据访问出现问题，请检查数据库状态后重试。"


class DatabaseConnectionError(DatabaseError):
    def __init__(
        self,
        db_path: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"无法连接到数据库: {db_path}",
            details={"db_path": db_path},
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.CRITICAL
    
    def get_user_friendly_message(self) -> str:
        return "无法连接到数据存储，请检查文件权限和磁盘空间。"


class DatabaseQueryError(DatabaseError):
    def __init__(
        self,
        query: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message="数据查询执行失败",
            details={"query": query[:100] if len(query) > 100 else query},
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.MEDIUM


class FileIOError(MemoryArchiveBaseError):
    def __init__(
        self,
        message: str = "文件操作失败",
        file_path: Optional[str] = None,
        operation: str = "read",
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        full_details = details or {}
        if file_path:
            full_details["file_path"] = file_path
        full_details["operation"] = operation
        
        super().__init__(
            message=message,
            category=ErrorCategory.FILE_IO,
            severity=ErrorSeverity.MEDIUM,
            details=full_details,
            inner_exception=inner_exception
        )


class FileNotFoundError(FileIOError):
    def __init__(
        self,
        file_path: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"文件不存在: {file_path}",
            file_path=file_path,
            operation="read",
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.LOW
    
    def get_user_friendly_message(self) -> str:
        return f"无法找到指定的文件，请确认路径是否正确。"


class FilePermissionError(FileIOError):
    def __init__(
        self,
        file_path: str,
        operation: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"没有权限{operation}文件: {file_path}",
            file_path=file_path,
            operation=operation,
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.HIGH


class ImageReadError(FileIOError):
    def __init__(
        self,
        file_path: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"无法读取图像文件: {file_path}",
            file_path=file_path,
            operation="read",
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.LOW


class NetworkError(MemoryArchiveBaseError):
    def __init__(
        self,
        message: str = "网络请求失败",
        url: Optional[str] = None,
        status_code: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        full_details = details or {}
        if url:
            full_details["url"] = url
        if status_code:
            full_details["status_code"] = status_code
        
        super().__init__(
            message=message,
            category=ErrorCategory.NETWORK,
            severity=ErrorSeverity.MEDIUM,
            details=full_details,
            inner_exception=inner_exception
        )


class APIError(NetworkError):
    def __init__(
        self,
        api_name: str,
        message: str,
        status_code: Optional[int] = None,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"{api_name} API错误: {message}",
            status_code=status_code,
            details={"api_name": api_name},
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.HIGH


class ValidationError(MemoryArchiveBaseError):
    def __init__(
        self,
        message: str = "数据验证失败",
        field: Optional[str] = None,
        value: Optional[Any] = None,
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        full_details = details or {}
        if field:
            full_details["field"] = field
        if value is not None:
            full_details["value"] = str(value)[:50]
        
        super().__init__(
            message=message,
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.LOW,
            details=full_details,
            inner_exception=inner_exception
        )


class DateFormatError(ValidationError):
    def __init__(
        self,
        date_str: str,
        expected_format: str = "YYYY-MM-DD",
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"日期格式错误: '{date_str}'，期望格式: {expected_format}",
            field="date",
            value=date_str,
            details={"expected_format": expected_format},
            inner_exception=inner_exception
        )


class InvalidDateRangeError(ValidationError):
    def __init__(
        self,
        start_date: str,
        end_date: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"日期范围无效: 开始日期({start_date})必须早于结束日期({end_date})",
            details={"start_date": start_date, "end_date": end_date},
            inner_exception=inner_exception
        )


class NLPAnalysisError(MemoryArchiveBaseError):
    def __init__(
        self,
        message: str = "NLP分析失败",
        analysis_type: str = "unknown",
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        full_details = details or {}
        full_details["analysis_type"] = analysis_type
        
        super().__init__(
            message=message,
            category=ErrorCategory.NLP_ANALYSIS,
            severity=ErrorSeverity.MEDIUM,
            details=full_details,
            inner_exception=inner_exception
        )


class ModelLoadError(NLPAnalysisError):
    def __init__(
        self,
        model_name: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"无法加载NLP模型: {model_name}",
            analysis_type="model_load",
            details={"model_name": model_name},
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.HIGH


class EmptyTextError(NLPAnalysisError):
    def __init__(
        self,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message="输入文本为空，无法进行分析",
            analysis_type="text_analysis",
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.LOW


class VisualizationError(MemoryArchiveBaseError):
    def __init__(
        self,
        message: str = "可视化渲染失败",
        viz_type: str = "unknown",
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        full_details = details or {}
        full_details["visualization_type"] = viz_type
        
        super().__init__(
            message=message,
            category=ErrorCategory.VISUALIZATION,
            severity=ErrorSeverity.MEDIUM,
            details=full_details,
            inner_exception=inner_exception
        )


class MissingDependencyError(MemoryArchiveBaseError):
    def __init__(
        self,
        package_name: str,
        feature_name: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"缺少依赖包 '{package_name}'，无法使用{feature_name}功能",
            category=ErrorCategory.CONFIGURATION,
            severity=ErrorSeverity.MEDIUM,
            details={
                "package_name": package_name,
                "feature_name": feature_name,
                "install_command": f"pip install {package_name}"
            },
            inner_exception=inner_exception
        )
    
    def get_user_friendly_message(self) -> str:
        pkg = self.details.get("package_name", "该功能")
        feature = self.details.get("feature_name", "此")
        return f"需要安装 '{pkg}' 才能使用{feature}功能。\n请运行: pip install {pkg}"


class ExtractionError(MemoryArchiveBaseError):
    def __init__(
        self,
        message: str = "数据提取失败",
        source_type: str = "unknown",
        details: Optional[Dict[str, Any]] = None,
        inner_exception: Optional[Exception] = None
    ):
        full_details = details or {}
        full_details["source_type"] = source_type
        
        super().__init__(
            message=message,
            category=ErrorCategory.EXTRACTION,
            severity=ErrorSeverity.MEDIUM,
            details=full_details,
            inner_exception=inner_exception
        )


class EXIFParseError(ExtractionError):
    def __init__(
        self,
        file_path: str,
        inner_exception: Optional[Exception] = None
    ):
        super().__init__(
            message=f"无法解析照片EXIF数据: {file_path}",
            source_type="photo_exif",
            details={"file_path": file_path},
            inner_exception=inner_exception
        )
        self.severity = ErrorSeverity.LOW


class ErrorHandler:
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or self._setup_default_logger()
    
    def _setup_default_logger(self) -> logging.Logger:
        logger = logging.getLogger("memory_archive")
        logger.setLevel(logging.DEBUG)
        
        if not logger.handlers:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        
        return logger
    
    def handle_error(
        self,
        error: MemoryArchiveBaseError,
        reraise: bool = False
    ) -> Dict[str, Any]:
        log_level = self._severity_to_log_level(error.severity)
        self.logger.log(log_level, str(error), exc_info=error.inner_exception)
        
        result = {
            "success": False,
            "error": error.to_dict(),
            "user_message": error.get_user_friendly_message()
        }
        
        if reraise:
            raise error
        
        return result
    
    def handle_exception(
        self,
        exception: Exception,
        context: str = "操作",
        reraise: bool = False
    ) -> Dict[str, Any]:
        error = self._exception_to_archive_error(exception, context)
        return self.handle_error(error, reraise)
    
    def _exception_to_archive_error(
        self,
        exception: Exception,
        context: str
    ) -> MemoryArchiveBaseError:
        if isinstance(exception, MemoryArchiveBaseError):
            return exception
        
        import sqlite3
        if isinstance(exception, sqlite3.Error):
            return DatabaseError(
                message=f"{context}时数据库错误",
                inner_exception=exception
            )
        
        import io
        if isinstance(exception, (IOError, OSError)):
            if isinstance(exception, PermissionError):
                return FilePermissionError(
                    file_path=str(getattr(exception, 'filename', 'unknown')),
                    operation=context,
                    inner_exception=exception
                )
            elif isinstance(exception, FileNotFoundError):
                return FileNotFoundError(
                    file_path=str(getattr(exception, 'filename', 'unknown')),
                    inner_exception=exception
                )
            else:
                return FileIOError(
                    message=f"{context}时文件操作失败",
                    operation=context,
                    inner_exception=exception
                )
        
        import json
        if isinstance(exception, (json.JSONDecodeError, ValueError)):
            return ValidationError(
                message=f"{context}时数据格式错误",
                inner_exception=exception
            )
        
        return MemoryArchiveBaseError(
            message=f"{context}时发生未知错误: {str(exception)}",
            category=ErrorCategory.UNKNOWN,
            severity=ErrorSeverity.MEDIUM,
            inner_exception=exception
        )
    
    def _severity_to_log_level(self, severity: ErrorSeverity) -> int:
        mapping = {
            ErrorSeverity.LOW: logging.DEBUG,
            ErrorSeverity.MEDIUM: logging.INFO,
            ErrorSeverity.HIGH: logging.WARNING,
            ErrorSeverity.CRITICAL: logging.ERROR,
        }
        return mapping.get(severity, logging.INFO)


error_handler = ErrorHandler()


def safe_execute(func, *args, context: str = "操作", **kwargs):
    try:
        return {
            "success": True,
            "data": func(*args, **kwargs)
        }
    except Exception as e:
        return error_handler.handle_exception(e, context, reraise=False)
