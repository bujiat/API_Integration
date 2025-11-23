"""
API Call Logger
Records detailed information of all API calls for auditing and troubleshooting
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class ApiLogger:
    
    def __init__(self, log_file: str = "api_call_logs.jsonl"):
        """
        Initialize the logger
        
        Parameters:
            log_file: Path to the log file (default: api_call_logs.jsonl)
        """
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def log_call(
        self,
        api_type: str,
        provider: str,
        action: str,
        request: Dict[str, Any],
        retry_count: int = 0
    ) -> Dict[str, Any]:
        """
        Record the start of API calls

        Parameters:
            api_type: API type (e.g., "email", "storage")
            provider: Service provider (e.g., "sendgrid", "mailgun")
            action: Operation (e.g., "send_email", "upload_file")
            request: Request parameters
            retry_count: Number of retries (if it is a retry)
        
        Returns:
            dict: Log record object (including start time and other information)
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "api_type": api_type,
            "provider": provider,
            "action": action,
            "request": request,
            "retry_count": retry_count,
            "start_time": time.time() 
        }
        
        return log_entry
    
    def log_result(
        self,
        log_entry: Dict[str, Any],
        response: Dict[str, Any],
        error: Optional[str] = None
    ):
        """
        Record API call results and write to a file
        
        Parameters:
            log_entry: Previously created log record object
            response: Response result
            error: Error information (if any)
        """
        duration_ms = int((time.time() - log_entry["start_time"]) * 1000)

        final_log = {
            "timestamp": log_entry["timestamp"],
            "api_type": log_entry["api_type"],
            "provider": log_entry["provider"],
            "action": log_entry["action"],
            "request": log_entry["request"],
            "response": response,
            "duration_ms": duration_ms,
            "retry_count": log_entry["retry_count"],
            "success": response.get("success", False) if response else False,
            "error": error
        }
        
        final_log.pop("start_time", None)
        
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(final_log, ensure_ascii=False) + "\n")