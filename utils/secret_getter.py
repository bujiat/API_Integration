"""
Key Acquirer
Responsible for obtaining keys from Vault or environment variables.
Supports two methods:
1. Obtain from Vault (production environment)
2. Obtain from environment variables (development/test environment)
   - Supports .env file (automatically loads if needed)
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv 

class SecretGetter:
    """
    密钥获取器
    
    支持两种方式：
    1. 从 Vault 获取（优先）
    2. 从环境变量获取（降级）
       - 支持系统环境变量
       - 支持 .env 文件（自动加载）
    """
    
    # 类变量：标记是否已尝试加载 .env 文件（避免重复查找）
    _env_file_checked = False

    def __init__(self, vault_client=None):
        self.vault_client = vault_client
    
    @classmethod
    def _load_env_file_if_needed(cls):
        if cls._env_file_checked:
            return
        
        cls._env_file_checked = True
        
        try:
            from dotenv import load_dotenv
        except ImportError:
            # dotenv 未安装，跳过（用户可能使用系统环境变量）
            return
        
        try:
            # 从当前工作目录向上查找 .env 文件
            current = Path.cwd()
            while current != current.parent:
                env_file = current / ".env"
                if env_file.exists():
                    load_dotenv(dotenv_path=env_file)
                    print(f"[信息] 已加载环境变量文件: {env_file}")
                    return
                current = current.parent
        except Exception as e:
            # 加载失败不影响功能
            print(f"[警告] 加载 .env 文件失败: {e}")
    
    def get_secret(
        self,
        vault_path: Optional[str] = None,
        env_name: Optional[str] = None
    ) -> str:
        """
        Obtain the key
        Priority:
        1. If vault_path is provided and vault_client is available, obtain it from Vault
        2. Otherwise, if env_name is provided, obtain it from the environment variable
           - Automatically loads .env file if needed
        3. Otherwise, throw an exception
        Parameters:
            vault_path: The path of the key in Vault
            env_name: The name of the environment variable
        Returns:
            str: The key value
        Exceptions:
            ValueError: Unable to obtain the key
        """
        # Method 1: Obtain from Vault (priority)
        if vault_path and self.vault_client:
            try:
                return self.vault_client.get_secret(vault_path)
            except Exception as e:
                print(f"Failed to retrieve the key from Vault: {e}, attempting to retrieve from environment variables")
                # Downgrade to environment variables
        
        # Method 2: Obtain from environment variables
        if env_name:
            self._load_env_file_if_needed()
            
            api_key = os.getenv(env_name)
            if api_key:
                return api_key
            else:
                raise ValueError(f"The environment variable {env_name} is not set")
        
        # Neither method is available.
        raise ValueError(
            "Unable to obtain the key："
            f"vault_path={vault_path}, env_name={env_name}, "
            f"vault_client={'Available' if self.vault_client else 'Unavailable'}"
        )