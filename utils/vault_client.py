import hvac



class VaultClient:
    def __init__(self, vault_url: str, vault_token: str):
        self.client = hvac.Client(url=vault_url)

        self.client.token = vault_token

        if not self.client.is_authenticated():
            raise Exception(f"无法连接到 Vault 或 Token 无效: {vault_url}")
    def get_secret(self, path: str) -> str:
        """
        Retrieve the secret key from Vault
        Parameters:
            path: The path of the secret key, for example 'email/sendgrid_key'
                (No need to include the 'secret/' prefix, but if included, it will be automatically removed)
        Returns:
            str: The secret key value
        Exceptions:
            Exception: If the secret key does not exist or fails to be read
        """
        try:
            # 1. 处理路径：如果包含 'secret/' 前缀，自动去掉
            # hvac 的 read_secret_version 需要相对于挂载点的路径（默认挂载点是 'secret'）
            if path.startswith('secret/'):
                path = path[len('secret/'):]
            elif path.startswith('/secret/'):
                path = path[len('/secret/'):]
            
            # 2. Call hvac to read the key
            secret = self.client.secrets.kv.v2.read_secret_version(path=path)
            
            # 2. Extract the key value
            value = secret['data']['data']['value']
            
            return value
            
        except hvac.exceptions.InvalidPath:
            raise Exception(f"密钥路径不存在: {path}")
        except hvac.exceptions.Forbidden:
            raise Exception(f"没有权限访问路径: {path}")
        except Exception as e:
            raise Exception(f"从 Vault 读取密钥失败: {str(e)}") 