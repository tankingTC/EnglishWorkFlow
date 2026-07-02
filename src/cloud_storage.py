"""Aliyun OSS Cloud Storage for PEMA audio files."""
import os
from pathlib import Path

import oss2
from dotenv import load_dotenv


class AliyunOSSStorage:
    def __init__(self, endpoint, bucket, access_key, secret_key, domain=None):
        self.endpoint = endpoint
        self.bucket_name = bucket
        self.domain = domain or f"https://{bucket}.{endpoint}"
        auth = oss2.Auth(access_key, secret_key)
        # Ensure HTTPS protocol for oss2 SDK (HTTP blocked by firewall)
        ep = endpoint if endpoint.startswith("http") else f"https://{endpoint}"
        if ep.startswith("http://"):
            ep = ep.replace("http://", "https://", 1)
        self.bucket = oss2.Bucket(auth, ep, bucket)

    def upload_file(self, local_path, remote_key, content_type=None):
        """Upload a single file, return public URL."""
        headers = {}
        if content_type:
            headers["Content-Type"] = content_type
        elif local_path.endswith(".mp3"):
            headers["Content-Type"] = "audio/mpeg"
        elif local_path.endswith(".html"):
            headers["Content-Type"] = "text/html; charset=utf-8"
            headers["Content-Disposition"] = "inline"
        elif local_path.endswith(".png"):
            headers["Content-Type"] = "image/png"
        self.bucket.put_object(remote_key, Path(local_path).read_bytes(), headers=headers)
        return self.get_public_url(remote_key)

    def upload_directory(self, local_dir, remote_prefix):
        """Recursively upload directory, return {local_path: url} mapping."""
        local_dir = Path(local_dir)
        url_map = {}
        for f in sorted(local_dir.rglob("*")):
            if f.is_file():
                rel = f.relative_to(local_dir).as_posix()
                remote_key = f"{remote_prefix}/{rel}"
                url = self.upload_file(str(f), remote_key)
                url_map[str(f)] = url
                print(f"  Uploaded: {rel}")
        return url_map

    def delete_file(self, remote_key):
        """Delete a file from OSS."""
        try:
            self.bucket.delete_object(remote_key)
            return True
        except Exception:
            return False

    def get_public_url(self, remote_key):
        """Get public URL for a file."""
        return f"{self.domain}/{remote_key}"


def create_storage():
    """Create AliyunOSSStorage from .env config."""
    load_dotenv(Path(__file__).parent.parent / ".env")
    return AliyunOSSStorage(
        endpoint=os.getenv("ALIYUN_OSS_ENDPOINT", "oss-cn-hangzhou.aliyuncs.com"),
        bucket=os.getenv("ALIYUN_OSS_BUCKET", "jkenglishbook"),
        access_key=os.getenv("ALIYUN_OSS_ACCESS_KEY", ""),
        secret_key=os.getenv("ALIYUN_OSS_SECRET_KEY", ""),
        domain=os.getenv("ALIYUN_OSS_DOMAIN", ""),
    )