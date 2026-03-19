#!/usr/bin/env python3
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import random
import re
import secrets
import shlex
import shutil
import ssl
import string
import subprocess
import sys
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_REPO_URL = "https://github.com/dreamhunter2333/cloudflare_temp_email.git"
SCRIPT_PATH = Path(__file__).resolve()
REPO_LAYOUT_MARKERS = (
    "worker/src/worker.ts",
    "frontend/package.json",
    "pages/package.json",
    "db/schema.sql",
)

REPO_ROOT = SCRIPT_PATH.parents[1]
WORKER_DIR = REPO_ROOT / "worker"
FRONTEND_DIR = REPO_ROOT / "frontend"
PAGES_DIR = REPO_ROOT / "pages"
DB_SCHEMA_PATH = REPO_ROOT / "db" / "schema.sql"
NPM_CACHE_DIR = SCRIPT_PATH.parent / ".npm-cache"
NPM_FALLBACK_PREFIX_DIR = SCRIPT_PATH.parent / ".npm-global"
WRANGLER_XDG_ROOT = SCRIPT_PATH.parent / ".wrangler-local"
WRANGLER_CONFIG_HOME = WRANGLER_XDG_ROOT / "config"
WRANGLER_CACHE_HOME = WRANGLER_XDG_ROOT / "cache"
WRANGLER_DATA_HOME = WRANGLER_XDG_ROOT / "data"
WRANGLER_STATE_HOME = WRANGLER_XDG_ROOT / "state"
WRANGLER_LOG_DIR = WRANGLER_STATE_HOME / ".wrangler" / "logs"
CONFIG_TOML_PATH = SCRIPT_PATH.parent / "config.toml"

WRANGLER_TOKEN_PATHS = [
    WRANGLER_CONFIG_HOME / ".wrangler" / "config" / "default.toml",
    Path.home() / ".wrangler" / "config" / "default.toml",
    Path.home() / ".config" / ".wrangler" / "config" / "default.toml",
    Path.home() / "Library" / "Preferences" / ".wrangler" / "config" / "default.toml",
]

DEFAULT_WAIT_SECONDS = 15
DEFAULT_PROBE_TIMEOUT = 30 * 60
DEFAULT_PROBE_POLL_ATTEMPTS = 10
DEFAULT_PROBE_POLL_INTERVAL_SECONDS = 30
DEFAULT_FRONTEND_BUILD_MEMORY_MB = 2048
PAGES_PROJECT_MAX_LENGTH = 58
PAGES_PROJECT_NAME_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,56}[a-z0-9])?$")
INSECURE_SSL = False
WRANGLER_BYPASS_PROXY = True
DEFAULT_HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 12_6_0) AppleWebKit/537.36",
    "Accept": "*/*",
}
YES_VALUES = {"y", "yes", "1", "true", "是", "好", "需要"}
NO_VALUES = {"n", "no", "0", "false", "否", "不", "不要"}
PROXY_ENV_KEYS = (
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
)
LINUXDO_OAUTH2_ICON = (
    '<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg" width="1em" height="1em">'
    '<g><path d="m7.44,0s.09,0,.13,0c.09,0,.19,0,.28,0,.14,0,.29,0,.43,0,.09,0,.18,0,.27,0q.12,0,.25,0t.26.08c.15.03.29.06.44.08,1.97.38,3.78,1.47,4.95,3.11.04.06.09.12.13.18.67.96,1.15,2.11,1.3,3.28q0,.19.09.26c0,.15,0,.29,0,.44,0,.04,0,.09,0,.13,0,.09,0,.19,0,.28,0,.14,0,.29,0,.43,0,.09,0,.18,0,.27,0,.08,0,.17,0,.25q0,.19-.08.26c-.03.15-.06.29-.08.44-.38,1.97-1.47,3.78-3.11,4.95-.06.04-.12.09-.18.13-.96.67-2.11,1.15-3.28,1.3q-.19,0-.26.09c-.15,0-.29,0-.44,0-.04,0-.09,0-.13,0-.09,0-.19,0-.28,0-.14,0-.29,0-.43,0-.09,0-.18,0-.27,0-.08,0-.17,0-.25,0q-.19,0-.26-.08c-.15-.03-.29-.06-.44-.08-1.97-.38-3.78-1.47-4.95-3.11q-.07-.09-.13-.18c-.67-.96-1.15-2.11-1.3-3.28q0-.19-.09-.26c0-.15,0-.29,0-.44,0-.04,0-.09,0-.13,0-.09,0-.19,0-.28,0-.14,0-.29,0-.43,0-.09,0-.18,0-.27,0-.08,0-.17,0-.25q0-.19.08-.26c.03-.15.06-.29.08-.44.38-1.97,1.47-3.78,3.11-4.95.06-.04.12-.09.18-.13C4.42.73,5.57.26,6.74.1,7,.07,7.15,0,7.44,0Z" fill="#EFEFEF"/>'
    '<path d="m1.27,11.33h13.45c-.94,1.89-2.51,3.21-4.51,3.88-1.99.59-3.96.37-5.8-.57-1.25-.7-2.67-1.9-3.14-3.3Z" fill="#FEB005"/>'
    '<path d="m12.54,1.99c.87.7,1.82,1.59,2.18,2.68H1.27c.87-1.74,2.33-3.13,4.2-3.78,2.44-.79,5-.47,7.07,1.1Z" fill="#1D1D1F"/></g></svg>'
)
LINUXDO_OAUTH2_NAME = "LINUX DO"
LINUXDO_AUTHORIZATION_URL = "https://connect.linux.do/oauth2/authorize"
LINUXDO_ACCESS_TOKEN_URL = "https://connect.linux.do/oauth2/token"
LINUXDO_USER_INFO_URL = "https://connect.linux.do/api/user"
LINUXDO_SCOPE = "user:email"
AUTO_CONFIG_MODE = False
CONFIG_KEY_ORDER = [
    "domain",
    "admin_password",
    "jwt",
    "oauth_linuxdo",
    "client_id",
    "client_secret",
    "repo_dir",
    "repo_url",
    "account_id",
    "worker_name",
    "worker_domain",
    "pages_project",
    "pages_domain",
    "d1_name",
    "d1_location",
    "prefix",
    "default_lang",
    "admin_contact",
    "production_branch",
    "wait_seconds",
    "probe_timeout",
    "frontend_build_memory_mb",
    "insecure_ssl",
    "skip_install",
    "require_login_to_create",
    "allow_user_register",
]


class CommandError(RuntimeError):
    pass


class CloudflareApiError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None, errors: list[dict[str, Any]] | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.errors = errors or []


def configure_ssl(insecure_ssl: bool) -> None:
    global INSECURE_SSL
    INSECURE_SSL = insecure_ssl
    if INSECURE_SSL:
        ssl._create_default_https_context = ssl._create_unverified_context


def is_certificate_verify_error(exc: BaseException) -> bool:
    candidates: list[BaseException | str | None] = [exc]
    reason = getattr(exc, "reason", None)
    if reason is not None:
        candidates.append(reason)

    for candidate in candidates:
        if candidate is None:
            continue
        if isinstance(candidate, ssl.SSLCertVerificationError):
            return True
        message = str(candidate)
        if "CERTIFICATE_VERIFY_FAILED" in message:
            return True
        if "unable to get local issuer certificate" in message:
            return True
    return False


def maybe_enable_insecure_ssl(exc: BaseException) -> bool:
    if INSECURE_SSL or not is_certificate_verify_error(exc):
        return False
    print(
        "\n检测到当前 Python HTTPS 证书链校验失败。"
        "脚本将自动切换为 `--insecure-ssl` 模式，继续后续 Python 网络请求。"
        "这只影响安装脚本内部的 urllib，不会修改系统环境，也不影响 wrangler。"
    )
    configure_ssl(True)
    return True


def build_url_opener(*, disable_proxy: bool = False) -> urllib.request.OpenerDirector:
    handlers: list[Any] = []
    if disable_proxy:
        handlers.append(urllib.request.ProxyHandler({}))
    if INSECURE_SSL:
        handlers.append(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    return urllib.request.build_opener(*handlers)


def bool_to_zh(value: bool) -> str:
    return "是" if value else "否"


def read_env_token(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


def urlopen_with_retries(
    request: urllib.request.Request,
    *,
    timeout: int = 30,
    attempts: int = 3,
    retry_delay: int = 3,
    disable_proxy: bool = False,
):
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        opener = build_url_opener(disable_proxy=disable_proxy)
        try:
            return opener.open(request, timeout=timeout)
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, ssl.SSLError) as exc:
            if maybe_enable_insecure_ssl(exc):
                continue
            last_error = exc
            if attempt >= attempts:
                raise
            time.sleep(retry_delay)
    if last_error:
        raise last_error
    raise RuntimeError("urlopen_with_retries reached an impossible state")


def configure_repo_paths(repo_root: Path) -> None:
    global REPO_ROOT, WORKER_DIR, FRONTEND_DIR, PAGES_DIR, DB_SCHEMA_PATH

    REPO_ROOT = repo_root.resolve()
    WORKER_DIR = REPO_ROOT / "worker"
    FRONTEND_DIR = REPO_ROOT / "frontend"
    PAGES_DIR = REPO_ROOT / "pages"
    DB_SCHEMA_PATH = REPO_ROOT / "db" / "schema.sql"


def is_repo_root(path: Path) -> bool:
    return all((path / marker).exists() for marker in REPO_LAYOUT_MARKERS)


def iter_repo_candidates() -> list[Path]:
    candidates: list[Path] = []
    candidates.append(SCRIPT_PATH.parents[1])
    candidates.append(Path.cwd())

    unique_candidates: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        resolved = candidate.resolve()
        key = str(resolved)
        if key in seen:
            continue
        seen.add(key)
        unique_candidates.append(resolved)
    return unique_candidates


def default_clone_dir() -> Path:
    return Path.cwd() / "cloudflare_temp_email"


def clone_repo(repo_dir: Path, repo_url: str) -> Path:
    repo_dir = repo_dir.expanduser().resolve()
    if is_repo_root(repo_dir):
        print(f"使用现有源码仓库: {repo_dir}")
        return repo_dir

    if repo_dir.exists():
        if not repo_dir.is_dir():
            raise SystemExit(f"仓库路径已存在，但不是目录: {repo_dir}")
        if any(repo_dir.iterdir()):
            raise SystemExit(
                "仓库路径已存在，但不是有效的 cloudflare_temp_email 源码目录: "
                f"{repo_dir}"
            )
    else:
        repo_dir.parent.mkdir(parents=True, exist_ok=True)

    print(f"\n未检测到本地源码仓库，开始克隆 {repo_url} -> {repo_dir}")
    run_cmd(
        ["git", "clone", "--depth", "1", repo_url, str(repo_dir)],
        cwd=repo_dir.parent,
        capture_output=False,
    )
    if not is_repo_root(repo_dir):
        raise SystemExit(f"克隆后的仓库缺少预期文件: {repo_dir}")
    return repo_dir


def prepare_repo(repo_dir: str | None, repo_url: str) -> Path:
    if repo_dir:
        ensure_command("git")
        target_dir = Path(repo_dir).expanduser().resolve()
        if is_repo_root(target_dir):
            configure_repo_paths(target_dir)
            print(f"使用源码仓库: {target_dir}")
            return target_dir
        repo_root = clone_repo(target_dir, repo_url)
        configure_repo_paths(repo_root)
        return repo_root

    for candidate in iter_repo_candidates():
        if is_repo_root(candidate):
            configure_repo_paths(candidate)
            print(f"使用源码仓库: {candidate}")
            return candidate

    ensure_command("git")
    target_dir = Path(repo_dir).expanduser() if repo_dir else default_clone_dir()
    repo_root = clone_repo(target_dir, repo_url)
    configure_repo_paths(repo_root)
    return repo_root


def prompt_text(label: str, default: str | None = None, allow_empty: bool = False) -> str:
    while True:
        suffix = f" [{default}]" if default else ""
        value = input(f"{label}{suffix}: ").strip()
        if value:
            return value
        if default is not None:
            return default
        if allow_empty:
            return ""
        print("该项不能为空。")


def prompt_yes_no(label: str, default: bool) -> bool:
    hint = "Y/n" if default else "y/N"
    while True:
        value = input(f"{label} [{hint}，也可输入 是/否]: ").strip().lower()
        if not value:
            return default
        if value in YES_VALUES:
            return True
        if value in NO_VALUES:
            return False
        print("请输入 y/n、yes/no 或 是/否。")


def prompt_hidden_text(label: str, allow_empty: bool = False) -> str:
    while True:
        value = getpass.getpass(f"{label}: ").strip()
        if value or allow_empty:
            return value
        print("该项不能为空。")


def strip_toml_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    result: list[str] = []
    for char in line:
        if escaped:
            result.append(char)
            escaped = False
            continue
        if in_double and char == "\\":
            result.append(char)
            escaped = True
            continue
        if char == '"' and not in_single:
            in_double = not in_double
            result.append(char)
            continue
        if char == "'" and not in_double:
            in_single = not in_single
            result.append(char)
            continue
        if char == "#" and not in_single and not in_double:
            break
        result.append(char)
    return "".join(result).strip()


def parse_config_scalar(raw_value: str) -> Any:
    value = raw_value.strip()
    lower_value = value.lower()
    if lower_value == "true":
        return True
    if lower_value == "false":
        return False
    if re.fullmatch(r"[+-]?\d+", value):
        return int(value)
    if value.startswith('"') and value.endswith('"'):
        return json.loads(value)
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    raise SystemExit(
        "config.toml 仅支持顶层的字符串、整数、布尔值配置。"
        f"无法解析的值: {raw_value}"
    )


def load_config_toml(path: Path) -> dict[str, Any]:
    config: dict[str, Any] = {}
    for index, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = strip_toml_comment(raw_line)
        if not line:
            continue
        if line.startswith("["):
            raise SystemExit(
                f"config.toml 第 {index} 行包含不支持的 TOML 节。"
                "当前脚本只支持顶层 `key = value` 形式。"
            )
        if "=" not in line:
            raise SystemExit(f"config.toml 第 {index} 行格式无效: {raw_line}")
        key, raw_value = line.split("=", 1)
        key = key.strip()
        if not re.fullmatch(r"[A-Za-z0-9_]+", key):
            raise SystemExit(f"config.toml 第 {index} 行的 key 无效: {key}")
        config[key] = parse_config_scalar(raw_value)
    return config


def toml_quote_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def format_toml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return toml_quote_string(str(value))


def render_config_toml(config: dict[str, Any]) -> str:
    lines = [
        "# cloudflare_temp_email 自动生成配置",
        f"# 文件位置: {CONFIG_TOML_PATH}",
        "",
    ]
    rendered_keys: set[str] = set()
    for key in CONFIG_KEY_ORDER:
        if key not in config or config[key] is None:
            continue
        lines.append(f"{key} = {format_toml_scalar(config[key])}")
        rendered_keys.add(key)
    extra_keys = sorted(key for key in config if key not in rendered_keys and config[key] is not None)
    if extra_keys:
        lines.append("")
        for key in extra_keys:
            lines.append(f"{key} = {format_toml_scalar(config[key])}")
    lines.append("")
    return "\n".join(lines)


def save_config_toml(path: Path, config: dict[str, Any]) -> None:
    content = render_config_toml(config)
    if path.exists():
        current = path.read_text(encoding="utf-8")
        if current == content:
            return
    path.write_text(content, encoding="utf-8")
    print(f"已更新配置文件: {path}")


def load_auto_config() -> dict[str, Any]:
    global AUTO_CONFIG_MODE
    if not CONFIG_TOML_PATH.exists():
        AUTO_CONFIG_MODE = False
        return {}
    AUTO_CONFIG_MODE = True
    config = load_config_toml(CONFIG_TOML_PATH)
    print(
        f"\n检测到配置文件 {CONFIG_TOML_PATH}，进入全自动模式。"
        "除必须手动在 Cloudflare / OAuth 页面完成的步骤外，脚本将尽量避免交互输入。"
    )
    return config


def config_has_value(config: dict[str, Any], key: str) -> bool:
    if key not in config:
        return False
    value = config[key]
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def coerce_config_bool(value: Any, key: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value in {0, 1}:
            return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in YES_VALUES:
            return True
        if lowered in NO_VALUES:
            return False
    raise SystemExit(f"config.toml 中 `{key}` 必须是布尔值。")


def coerce_config_int(value: Any, key: str) -> int:
    if isinstance(value, bool):
        raise SystemExit(f"config.toml 中 `{key}` 必须是整数。")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    raise SystemExit(f"config.toml 中 `{key}` 必须是整数。")


def coerce_config_str(value: Any, key: str) -> str:
    if isinstance(value, bool):
        raise SystemExit(f"config.toml 中 `{key}` 必须是字符串。")
    return str(value).strip()


def resolve_string_setting(
    *,
    cli_value: str | None,
    config: dict[str, Any],
    key: str,
    prompt_label: str | None = None,
    default: str | None = None,
    required: bool = False,
) -> str | None:
    if cli_value is not None and str(cli_value).strip():
        return str(cli_value).strip()
    if config_has_value(config, key):
        return coerce_config_str(config[key], key)
    if AUTO_CONFIG_MODE:
        if default is not None:
            return default
        if required:
            raise SystemExit(f"检测到 config.toml，但缺少必要配置: {key}")
        return None
    if prompt_label is not None:
        return prompt_text(prompt_label, default=default)
    if default is not None:
        return default
    return None


def resolve_prefix_setting(
    *,
    cli_value: str | None,
    config: dict[str, Any],
    prompt_if_missing: bool = True,
) -> str | None:
    if cli_value is not None:
        return str(cli_value).strip()
    if "prefix" in config:
        return coerce_config_str(config["prefix"], "prefix")
    if AUTO_CONFIG_MODE:
        return ""
    if not prompt_if_missing:
        return None
    if not prompt_yes_no("是否为生成邮箱地址设置默认前缀？", default=False):
        return ""
    while True:
        value = prompt_text("默认邮箱前缀模板").strip()
        if value:
            return value
        print("前缀不能为空；如果不想设置前缀，请在上一步选择“否”。")


def resolve_password_setting(config: dict[str, Any], key: str, prompt_label: str) -> str:
    if config_has_value(config, key):
        return coerce_config_str(config[key], key)
    if AUTO_CONFIG_MODE:
        raise SystemExit(f"检测到 config.toml，但缺少必要配置: {key}")
    return prompt_password_twice(prompt_label)


def resolve_bool_setting(
    *,
    config: dict[str, Any],
    key: str,
    prompt_label: str,
    default: bool,
) -> bool:
    if key in config:
        return coerce_config_bool(config[key], key)
    if AUTO_CONFIG_MODE:
        return default
    return prompt_yes_no(prompt_label, default=default)


def resolve_int_setting(
    *,
    cli_value: int | None,
    config: dict[str, Any],
    key: str,
    default: int,
) -> int:
    if cli_value is not None:
        return int(cli_value)
    if key in config:
        return coerce_config_int(config[key], key)
    return default


def env_flag(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def has_proxy_env() -> bool:
    return any(os.environ.get(key, "").strip() for key in PROXY_ENV_KEYS)


def prompt_password_twice(label: str) -> str:
    while True:
        first = getpass.getpass(f"{label}: ").strip()
        if not first:
            print("密码不能为空。")
            continue
        second = getpass.getpass(f"{label}（确认）: ").strip()
        if first != second:
            print("两次输入的密码不一致，请重新输入。")
            continue
        return first


def slugify(value: str, separator: str = "_", *, fallback: str | None = None) -> str:
    if not separator:
        raise ValueError("separator must not be empty")
    result = re.sub(r"[^a-z0-9]+", separator, value.lower())
    result = re.sub(re.escape(separator) + r"+", separator, result).strip(separator)
    if result:
        return result
    if fallback is not None:
        return fallback
    return "temp_email" if separator == "_" else "temp-email"


def normalize_pages_project_name(value: str) -> str:
    result = slugify(value, separator="-", fallback="temp-email")
    result = result[:PAGES_PROJECT_MAX_LENGTH].strip("-")
    return result or "temp-email"


def validate_pages_project_name(name: str) -> None:
    if PAGES_PROJECT_NAME_PATTERN.fullmatch(name):
        return
    raise SystemExit(
        "Pages 项目名无效。Cloudflare Pages 只接受 1-58 位的小写字母、数字和连字符，"
        "且不能以连字符开头或结尾。\n"
        f"当前值: {name}"
    )


def bool_to_toml(value: bool) -> str:
    return "true" if value else "false"


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", text)


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def random_suffix(length: int = 10) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(random.choice(alphabet) for _ in range(length))


def ensure_command(name: str) -> None:
    if shutil.which(name):
        return
    raise SystemExit(f"缺少必需命令: {name}")


def prepend_path(path: Path) -> None:
    path_str = str(path)
    current = os.environ.get("PATH", "")
    parts = current.split(os.pathsep) if current else []
    if path_str in parts:
        return
    os.environ["PATH"] = f"{path_str}{os.pathsep}{current}" if current else path_str


def parse_semver(version_text: str) -> tuple[int, int, int] | None:
    match = re.search(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", version_text.strip())
    if not match:
        return None
    major = int(match.group(1))
    minor = int(match.group(2) or "0")
    patch = int(match.group(3) or "0")
    return (major, minor, patch)


def get_node_version_from_bin(node_bin: Path) -> tuple[int, int, int] | None:
    try:
        result = subprocess.run(
            [str(node_bin), "--version"],
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    return parse_semver((result.stdout or "").strip())


def iter_candidate_node_bin_dirs() -> list[Path]:
    candidates: list[Path] = []

    current_node = shutil.which("node")
    if current_node:
        candidates.append(Path(current_node).resolve().parent)

    home = Path.home()
    candidate_patterns = [
        ".volta/bin",
        ".local/share/fnm/node-versions/*/installation/bin",
        ".nvm/versions/node/*/bin",
        ".asdf/installs/nodejs/*/bin",
    ]
    for pattern in candidate_patterns:
        candidates.extend(path for path in sorted(home.glob(pattern)) if path.is_dir())

    unique: list[Path] = []
    seen: set[str] = set()
    for path in candidates:
        resolved = path.resolve()
        key = str(resolved)
        if key in seen:
            continue
        seen.add(key)
        unique.append(resolved)
    return unique


def ensure_supported_node_version(min_major: int = 20) -> None:
    best_match: tuple[tuple[int, int, int], Path] | None = None
    current_version: tuple[int, int, int] | None = None

    for bin_dir in iter_candidate_node_bin_dirs():
        node_bin = bin_dir / ("node.exe" if os.name == "nt" else "node")
        if not node_bin.exists():
            continue
        version = get_node_version_from_bin(node_bin)
        if version is None:
            continue
        if current_version is None and shutil.which("node") and bin_dir == Path(shutil.which("node")).resolve().parent:
            current_version = version
        if version[0] < min_major:
            continue
        if best_match is None or version > best_match[0]:
            best_match = (version, bin_dir)

    current_node = shutil.which("node")
    current_node_dir = Path(current_node).resolve().parent if current_node else None
    if current_node_dir is not None and current_version and current_version[0] >= min_major:
        return

    if best_match is not None:
        version, bin_dir = best_match
        prepend_path(bin_dir)
        print(
            f"\n检测到当前 shell 的 Node.js 版本过低，已临时切换为 {bin_dir / ('node.exe' if os.name == 'nt' else 'node')} "
            f"(v{version[0]}.{version[1]}.{version[2]}) 供本脚本和 wrangler 使用。"
        )
        return

    current_text = "unknown"
    if current_version is not None:
        current_text = f"v{current_version[0]}.{current_version[1]}.{current_version[2]}"
    raise SystemExit(
        "当前 shell 中的 Node.js 版本过低，Wrangler 需要 Node.js v20.0.0 或更高版本。\n"
        f"当前检测到: {current_text}\n"
        "请先升级 Node.js，或用 fnm / nvm / volta 切到 Node 20+ 后再运行安装脚本。"
    )


def npm_bin_dir(prefix: Path) -> Path:
    if os.name == "nt":
        return prefix
    return prefix / "bin"


def local_wrangler_path() -> Path:
    bin_dir = npm_bin_dir(NPM_FALLBACK_PREFIX_DIR)
    executable = "wrangler.cmd" if os.name == "nt" else "wrangler"
    return bin_dir / executable


def npm_env(prefix: Path | None = None) -> dict[str, str]:
    NPM_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["npm_config_cache"] = str(NPM_CACHE_DIR)
    if prefix is not None:
        prefix.mkdir(parents=True, exist_ok=True)
        env["npm_config_prefix"] = str(prefix)
    return env


def total_system_memory_mb() -> int | None:
    try:
        if hasattr(os, "sysconf"):
            page_size = os.sysconf("SC_PAGE_SIZE")
            phys_pages = os.sysconf("SC_PHYS_PAGES")
            if isinstance(page_size, int) and isinstance(phys_pages, int) and page_size > 0 and phys_pages > 0:
                return max(1, (page_size * phys_pages) // (1024 * 1024))
    except (ValueError, OSError, AttributeError):
        pass
    return None


def auto_frontend_build_memory_mb() -> int:
    total_mb = total_system_memory_mb()
    if total_mb is None:
        return DEFAULT_FRONTEND_BUILD_MEMORY_MB
    if total_mb >= 4096:
        return 2048
    if total_mb >= 3072:
        return 1536
    if total_mb >= 2048:
        return 1280
    if total_mb >= 1536:
        return 1024
    return max(768, total_mb - 256)


def merge_node_options(existing: str | None, extra: str) -> str:
    existing_value = (existing or "").strip()
    if not existing_value:
        return extra
    if extra in existing_value:
        return existing_value
    return f"{extra} {existing_value}"


def set_node_max_old_space_size(existing: str | None, memory_mb: int) -> str:
    existing_value = (existing or "").strip()
    stripped = re.sub(r"(?:^|\s)--max-old-space-size=\d+\b", " ", existing_value).strip()
    stripped = re.sub(r"\s+", " ", stripped)
    return merge_node_options(stripped, f"--max-old-space-size={memory_mb}")


def wrangler_env(*, disable_proxy: bool = False) -> dict[str, str]:
    for directory in (
        WRANGLER_CONFIG_HOME,
        WRANGLER_CACHE_HOME,
        WRANGLER_DATA_HOME,
        WRANGLER_STATE_HOME,
        WRANGLER_LOG_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["XDG_CONFIG_HOME"] = str(WRANGLER_CONFIG_HOME)
    env["XDG_CACHE_HOME"] = str(WRANGLER_CACHE_HOME)
    env["XDG_DATA_HOME"] = str(WRANGLER_DATA_HOME)
    env["XDG_STATE_HOME"] = str(WRANGLER_STATE_HOME)
    env["WRANGLER_LOG_PATH"] = str(WRANGLER_LOG_DIR)
    if disable_proxy:
        for key in PROXY_ENV_KEYS:
            env.pop(key, None)
    return env


def npm_global_bin_dir() -> Path | None:
    result = run_cmd(["npm", "prefix", "-g"], cwd=SCRIPT_PATH.parent, env=npm_env())
    prefix = (result.stdout or "").strip()
    if not prefix:
        return None
    return npm_bin_dir(Path(prefix))


def ensure_wrangler_installed() -> None:
    if shutil.which("wrangler"):
        return

    if local_wrangler_path().exists():
        prepend_path(npm_bin_dir(NPM_FALLBACK_PREFIX_DIR))
        if shutil.which("wrangler"):
            return

    ensure_command("npm")
    print("\n未检测到 wrangler，开始自动安装：`npm install -g wrangler`")
    try:
        run_cmd(
            ["npm", "install", "-g", "wrangler"],
            cwd=SCRIPT_PATH.parent,
            capture_output=False,
            env=npm_env(),
        )
    except CommandError as exc:
        print("\n全局安装 wrangler 失败，改用脚本目录下的本地 npm prefix 重试...")
        try:
            run_cmd(
                ["npm", "install", "-g", "wrangler"],
                cwd=SCRIPT_PATH.parent,
                capture_output=False,
                env=npm_env(NPM_FALLBACK_PREFIX_DIR),
            )
        except CommandError as fallback_exc:
            raise SystemExit(
                "自动安装 wrangler 失败，请确认 npm 网络可用，并检查全局安装权限。\n"
                f"首次失败：{exc}\n\n"
                f"本地 prefix 重试失败：{fallback_exc}"
            ) from fallback_exc
        prepend_path(npm_bin_dir(NPM_FALLBACK_PREFIX_DIR))
    else:
        bin_dir = npm_global_bin_dir()
        if bin_dir and bin_dir.exists():
            prepend_path(bin_dir)

    if shutil.which("wrangler"):
        return

    raise SystemExit(
        "wrangler 已尝试自动安装，但当前环境仍无法找到 `wrangler`。"
        "请确认 npm 全局 bin 目录已经加入 PATH。"
    )


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    capture_output: bool = True,
    check: bool = True,
    input_text: str | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    if cwd is None:
        cwd = REPO_ROOT
    print(f"\n$ {shlex.join(cmd)}")
    result = subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        input=input_text,
        capture_output=capture_output,
        check=False,
        env=env,
    )
    if check and result.returncode != 0:
        output = ""
        if capture_output:
            output = (result.stdout or "") + (result.stderr or "")
        raise CommandError(
            f"命令执行失败 ({result.returncode}): {shlex.join(cmd)}\n{output}".rstrip()
        )
    return result


def run_json_cmd(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> Any:
    result = run_cmd(cmd, cwd=cwd, capture_output=True, env=env)
    stdout = (result.stdout or "").strip()
    if not stdout:
        raise CommandError(f"命令没有返回 JSON 输出: {shlex.join(cmd)}")
    stdout = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", stdout)
    parse_error: json.JSONDecodeError | None = None
    try:
        return json.loads(stdout)
    except json.JSONDecodeError as exc:
        parse_error = exc

    for marker in ("{", "["):
        start = stdout.find(marker)
        if start == -1:
            continue
        candidate = stdout[start:].strip()
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue

    raise CommandError(
        f"无法解析命令输出中的 JSON: {shlex.join(cmd)}\n{stdout}"
    ) from parse_error


def run_wrangler_cmd(
    args: list[str],
    *,
    cwd: Path | None = None,
    capture_output: bool = True,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    return run_cmd(
        ["wrangler", *args],
        cwd=cwd,
        capture_output=capture_output,
        input_text=input_text,
        env=wrangler_env(disable_proxy=WRANGLER_BYPASS_PROXY),
    )


def run_wrangler_json_cmd(args: list[str], *, cwd: Path | None = None) -> Any:
    return run_json_cmd(
        ["wrangler", *args],
        cwd=cwd,
        env=wrangler_env(disable_proxy=WRANGLER_BYPASS_PROXY),
    )


def normalize_oauth_callback_url(callback_url: str) -> str:
    parsed = urllib.parse.urlparse(callback_url.strip())
    if parsed.scheme != "http":
        raise SystemExit("OAuth 回调地址必须以 `http://` 开头。")
    if parsed.path != "/oauth/callback":
        raise SystemExit("OAuth 回调地址路径必须是 `/oauth/callback`。")
    query = urllib.parse.parse_qs(parsed.query)
    if not query.get("code") or not query.get("state"):
        raise SystemExit("OAuth 回调地址中缺少 `code` 或 `state` 参数。")
    port = parsed.port or 8976
    return urllib.parse.urlunparse(
        ("http", f"localhost:{port}", parsed.path, "", parsed.query, "")
    )


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def submit_oauth_callback(callback_url: str) -> None:
    local_url = normalize_oauth_callback_url(callback_url)
    opener = urllib.request.build_opener(NoRedirectHandler())
    request = urllib.request.Request(local_url, headers=DEFAULT_HTTP_HEADERS)
    try:
        with opener.open(request, timeout=15):
            pass
    except urllib.error.HTTPError as exc:
        if exc.code not in {301, 302, 303, 307, 308}:
            body = exc.read().decode("utf-8", errors="replace")
            raise SystemExit(
                "提交 OAuth 回调到本机 Wrangler 失败。\n"
                f"URL: {local_url}\n"
                f"HTTP {exc.code}: {body}"
            ) from exc
    except urllib.error.URLError as exc:
        raise SystemExit(
            "无法把 OAuth 回调发送到当前虚拟机上的 Wrangler 临时服务。"
            f"请确认脚本仍停留在登录等待阶段。\n{exc}"
        ) from exc


def prefer_automatic_oauth_callback() -> bool:
    has_remote_session = env_flag("SSH_CONNECTION") or env_flag("SSH_TTY")
    has_local_browser_hint = (
        env_flag("DISPLAY")
        or env_flag("WAYLAND_DISPLAY")
        or env_flag("BROWSER")
        or env_flag("WSL_INTEROP")
    )
    default_auto = has_local_browser_hint or not has_remote_session
    if AUTO_CONFIG_MODE:
        if default_auto:
            print("\n检测到 config.toml，当前环境看起来可直接在本机浏览器完成 Wrangler OAuth 回调。")
        else:
            print(
                "\n检测到 config.toml，当前环境看起来没有可用本机浏览器。"
                "脚本将自动进入手动粘贴 OAuth 回调 URL 的登录流程。"
            )
        return default_auto
    return prompt_yes_no(
        "当前环境是否可直接在本机浏览器完成 OAuth 回调？",
        default=default_auto,
    )


def login_with_automatic_callback() -> None:
    print("\nWrangler 尚未登录，开始执行 `wrangler login`...")
    run_wrangler_cmd(["login"], capture_output=False)


def login_with_pasted_callback() -> None:
    print("\nWrangler 尚未登录，开始执行 `wrangler login --browser=false`...")
    proc = subprocess.Popen(
        ["wrangler", "login", "--browser=false"],
        cwd=str(REPO_ROOT),
        text=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=wrangler_env(disable_proxy=WRANGLER_BYPASS_PROXY),
        bufsize=1,
    )
    auth_url: str | None = None
    assert proc.stdout is not None
    while True:
        line = proc.stdout.readline()
        if not line:
            break
        print(line, end="")
        normalized = strip_ansi(line).strip()
        marker = "Visit this link to authenticate:"
        if marker in normalized:
            auth_url = normalized.split(marker, 1)[1].strip()
            break

    if auth_url is None:
        try:
            remaining = proc.communicate(timeout=5)[0] or ""
        except subprocess.TimeoutExpired as exc:
            proc.kill()
            remaining = proc.communicate()[0] or ""
            raise SystemExit("Wrangler 登录流程未在预期时间内输出授权链接。") from exc
        if remaining:
            print(remaining, end="")
        if proc.returncode:
            raise CommandError(
                f"命令执行失败 ({proc.returncode}): wrangler login --browser=false"
            )
        raise SystemExit("Wrangler 登录流程没有输出 OAuth 授权地址。")

    print(
        textwrap.dedent(
            f"""
            请在物理机浏览器打开下面的授权链接并完成登录：
              {auth_url}

            授权完成后，浏览器会跳到一个无法访问的地址，形如：
              http://localhost:8976/oauth/callback?code=...&state=...

            请把这条完整 URL 直接粘贴到这里，脚本会自动转发给当前虚拟机里的 Wrangler。
            """
        ).strip()
    )
    callback_url = prompt_text("OAuth 回调 URL")
    submit_oauth_callback(callback_url)
    print("已将 OAuth 回调发送到当前虚拟机，等待 Wrangler 完成登录...")

    try:
        remaining = proc.communicate(timeout=30)[0] or ""
    except subprocess.TimeoutExpired as exc:
        proc.kill()
        remaining = proc.communicate()[0] or ""
        if remaining:
            print(remaining, end="")
        raise SystemExit("Wrangler 在收到 OAuth 回调后仍未在预期时间内完成登录。") from exc
    if remaining:
        print(remaining, end="")
    if proc.returncode != 0:
        raise CommandError(
            f"命令执行失败 ({proc.returncode}): wrangler login --browser=false"
        )


def announce_wrangler_proxy_bypass() -> None:
    if not WRANGLER_BYPASS_PROXY or not has_proxy_env():
        return
    print(
        "\n检测到当前环境设置了代理。"
        "脚本接下来调用 `wrangler whoami --json`、`wrangler login` 以及其他 Wrangler 命令时，"
        "会在子进程里临时绕过这些代理，以避免 Cloudflare 鉴权异常。"
        "这不会修改你当前 shell 的真实代理环境。"
    )


def read_cloudflare_api_token() -> str:
    env_token = read_env_token("CLOUDFLARE_API_TOKEN")
    if env_token:
        return env_token

    pattern = re.compile(r'^oauth_token\s*=\s*"(.+)"\s*$')
    for path in WRANGLER_TOKEN_PATHS:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            match = pattern.match(line.strip())
            if match:
                return match.group(1)
    raise SystemExit(
        "无法找到 Cloudflare API Token。"
        "请先设置 `CLOUDFLARE_API_TOKEN`，或执行 `wrangler login`。"
    )


def handle_cloudflare_api_error(exc: CloudflareApiError) -> None:
    message = str(exc)
    if message in {"Authentication error", "Invalid access token"} and not read_env_token("CLOUDFLARE_API_TOKEN"):
        raise SystemExit(
            "当前脚本访问 Cloudflare REST API 时鉴权失败。\n"
            "你当前的 `wrangler login` 凭据不足以直接调用这些 REST API，"
            "请显式设置环境变量 `CLOUDFLARE_API_TOKEN` 后重试。"
        ) from exc
    if "only accessible using TLS" in message:
        raise SystemExit(
            "当前脚本访问 Cloudflare REST API 时被本地代理劫持成了非 TLS 请求。\n"
            "请临时取消 `http_proxy` / `https_proxy`，或者让脚本绕过该代理后重试。"
        ) from exc
    raise exc


def cf_api(
    token: str,
    method: str,
    path: str,
    *,
    query: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
) -> Any:
    base_url = f"https://api.cloudflare.com/client/v4/{path.lstrip('/')}"
    if query:
        base_url = f"{base_url}?{urllib.parse.urlencode(query)}"
    headers = {
        **DEFAULT_HTTP_HEADERS,
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(base_url, data=data, headers=headers, method=method.upper())
    try:
        with urlopen_with_retries(request, timeout=30, disable_proxy=True) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            payload_json = json.loads(body)
            errors = payload_json.get("errors") or []
            message = errors[0].get("message") if errors else body
        except json.JSONDecodeError:
            payload_json = {}
            errors = []
            message = body
        api_exc = CloudflareApiError(message, status_code=exc.code, errors=errors)
        handle_cloudflare_api_error(api_exc)
        raise api_exc from exc
    payload_json = json.loads(body)
    if not payload_json.get("success", False):
        errors = payload_json.get("errors") or []
        message = errors[0].get("message") if errors else json.dumps(payload_json, ensure_ascii=False)
        api_exc = CloudflareApiError(message, errors=errors)
        handle_cloudflare_api_error(api_exc)
        raise api_exc
    return payload_json.get("result")


def doh_query(name: str, record_type: str) -> list[str]:
    url = (
        "https://cloudflare-dns.com/dns-query?"
        + urllib.parse.urlencode({"name": name, "type": record_type})
    )
    request = urllib.request.Request(
        url,
        headers={**DEFAULT_HTTP_HEADERS, "Accept": "application/dns-json"},
    )
    with urlopen_with_retries(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    answers = payload.get("Answer") or []
    return [str(item.get("data", "")).strip() for item in answers if item.get("data")]


def http_get_json(url: str, headers: dict[str, str] | None = None) -> Any:
    merged_headers = dict(DEFAULT_HTTP_HEADERS)
    if headers:
        merged_headers.update(headers)
    request = urllib.request.Request(url, headers=merged_headers)
    with urlopen_with_retries(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def http_get_text(url: str, headers: dict[str, str] | None = None) -> str:
    merged_headers = dict(DEFAULT_HTTP_HEADERS)
    if headers:
        merged_headers.update(headers)
    request = urllib.request.Request(url, headers=merged_headers)
    with urlopen_with_retries(request, timeout=30) as response:
        return response.read().decode("utf-8")


def http_post_json(url: str, payload: Any, headers: dict[str, str] | None = None) -> Any:
    merged_headers = {**DEFAULT_HTTP_HEADERS, "Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        merged_headers.update(headers)
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=merged_headers,
        method="POST",
    )
    with urlopen_with_retries(request, timeout=30) as response:
        raw = response.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def http_delete_json(url: str, headers: dict[str, str] | None = None) -> Any:
    merged_headers = dict(DEFAULT_HTTP_HEADERS)
    if headers:
        merged_headers.update(headers)
    request = urllib.request.Request(url, headers=merged_headers, method="DELETE")
    with urlopen_with_retries(request, timeout=30) as response:
        raw = response.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    print(f"已写入 {path.relative_to(REPO_ROOT)}")


def render_worker_config(
    *,
    worker_name: str,
    worker_domain: str,
    frontend_url: str,
    root_domain: str,
    d1_name: str,
    d1_id: str,
    default_lang: str,
    prefix: str,
    enable_user_create_email: bool,
    disable_anonymous_user_create_email: bool,
    enable_user_delete_email: bool,
    admin_contact: str | None,
) -> str:
    lines = [
        'name = "{}"'.format(worker_name),
        'main = "src/worker.ts"',
        'compatibility_date = "2025-04-01"',
        'compatibility_flags = [ "nodejs_compat" ]',
        "keep_vars = true",
        "",
        "routes = [",
        f'  {{ pattern = "{worker_domain}", custom_domain = true }},',
        "]",
        "",
        "[vars]",
        f'DEFAULT_LANG = "{default_lang}"',
        f'PREFIX = "{prefix}"',
        f'DEFAULT_DOMAINS = ["{root_domain}"]',
        f'DOMAINS = ["{root_domain}"]',
        'BLACK_LIST = ""',
        f"ENABLE_USER_CREATE_EMAIL = {bool_to_toml(enable_user_create_email)}",
        f"DISABLE_ANONYMOUS_USER_CREATE_EMAIL = {bool_to_toml(disable_anonymous_user_create_email)}",
        f"ENABLE_USER_DELETE_EMAIL = {bool_to_toml(enable_user_delete_email)}",
        f'FRONTEND_URL = "{frontend_url}"',
    ]
    if admin_contact:
        lines.append(f'ADMIN_CONTACT = "{admin_contact}"')
    lines.extend(
        [
            "",
            "[[d1_databases]]",
            'binding = "DB"',
            f'database_name = "{d1_name}"',
            f'database_id = "{d1_id}"',
            "",
        ]
    )
    return "\n".join(lines)


def render_pages_config(*, pages_project: str, worker_name: str) -> str:
    return textwrap.dedent(
        f"""\
        name = "{pages_project}"
        pages_build_output_dir = "../frontend/dist"
        compatibility_date = "2024-05-13"

        [[services]]
        binding = "BACKEND"
        service = "{worker_name}"
        environment = "production"
        """
    )


def render_frontend_pages_env() -> str:
    return "VITE_API_BASE=\nVITE_CF_WEB_ANALY_TOKEN=\n"


def ensure_wrangler_login() -> dict[str, Any]:
    api_token = read_env_token("CLOUDFLARE_API_TOKEN")
    announce_wrangler_proxy_bypass()
    try:
        whoami = run_wrangler_json_cmd(["whoami", "--json"])
        if whoami.get("loggedIn"):
            return whoami
    except Exception as exc:
        if api_token:
            raise SystemExit(
                "检测到 `CLOUDFLARE_API_TOKEN`，但 Wrangler 认证失败。"
                "请确认 Token 有效，且具有当前安装流程所需权限。"
            ) from exc

    if api_token:
        raise SystemExit(
            "检测到 `CLOUDFLARE_API_TOKEN`，但 `wrangler whoami --json` 未返回已登录状态。"
            "请确认 Token 有效，且具有当前安装流程所需权限。"
        )

    if prefer_automatic_oauth_callback():
        login_with_automatic_callback()
    else:
        login_with_pasted_callback()
    whoami = run_wrangler_json_cmd(["whoami", "--json"])
    if not whoami.get("loggedIn"):
        raise SystemExit("Wrangler 登录未成功完成。")
    return whoami


def select_account(whoami: dict[str, Any], account_id: str | None) -> dict[str, Any]:
    accounts = whoami.get("accounts") or []
    if not accounts:
        raise SystemExit("`wrangler whoami --json` 没有返回任何 Cloudflare 账号。")
    if account_id:
        for account in accounts:
            if account.get("id") == account_id:
                return account
        raise SystemExit(f"未找到指定的 Cloudflare 账号: {account_id}")
    if len(accounts) == 1:
        return accounts[0]
    if AUTO_CONFIG_MODE:
        raise SystemExit(
            "检测到 config.toml，但当前 Cloudflare 凭据下有多个账号。"
            "请在 config.toml 中补充 `account_id`。"
        )
    print("\n请选择要使用的 Cloudflare 账号：")
    for index, account in enumerate(accounts, start=1):
        print(f"  {index}. {account['name']} ({account['id']})")
    while True:
        raw = input("账号编号: ").strip()
        try:
            index = int(raw)
        except ValueError:
            index = 0
        if 1 <= index <= len(accounts):
            return accounts[index - 1]
        print("选择无效，请重新输入。")


def resolve_zone(token: str, root_domain: str, account_id: str | None = None) -> dict[str, Any]:
    query = {"name": root_domain}
    if account_id:
        query["account.id"] = account_id
    zones = cf_api(token, "GET", "/zones", query=query)
    if not zones:
        raise SystemExit(f"未找到该域名对应的 Cloudflare Zone: {root_domain}")
    return zones[0]


def ensure_dependencies(skip_install: bool) -> None:
    if skip_install:
        return
    run_cmd(
        ["npm", "install", "--no-package-lock"],
        cwd=WORKER_DIR,
        capture_output=False,
        env=npm_env(),
    )
    run_cmd(
        ["npm", "install", "--no-package-lock"],
        cwd=FRONTEND_DIR,
        capture_output=False,
        env=npm_env(),
    )


def list_d1_databases() -> list[dict[str, Any]]:
    result = run_wrangler_json_cmd(["d1", "list", "--json"])
    return result if isinstance(result, list) else []


def ensure_d1_database(name: str, location: str | None) -> str:
    for item in list_d1_databases():
        if item.get("name") == name:
            print(f"复用现有 D1 数据库: {name}")
            return item["uuid"]
    cmd = ["wrangler", "d1", "create", name]
    if location:
        cmd.extend(["--location", location])
    run_wrangler_cmd(cmd[1:], cwd=WORKER_DIR, capture_output=False)
    for item in list_d1_databases():
        if item.get("name") == name:
            return item["uuid"]
    raise SystemExit(f"无法创建或定位 D1 数据库: {name}")


def initialize_d1_database(database_ref: str = "DB") -> None:
    run_cmd(
        ["wrangler", "d1", "execute", database_ref, f"--file={DB_SCHEMA_PATH}", "--remote", "-y"],
        cwd=WORKER_DIR,
        capture_output=False,
        env=wrangler_env(disable_proxy=True),
    )


def put_worker_secret(key: str, value: str) -> None:
    run_wrangler_cmd(
        ["secret", "put", key, "--config", str(WORKER_DIR / "wrangler.toml")],
        cwd=REPO_ROOT,
        capture_output=False,
        input_text=value + "\n",
    )


def deploy_worker() -> None:
    run_wrangler_cmd(["deploy", "--minify"], cwd=WORKER_DIR, capture_output=False)


def build_frontend(frontend_build_memory_mb: int) -> None:
    env = npm_env()
    env["NODE_OPTIONS"] = set_node_max_old_space_size(
        env.get("NODE_OPTIONS", ""),
        frontend_build_memory_mb,
    )
    print(f"前端构建使用 Node 堆内存上限: {frontend_build_memory_mb} MB")
    try:
        run_cmd(
            ["npm", "run", "build:pages"],
            cwd=FRONTEND_DIR,
            capture_output=False,
            env=env,
        )
    except CommandError as exc:
        if "heap out of memory" in str(exc).lower():
            raise SystemExit(
                "前端构建失败：Node.js 堆内存不足。\n"
                f"当前构建内存上限: {frontend_build_memory_mb} MB\n"
                "请提高服务器可用内存 / Swap，或在 config.toml 中调大 `frontend_build_memory_mb` 后重试。"
            ) from exc
        raise


def list_pages_projects() -> list[dict[str, Any]]:
    result = run_wrangler_json_cmd(["pages", "project", "list", "--json"])
    return result if isinstance(result, list) else []


def ensure_pages_project(name: str, production_branch: str) -> None:
    validate_pages_project_name(name)
    for item in list_pages_projects():
        if item.get("Project Name") == name:
            print(f"复用现有 Pages 项目: {name}")
            return
    run_wrangler_cmd(
        ["pages", "project", "create", name, "--production-branch", production_branch],
        cwd=REPO_ROOT,
        capture_output=False,
    )


def deploy_pages(project_name: str, branch: str) -> None:
    run_wrangler_cmd(
        [
            "pages",
            "deploy",
            "--project-name",
            project_name,
            "--branch",
            branch,
            "--commit-dirty=true",
        ],
        cwd=PAGES_DIR,
        capture_output=False,
    )


def wait_for_worker_health(worker_domain: str, timeout_seconds: int = 180) -> None:
    url = f"https://{worker_domain}/health_check"
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            body = http_get_text(url).strip()
            if body == "OK":
                print(f"Worker 健康检查通过: {url}")
                return
        except Exception:
            pass
        print(f"等待 Worker 健康检查通过: {url}")
        time.sleep(5)
    raise SystemExit(f"Worker 在限定时间内未通过健康检查: {url}")


def wait_for_admin_ready(worker_domain: str, admin_password: str, timeout_seconds: int = 180) -> None:
    url = f"https://{worker_domain}/admin/user_settings"
    headers = {"x-admin-auth": admin_password}
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            http_get_json(url, headers=headers)
            print("Admin API 已就绪。")
            return
        except Exception:
            pass
        print("等待管理员密码 Secret 生效...")
        time.sleep(5)
    raise SystemExit("Admin API 在限定时间内未就绪。")


def get_pages_domain_status(token: str, account_id: str, project_name: str, pages_domain: str) -> dict[str, Any] | None:
    try:
        result = cf_api(
            token,
            "GET",
            f"/accounts/{account_id}/pages/projects/{project_name}/domains/{pages_domain}",
        )
        return result
    except CloudflareApiError as exc:
        if exc.status_code == 404:
            return None
        raise


def ensure_pages_custom_domain(token: str, account_id: str, project_name: str, pages_domain: str) -> None:
    result = get_pages_domain_status(token, account_id, project_name, pages_domain)
    if result is None:
        cf_api(
            token,
            "POST",
            f"/accounts/{account_id}/pages/projects/{project_name}/domains",
            payload={"name": pages_domain},
        )
        print(f"已提交 Pages 自定义域名绑定请求: {pages_domain}")


def wait_for_pages_custom_domain_active(
    token: str,
    account_id: str,
    project_name: str,
    pages_domain: str,
    interval_seconds: int,
) -> None:
    target = f"{project_name}.pages.dev"
    print(
        textwrap.dedent(
            f"""
            Pages 自定义域名步骤：
              1. 打开 Cloudflare 控制台 -> Workers & Pages -> {project_name} -> Custom domains
              2. 确认已经添加 {pages_domain}
              3. 如果 Cloudflare 要求补 DNS，请添加：
                 CNAME {pages_domain} -> {target}
              4. 脚本会持续轮询，直到该域名变为可用
            """
        ).strip()
    )
    while True:
        result = get_pages_domain_status(token, account_id, project_name, pages_domain)
        if not result:
            print(f"Pages 自定义域名 {pages_domain} 还未显示，继续重试...")
            time.sleep(interval_seconds)
            continue
        status = result.get("status", "unknown")
        if status == "active":
            print(f"Pages 自定义域名已生效: https://{pages_domain}")
            return
        verification = result.get("verification_data") or {}
        error_message = verification.get("error_message") or "无更多细节"
        print(f"Pages 自定义域名状态: {status}（{error_message}）")
        time.sleep(interval_seconds)


def wait_for_pages_frontend_ready(pages_domain: str, timeout_seconds: int = 180) -> None:
    url = f"https://{pages_domain}/open_api/settings"
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            payload = http_get_json(url)
            if isinstance(payload, dict) and payload.get("domains") is not None:
                print(f"Pages 前端已可访问: {url}")
                return
        except Exception:
            pass
        print(f"等待 Pages 前端可访问: {url}")
        time.sleep(5)
    raise SystemExit(f"Pages 前端在限定时间内未就绪: {url}")


def email_routing_dns_ready(root_domain: str) -> tuple[bool, list[str], list[str]]:
    try:
        mx_records = doh_query(root_domain, "MX")
    except Exception:
        mx_records = []
    try:
        txt_records = doh_query(root_domain, "TXT")
    except Exception:
        txt_records = []
    normalized_mx = [item.lower().rstrip(".") for item in mx_records]
    has_route1 = any("route1.mx.cloudflare.net" in item for item in normalized_mx)
    has_route2 = any("route2.mx.cloudflare.net" in item for item in normalized_mx)
    return has_route1 and has_route2, mx_records, txt_records


def wait_for_email_routing_dns(root_domain: str, interval_seconds: int) -> None:
    ready, mx_records, txt_records = email_routing_dns_ready(root_domain)
    if ready:
        print(f"{root_domain} 的 Email Routing MX 记录已生效。")
        if txt_records:
            print(f"当前观察到的 TXT 记录: {', '.join(txt_records)}")
        return

    print(
        textwrap.dedent(
            f"""
            Email Routing DNS 步骤：
              1. 打开 Cloudflare 控制台 -> {root_domain} -> Email -> Email Routing
              2. 启用 Email Routing
              3. 按 Cloudflare 提示补齐 Email 所需 DNS 记录
              4. 脚本会轮询公共 DNS，直到检测到 Cloudflare 的 MX 记录
            """
        ).strip()
    )
    while True:
        ready, mx_records, txt_records = email_routing_dns_ready(root_domain)
        if ready:
            print(f"{root_domain} 的 Email Routing MX 记录已生效。")
            if txt_records:
                print(f"当前观察到的 TXT 记录: {', '.join(txt_records)}")
            return
        print("等待 Email Routing DNS 记录生效...")
        if mx_records:
            print(f"当前 MX 记录: {', '.join(mx_records)}")
        time.sleep(interval_seconds)


def admin_get(worker_domain: str, admin_password: str, path: str) -> Any:
    return http_get_json(
        f"https://{worker_domain}{path}",
        headers={"x-admin-auth": admin_password},
    )


def admin_post(worker_domain: str, admin_password: str, path: str, payload: Any) -> Any:
    return http_post_json(
        f"https://{worker_domain}{path}",
        payload,
        headers={"x-admin-auth": admin_password},
    )


def configure_user_settings(worker_domain: str, admin_password: str, allow_user_register: bool) -> None:
    current = admin_get(worker_domain, admin_password, "/admin/user_settings")
    if not isinstance(current, dict):
        current = {}
    current.setdefault("enableMailVerify", False)
    current.setdefault("verifyMailSender", "")
    current.setdefault("enableMailAllowList", False)
    current.setdefault("mailAllowList", [])
    current.setdefault("maxAddressCount", 5)
    current.setdefault("enableEmailCheckRegex", False)
    current.setdefault("emailCheckRegex", "")
    current["enable"] = allow_user_register
    admin_post(worker_domain, admin_password, "/admin/user_settings", current)
    print(f"用户注册开关已设置为: {bool_to_zh(allow_user_register)}")


def linuxdo_oauth_callback_url(pages_domain: str) -> str:
    return f"https://{pages_domain}/user/oauth2/callback"


def prompt_linuxdo_oauth2_config(pages_domain: str, config: dict[str, Any]) -> tuple[bool, str, str]:
    enabled = resolve_bool_setting(
        config=config,
        key="oauth_linuxdo",
        prompt_label="是否配置 LINUX DO OAuth2 登录？",
        default=False,
    )
    if not enabled:
        return False, "", ""

    callback_url = linuxdo_oauth_callback_url(pages_domain)
    print(
        textwrap.dedent(
            f"""
            LINUX DO OAuth2 配置步骤：
              1. 打开 https://connect.linux.do 创建 OAuth2 应用
              2. 回调地址请填写：
                 {callback_url}
              3. 创建完成后，把 Client ID 和 Client Secret 输入到下面
              4. 注意：LINUX DO 用户首次 OAuth2 登录时，项目会自动创建/更新对应本地账号
            """
        ).strip()
    )
    client_id = resolve_string_setting(
        cli_value=None,
        config=config,
        key="client_id",
        prompt_label="LINUX DO Client ID",
        required=True,
    )
    client_secret = None
    if config_has_value(config, "client_secret"):
        client_secret = coerce_config_str(config["client_secret"], "client_secret")
    elif AUTO_CONFIG_MODE:
        raise SystemExit("检测到 config.toml，且 `oauth_linuxdo = true`，但缺少必要配置: client_secret")
    else:
        client_secret = prompt_hidden_text("LINUX DO Client Secret")
    assert client_id is not None
    assert client_secret is not None
    return True, client_id, client_secret


def build_linuxdo_oauth2_setting(
    *,
    pages_domain: str,
    client_id: str,
    client_secret: str,
) -> dict[str, Any]:
    return {
        "name": LINUXDO_OAUTH2_NAME,
        "icon": LINUXDO_OAUTH2_ICON,
        "clientID": client_id,
        "clientSecret": client_secret,
        "authorizationURL": LINUXDO_AUTHORIZATION_URL,
        "accessTokenURL": LINUXDO_ACCESS_TOKEN_URL,
        "accessTokenFormat": "urlencoded",
        "userInfoURL": LINUXDO_USER_INFO_URL,
        "redirectURL": linuxdo_oauth_callback_url(pages_domain),
        "logoutURL": "",
        "userEmailKey": "id",
        "enableEmailFormat": True,
        "userEmailFormat": "^(.+)$",
        "userEmailReplace": "linux_do_$1@oauth.linux.do",
        "scope": LINUXDO_SCOPE,
        "enableMailAllowList": False,
        "mailAllowList": [],
    }


def is_linuxdo_oauth2_setting(setting: dict[str, Any]) -> bool:
    name = str(setting.get("name", "")).strip().lower()
    authorization_url = str(setting.get("authorizationURL", "")).strip()
    access_token_url = str(setting.get("accessTokenURL", "")).strip()
    user_info_url = str(setting.get("userInfoURL", "")).strip()
    return (
        name in {"linux do", "linuxdo"}
        or (
            authorization_url == LINUXDO_AUTHORIZATION_URL
            and access_token_url == LINUXDO_ACCESS_TOKEN_URL
            and user_info_url == LINUXDO_USER_INFO_URL
        )
    )


def configure_linuxdo_oauth2(
    worker_domain: str,
    admin_password: str,
    pages_domain: str,
    client_id: str,
    client_secret: str,
) -> None:
    current = admin_get(worker_domain, admin_password, "/admin/user_oauth2_settings")
    settings = current if isinstance(current, list) else []
    desired = build_linuxdo_oauth2_setting(
        pages_domain=pages_domain,
        client_id=client_id,
        client_secret=client_secret,
    )

    updated: list[dict[str, Any]] = []
    replaced = False
    for item in settings:
        if not isinstance(item, dict):
            continue
        if is_linuxdo_oauth2_setting(item):
            merged = dict(item)
            merged.update(desired)
            for key in ("enableMailAllowList", "mailAllowList", "logoutURL"):
                if key in item:
                    merged[key] = item[key]
            updated.append(merged)
            replaced = True
        else:
            updated.append(item)
    if not replaced:
        updated.append(desired)

    admin_post(worker_domain, admin_password, "/admin/user_oauth2_settings", updated)
    print(f"已写入 LINUX DO OAuth2 配置，回调地址: {desired['redirectURL']}")


def build_runtime_config_snapshot(
    existing_config: dict[str, Any],
    *,
    repo_root: Path,
    repo_url: str,
    root_domain: str,
    admin_password: str,
    account_id: str | None,
    worker_name: str,
    worker_domain: str,
    pages_project: str,
    pages_domain: str,
    d1_name: str,
    d1_location: str | None,
    prefix: str,
    default_lang: str,
    admin_contact: str | None,
    production_branch: str,
    wait_seconds: int,
    probe_timeout: int,
    frontend_build_memory_mb: int,
    insecure_ssl: bool,
    skip_install: bool,
    require_login_to_create: bool,
    allow_user_register: bool,
    linuxdo_oauth_enabled: bool,
    linuxdo_client_id: str,
    linuxdo_client_secret: str,
    jwt_secret: str,
) -> dict[str, Any]:
    snapshot = dict(existing_config)
    snapshot.update(
        {
            "domain": root_domain,
            "admin_password": admin_password,
            "repo_dir": str(repo_root),
            "repo_url": repo_url,
            "account_id": account_id,
            "worker_name": worker_name,
            "worker_domain": worker_domain,
            "pages_project": pages_project,
            "pages_domain": pages_domain,
            "d1_name": d1_name,
            "d1_location": d1_location,
            "prefix": prefix,
            "default_lang": default_lang,
            "admin_contact": admin_contact,
            "production_branch": production_branch,
            "wait_seconds": wait_seconds,
            "probe_timeout": probe_timeout,
            "frontend_build_memory_mb": frontend_build_memory_mb,
            "insecure_ssl": insecure_ssl,
            "skip_install": skip_install,
            "require_login_to_create": require_login_to_create,
            "allow_user_register": allow_user_register,
            "oauth_linuxdo": linuxdo_oauth_enabled,
            "jwt": jwt_secret,
        }
    )
    if linuxdo_oauth_enabled:
        snapshot["client_id"] = linuxdo_client_id
        snapshot["client_secret"] = linuxdo_client_secret
    else:
        snapshot.pop("client_id", None)
        snapshot.pop("client_secret", None)
    return snapshot


def maybe_create_initial_users(worker_domain: str, admin_password: str) -> list[str]:
    created: list[str] = []
    if AUTO_CONFIG_MODE:
        print("检测到 config.toml，全自动模式下不会交互创建初始登录用户。")
        return created
    if not prompt_yes_no("现在创建一个初始登录用户吗？", default=False):
        return created
    while True:
        email = prompt_text("初始用户邮箱")
        password = prompt_password_twice(f"{email} 的密码")
        admin_post(
            worker_domain,
            admin_password,
            "/admin/users",
            {"email": email, "password": sha256_hex(password)},
        )
        created.append(email)
        print(f"已创建用户: {email}")
        if not prompt_yes_no("继续创建下一个登录用户吗？", default=False):
            break
    return created


def create_probe_mailbox(worker_domain: str, admin_password: str, root_domain: str) -> dict[str, Any]:
    return admin_post(
        worker_domain,
        admin_password,
        "/admin/new_address",
        {
            "name": f"probe{random_suffix(8)}",
            "domain": root_domain,
            "enablePrefix": True,
        },
    )


def poll_probe_mailbox(
    worker_domain: str,
    jwt_token: str,
    address: str,
    attempts: int,
    interval_seconds: int,
) -> bool:
    headers = {"Authorization": f"Bearer {jwt_token}"}
    for attempt in range(1, attempts + 1):
        mailbox = http_get_json(f"https://{worker_domain}/api/mails?limit=1&offset=0", headers=headers)
        results = mailbox.get("results") or []
        if results:
            first = results[0]
            sender = first.get("source", "unknown")
            subject = first.get("subject", "(no subject)")
            print(f"已收到测试邮件，发件人: {sender}，主题: {subject}")
            return True
        print(
            f"等待测试邮件送达 {address} "
            f"({attempt}/{attempts}，每次等待 {interval_seconds} 秒)..."
        )
        if attempt < attempts:
            time.sleep(interval_seconds)
    print(f"在限定轮询次数内未收到发送到 {address} 的测试邮件。")
    return False


def wait_for_email_probe(
    worker_domain: str,
    worker_name: str,
    admin_password: str,
    root_domain: str,
    interval_seconds: int,
    timeout_seconds: int,
) -> dict[str, Any]:
    _ = interval_seconds
    _ = timeout_seconds
    probe = create_probe_mailbox(worker_domain, admin_password, root_domain)
    address = probe.get("address")
    jwt_token = probe.get("jwt")
    if not address:
        raise SystemExit("无法创建用于验证 Email Routing 的探测邮箱。")
    print(
        textwrap.dedent(
            f"""
            Email Routing Catch-all 步骤：
              1. 打开 Cloudflare 控制台 -> {root_domain} -> Email -> Email Routing -> Routes
              2. 把 Catch-all 设置为发送到下方 Worker
                 Worker: {worker_name}
              3. 已成功创建探测邮箱，说明当前安装流程已走通到 Catch-all 验证阶段：
                 {address}
              4. 默认不会执行收件测试；如你选择开启，脚本最多轮询 10 次，每次 30 秒
              5. 无论是否测试，脚本最后都会自动删除该探测邮箱
            """
        ).strip()
    )
    print(f"已创建探测邮箱: {address}")
    test_performed = False
    test_passed = False

    should_test = False
    if AUTO_CONFIG_MODE:
        print("检测到 config.toml，全自动模式默认跳过探测邮箱收件测试。")
    elif jwt_token:
        should_test = prompt_yes_no("现在进行一次探测邮箱收件测试吗？", default=False)

    if jwt_token and should_test:
        test_performed = True
        print(
            textwrap.dedent(
                f"""
                收件测试步骤：
                  1. 用任意外部邮箱向下方地址发送一封测试邮件：
                     {address}
                  2. 脚本会轮询 {DEFAULT_PROBE_POLL_ATTEMPTS} 次，每次 {DEFAULT_PROBE_POLL_INTERVAL_SECONDS} 秒
                  3. 若仍未收到邮件，脚本会自动删除探测邮箱并继续完成流程
                """
            ).strip()
        )
        test_passed = poll_probe_mailbox(
            worker_domain,
            str(jwt_token),
            str(address),
            DEFAULT_PROBE_POLL_ATTEMPTS,
            DEFAULT_PROBE_POLL_INTERVAL_SECONDS,
        )

    if jwt_token:
        try:
            http_delete_json(
                f"https://{worker_domain}/api/delete_address",
                headers={"Authorization": f"Bearer {jwt_token}"},
            )
            print(f"已自动删除探测邮箱: {address}")
        except Exception:
            print(f"警告：自动删除探测邮箱失败: {address}")
    else:
        print(f"警告：探测邮箱缺少 JWT，无法自动删除: {address}")

    return {
        "address": str(address),
        "test_performed": test_performed,
        "test_passed": test_passed,
    }


def collect_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="cloudflare_temp_email 一键安装脚本。",
        usage="python3 %(prog)s [参数]",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        add_help=False,
        epilog=textwrap.dedent(
            """\
            示例：
              python3 scripts/install_cloudflare_temp_email.py \\
                --domain example.com \\
                --worker-domain email-api.example.com \\
                --pages-domain email.example.com

            独立运行示例：
              python3 install_cloudflare_temp_email.py \\
                --repo-dir ./cloudflare_temp_email \\
                --domain example.com
            """
        ),
    )
    parser._positionals.title = "位置参数"
    parser._optionals.title = "可选参数"
    parser.add_argument("-h", "--help", action="help", help="显示帮助信息并退出")
    parser.add_argument(
        "--repo-dir",
        help=(
            "本地 cloudflare_temp_email 源码目录。"
            "如果目录不存在或不是有效仓库，脚本会自动 clone 到这里。"
        ),
    )
    parser.add_argument(
        "--repo-url",
        default=None,
        help="本地缺少源码时用于 clone 的仓库地址",
    )
    parser.add_argument("--domain", help="主域名，例如: example.com")
    parser.add_argument("--worker-domain", help="Worker 自定义域名，例如: email-api.example.com")
    parser.add_argument("--pages-domain", help="Pages 自定义域名，例如: email.example.com")
    parser.add_argument("--account-id", help="存在多个 Cloudflare 账号时，指定使用的账号 ID")
    parser.add_argument("--worker-name", help="自定义 Worker 服务名")
    parser.add_argument("--pages-project", help="自定义 Pages 项目名")
    parser.add_argument("--d1-name", help="自定义 D1 数据库名")
    parser.add_argument("--prefix", default=None, help="生成邮箱地址时使用的默认前缀；留空表示不设置")
    parser.add_argument("--default-lang", default=None, choices=["zh", "en"], help="Worker 默认语言")
    parser.add_argument("--admin-contact", help="页面中展示的管理员联系方式")
    parser.add_argument("--d1-location", choices=["weur", "eeur", "apac", "oc", "wnam", "enam"], help="可选的 D1 区域提示")
    parser.add_argument("--production-branch", default=None, help="Pages 生产分支名称")
    parser.add_argument("--wait-seconds", type=int, default=None, help="手动配置步骤的轮询间隔秒数")
    parser.add_argument(
        "--probe-timeout",
        type=int,
        default=None,
        help="保留兼容参数；当前探测收件测试固定轮询 10 次，每次 30 秒",
    )
    parser.add_argument(
        "--frontend-build-memory-mb",
        type=int,
        default=None,
        help="前端构建时为 Node.js 指定的堆内存上限（MB）",
    )
    parser.add_argument(
        "--insecure-ssl",
        action="store_true",
        help="关闭 Python urllib 的 HTTPS 证书校验，仅用于兼容异常环境",
    )
    parser.add_argument("--skip-install", action="store_true", help="跳过 worker/frontend 的 npm install")
    return parser.parse_args()


def main() -> None:
    args = collect_args()
    config = load_auto_config()
    config_insecure_ssl = coerce_config_bool(config["insecure_ssl"], "insecure_ssl") if "insecure_ssl" in config else False
    insecure_ssl = args.insecure_ssl or config_insecure_ssl or os.environ.get("INSTALLER_INSECURE_SSL") == "1"
    configure_ssl(insecure_ssl)
    skip_install = args.skip_install or (coerce_config_bool(config["skip_install"], "skip_install") if "skip_install" in config else False)
    wait_seconds = resolve_int_setting(
        cli_value=args.wait_seconds,
        config=config,
        key="wait_seconds",
        default=DEFAULT_WAIT_SECONDS,
    )
    probe_timeout = resolve_int_setting(
        cli_value=args.probe_timeout,
        config=config,
        key="probe_timeout",
        default=DEFAULT_PROBE_TIMEOUT,
    )
    frontend_build_memory_mb = resolve_int_setting(
        cli_value=args.frontend_build_memory_mb,
        config=config,
        key="frontend_build_memory_mb",
        default=auto_frontend_build_memory_mb(),
    )
    repo_url = resolve_string_setting(
        cli_value=args.repo_url,
        config=config,
        key="repo_url",
        default=DEFAULT_REPO_URL,
    )
    repo_dir = resolve_string_setting(
        cli_value=args.repo_dir,
        config=config,
        key="repo_dir",
    )
    if args.repo_dir is None and config_has_value(config, "repo_dir") and repo_dir:
        repo_dir_path = Path(repo_dir).expanduser()
        if not repo_dir_path.is_absolute():
            repo_dir = str((CONFIG_TOML_PATH.parent / repo_dir_path).resolve())
    account_id = resolve_string_setting(
        cli_value=args.account_id,
        config=config,
        key="account_id",
        default=read_env_token("CLOUDFLARE_ACCOUNT_ID"),
    )
    prefix = resolve_prefix_setting(
        cli_value=args.prefix,
        config=config,
        prompt_if_missing=False,
    )
    default_lang = resolve_string_setting(
        cli_value=args.default_lang,
        config=config,
        key="default_lang",
        default="zh",
    )
    production_branch = resolve_string_setting(
        cli_value=args.production_branch,
        config=config,
        key="production_branch",
        default="production",
    )
    admin_contact = resolve_string_setting(
        cli_value=args.admin_contact,
        config=config,
        key="admin_contact",
    )
    d1_location = resolve_string_setting(
        cli_value=args.d1_location,
        config=config,
        key="d1_location",
    )
    assert repo_url is not None
    assert default_lang is not None
    assert production_branch is not None

    ensure_command("python3")
    ensure_command("node")
    ensure_command("npm")
    ensure_supported_node_version()
    ensure_wrangler_installed()
    repo_root = prepare_repo(repo_dir, repo_url)

    root_domain = resolve_string_setting(
        cli_value=args.domain,
        config=config,
        key="domain",
        prompt_label="主域名",
        required=True,
    )
    assert root_domain is not None
    worker_domain = resolve_string_setting(
        cli_value=args.worker_domain,
        config=config,
        key="worker_domain",
        prompt_label="Worker 自定义域名",
        default=f"email-api.{root_domain}",
    )
    pages_domain = resolve_string_setting(
        cli_value=args.pages_domain,
        config=config,
        key="pages_domain",
        prompt_label="Pages 自定义域名",
        default=f"email.{root_domain}",
    )
    assert worker_domain is not None
    assert pages_domain is not None
    linuxdo_oauth_enabled, linuxdo_client_id, linuxdo_client_secret = prompt_linuxdo_oauth2_config(
        pages_domain
        ,
        config,
    )

    require_login_to_create = resolve_bool_setting(
        config=config,
        key="require_login_to_create",
        prompt_label="是否要求登录后才能创建邮箱？",
        default=True,
    )
    allow_user_register = resolve_bool_setting(
        config=config,
        key="allow_user_register",
        prompt_label="是否允许用户自行注册？",
        default=False,
    )
    if prefix is None:
        prefix = resolve_prefix_setting(
            cli_value=args.prefix,
            config=config,
            prompt_if_missing=True,
        )
    assert prefix is not None
    if linuxdo_oauth_enabled and not require_login_to_create:
        print("已启用 LINUX DO OAuth2，强制开启“必须登录后才能创建邮箱”。")
        require_login_to_create = True

    admin_password = resolve_password_setting(config, "admin_password", "管理员密码")
    jwt_secret = resolve_string_setting(
        cli_value=None,
        config=config,
        key="jwt",
    ) or secrets.token_hex(32)

    domain_slug = slugify(root_domain, separator="_", fallback="temp_email")
    pages_domain_slug = slugify(root_domain, separator="-", fallback="temp-email")
    worker_name = resolve_string_setting(
        cli_value=args.worker_name,
        config=config,
        key="worker_name",
        default=f"temp_email_{domain_slug}_api",
    )
    raw_pages_project = resolve_string_setting(
        cli_value=args.pages_project,
        config=config,
        key="pages_project",
        default=f"temp-email-{pages_domain_slug}",
    )
    assert raw_pages_project is not None
    pages_project = normalize_pages_project_name(raw_pages_project)
    if pages_project != raw_pages_project:
        print(
            "检测到 Pages 项目名不符合 Cloudflare 规则，"
            f"已自动规范化: {raw_pages_project} -> {pages_project}"
        )
    validate_pages_project_name(pages_project)
    d1_name = resolve_string_setting(
        cli_value=args.d1_name,
        config=config,
        key="d1_name",
        default=f"temp_email_{domain_slug}_db",
    )
    assert worker_name is not None
    assert pages_project is not None
    assert d1_name is not None

    whoami = ensure_wrangler_login()
    account = select_account(whoami, account_id)
    token = read_cloudflare_api_token()
    zone = resolve_zone(token, root_domain, account["id"])

    runtime_config = build_runtime_config_snapshot(
        config,
        repo_root=repo_root,
        repo_url=repo_url,
        root_domain=root_domain,
        admin_password=admin_password,
        account_id=account["id"],
        worker_name=worker_name,
        worker_domain=worker_domain,
        pages_project=pages_project,
        pages_domain=pages_domain,
        d1_name=d1_name,
        d1_location=d1_location,
        prefix=prefix,
        default_lang=default_lang,
        admin_contact=admin_contact,
        production_branch=production_branch,
        wait_seconds=wait_seconds,
        probe_timeout=probe_timeout,
        frontend_build_memory_mb=frontend_build_memory_mb,
        insecure_ssl=insecure_ssl,
        skip_install=skip_install,
        require_login_to_create=require_login_to_create,
        allow_user_register=allow_user_register,
        linuxdo_oauth_enabled=linuxdo_oauth_enabled,
        linuxdo_client_id=linuxdo_client_id,
        linuxdo_client_secret=linuxdo_client_secret,
        jwt_secret=jwt_secret,
    )
    save_config_toml(CONFIG_TOML_PATH, runtime_config)

    print("\n部署计划")
    print(f"  源码仓库          : {repo_root}")
    print(f"  Cloudflare 账号   : {account['name']} ({account['id']})")
    print(f"  Cloudflare Zone   : {zone['name']} ({zone['id']})")
    print(f"  D1 数据库         : {d1_name}")
    print(f"  Worker 名称       : {worker_name}")
    print(f"  Worker 域名       : {worker_domain}")
    print(f"  Pages 项目        : {pages_project}")
    print(f"  Pages 域名        : {pages_domain}")
    print(f"  LINUX DO OAuth2   : {bool_to_zh(linuxdo_oauth_enabled)}")
    print(f"  必须登录创建邮箱  : {bool_to_zh(require_login_to_create)}")
    print(f"  允许用户注册      : {bool_to_zh(allow_user_register)}")
    print(f"  默认邮箱前缀      : {prefix or '未设置'}")
    print(f"  前端构建内存      : {frontend_build_memory_mb} MB")
    if linuxdo_oauth_enabled:
        print(f"  OAuth2 回调地址   : {linuxdo_oauth_callback_url(pages_domain)}")

    ensure_dependencies(skip_install)

    d1_id = ensure_d1_database(d1_name, d1_location)
    worker_config = render_worker_config(
        worker_name=worker_name,
        worker_domain=worker_domain,
        frontend_url=f"https://{pages_domain}",
        root_domain=root_domain,
        d1_name=d1_name,
        d1_id=d1_id,
        default_lang=default_lang,
        prefix=prefix,
        enable_user_create_email=True,
        disable_anonymous_user_create_email=require_login_to_create,
        enable_user_delete_email=True,
        admin_contact=admin_contact,
    )
    pages_config = render_pages_config(pages_project=pages_project, worker_name=worker_name)
    write_text(WORKER_DIR / "wrangler.toml", worker_config)
    write_text(PAGES_DIR / "wrangler.toml", pages_config)
    write_text(FRONTEND_DIR / ".env.pages", render_frontend_pages_env())
    initialize_d1_database()

    deploy_worker()
    put_worker_secret("JWT_SECRET", jwt_secret)
    put_worker_secret("ADMIN_PASSWORDS", json.dumps([admin_password], ensure_ascii=False))
    wait_for_worker_health(worker_domain)
    wait_for_admin_ready(worker_domain, admin_password)

    configure_user_settings(worker_domain, admin_password, allow_user_register)
    if linuxdo_oauth_enabled:
        configure_linuxdo_oauth2(
            worker_domain,
            admin_password,
            pages_domain,
            linuxdo_client_id,
            linuxdo_client_secret,
        )

    created_users: list[str] = []
    if require_login_to_create and not allow_user_register:
        created_users = maybe_create_initial_users(worker_domain, admin_password)

    build_frontend(frontend_build_memory_mb)
    ensure_pages_project(pages_project, production_branch)
    deploy_pages(pages_project, production_branch)

    ensure_pages_custom_domain(token, account["id"], pages_project, pages_domain)
    wait_for_pages_custom_domain_active(
        token,
        account["id"],
        pages_project,
        pages_domain,
        wait_seconds,
    )
    wait_for_pages_frontend_ready(pages_domain)
    wait_for_email_routing_dns(root_domain, wait_seconds)
    probe_result = wait_for_email_probe(
        worker_domain,
        worker_name,
        admin_password,
        root_domain,
        wait_seconds,
        probe_timeout,
    )

    save_config_toml(CONFIG_TOML_PATH, runtime_config)

    print("\n安装完成")
    print(f"  前端地址 : https://{pages_domain}")
    print(f"  后端地址 : https://{worker_domain}")
    print(f"  后台地址 : https://{pages_domain}/admin")
    print(f"  配置文件 : {CONFIG_TOML_PATH}")
    print(f"  探测邮箱（已自动删除） : {probe_result['address']}")
    print(f"  已执行收件测试 : {bool_to_zh(bool(probe_result['test_performed']))}")
    if probe_result["test_performed"]:
        print(f"  收件测试通过 : {bool_to_zh(bool(probe_result['test_passed']))}")
    else:
        print("  收件测试通过 : 未执行")
    print(f"  LINUX DO OAuth2 : {bool_to_zh(linuxdo_oauth_enabled)}")
    if linuxdo_oauth_enabled:
        print(f"  OAuth2 回调地址 : {linuxdo_oauth_callback_url(pages_domain)}")
        print(f"  用户登录页 : https://{pages_domain}/login")
    if created_users:
        print(f"  初始用户 : {', '.join(created_users)}")
    elif require_login_to_create and not allow_user_register:
        print("  尚未创建登录用户，可稍后在 /admin -> User Management 中添加。")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已中止。")
        sys.exit(130)
    except (CommandError, CloudflareApiError, urllib.error.URLError, urllib.error.HTTPError) as exc:
        print(f"\n错误：{exc}", file=sys.stderr)
        sys.exit(1)
