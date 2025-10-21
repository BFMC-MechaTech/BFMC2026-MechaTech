from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import threading
import inspect

from connectivity.server_communication.domain.base_domain import BaseDomain


@dataclass
class Log(BaseDomain):
    message: str = field(default="none")
    full_stack_path: list = field(default_factory=lambda: Log.get_full_stack_path())
    thread_name: str = field(default_factory=lambda: threading.current_thread().name)
    level: str = field(default="INFO")
    timestamp: str = field(default_factory=lambda: Log.get_timestamp())

    @staticmethod
    def get_full_stack_path() -> list:
        stack = []
        frame = inspect.currentframe()
        for _ in range(4):
            if frame is None:
                return "UnknownCaller.UnknownMethod"
            frame = frame.f_back
        try:
            while frame:
                cls = frame.f_locals.get("self")
                class_name = cls.__class__.__name__ if cls else "UnknownCaller"
                method_name = frame.f_code.co_name
                if "<module>" in method_name:
                    break
                stack.append(f"{class_name}.{method_name}")
                frame = frame.f_back
            return stack
        finally:
            del frame
    
    @staticmethod
    def get_timestamp() -> str:
        return (datetime.now(timezone.utc) + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
