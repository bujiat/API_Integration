import hvac


class VaultClient:
    def __init__(self, vault_url: str, vault_token: str):
        self.client = hvac.Client(url=vault_url)
        self.client.token = vault_token

        if not self.client.is_authenticated():
            raise Exception(f"无法连接到 Vault 或 Token 无效: {vault_url}")
        
        # 自动检测 KV v2 挂载点（优先 secret，其次 kv）
        self.mount_point = self._detect_mount_point()
    
    def _detect_mount_point(self) -> str:
        """自动检测 KV v2 引擎的挂载点"""
        try:
            mounts = self.client.sys.list_mounted_secrets_engines()
            for path, mount in mounts.get('data', {}).items():
                if mount.get('type') == 'kv':
                    # 检查版本
                    options = mount.get('options', {})
                    version = options.get('version', '1')
                    if version == '2':
                        return path.rstrip('/')
            # 如果没找到，默认使用 secret
            return 'secret'
        except Exception:
            # 如果检测失败，默认使用 secret
            return 'secret'
    
    def get_secret(self, path: str) -> str:
        """
        Retrieve the secret key from Vault
        Parameters:
            path: The path of the secret key, for example 'email/sendgrid_key'
                (会自动处理挂载点前缀，如 secret/ 或 kv/)
        Returns:
            str: The secret key value
        Exceptions:
            Exception: If the secret key does not exist or fails to be read
        """
        try:
            # 1. 处理路径：去掉挂载点前缀
            if path.startswith('kv/'):
                path = path[len('kv/'):]
            elif path.startswith('/kv/'):
                path = path[len('/kv/'):]
            elif path.startswith('secret/'):
                path = path[len('secret/'):]
            elif path.startswith('/secret/'):
                path = path[len('/secret/'):]
            
            # 2. 设置挂载点并读取密钥
            self.client.secrets.kv.v2._mount_point = self.mount_point
            secret = self.client.secrets.kv.v2.read_secret_version(path=path)
            
            # 3. 提取密钥值
            data = secret['data']['data']
            
            # 优先尝试 'value' 键（标准格式）
            if 'value' in data:
                return data['value']
            
            # 如果没有 'value' 键，尝试读取第一个键的值（兼容其他格式）
            if data:
                # 获取第一个键的值
                first_key = list(data.keys())[0]
                return data[first_key]
            
            raise Exception(f"密钥路径 {self.mount_point}/{path} 中未找到任何值")
            
        except hvac.exceptions.InvalidPath:
            raise Exception(f"密钥路径不存在: {self.mount_point}/{path}")
        except hvac.exceptions.Forbidden:
            raise Exception(f"没有权限访问路径: {self.mount_point}/{path}")
        except Exception as e:
            raise Exception(f"从 Vault 读取密钥失败: {str(e)}") 