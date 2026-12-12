#!/usr/bin/env python3
"""sync_upstream.py — 把 fenixd 上游内容（docs/help + agents）同步进 website 仓库副本。

设计目标（与 inject_agents 同构的「构建期单一数据源」）：
  - 仓库内保留一份副本（upstream/），离线/上游不可达时构建仍可进行；
  - 构建时自动联网更新副本（build_site.py 调用 ensure_upstream()），
    更新成功则用最新内容，失败则回退到副本并明确告警；
  - 副本变更进入 git diff，可审查上游到底改了什么；
  - 不复制整仓库，只取网站真正消费的两个子树，控制仓库体积。

目录布局：
  upstream/
    docs/help/**/*.md, images/*, *.txt
    agents/*.md
    .source.json    {"repo","commit","synced_at","help_pages","agents"}

用法：
  python3 tools/sync_upstream.py            # 同步（联网）
  python3 tools/sync_upstream.py --check    # 仅校验副本完整性
  python3 tools/sync_upstream.py --offline  # 强制使用副本，不联网
"""
from __future__ import annotations
import io, json, os, shutil, subprocess, sys, tarfile, tempfile, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "upstream"
SRC_REPO_URL = os.environ.get("FENIXD_SRC_URL", "https://github.com/fenixsoft/fenixd")
SRC_ARCHIVE_URL = os.environ.get(
    "FENIXD_SRC_ARCHIVE", "https://codeload.github.com/fenixsoft/fenixd/tar.gz/refs/heads/main")
GIT_ATTEMPTS = int(os.environ.get("FENIXD_GIT_ATTEMPTS", "3"))
ARCHIVE_ATTEMPTS = int(os.environ.get("FENIXD_ARCHIVE_ATTEMPTS", "2"))
STAGE = ROOT / ".site-cache" / "fenixd-stage"

# 网站真正消费的上游子树（相对上游仓库根）
SUBTREES = {
    "docs/help": "docs/help",
    "agents": "agents",
}


class SyncError(Exception):
    pass


# ---------------------------------------------------------------- copy helpers
def _copy_tree(src: Path, dst: Path, keep_exts: tuple[str, ...] | None = None) -> int:
    """复制目录，仅保留指定扩展名（None = 全部）。返回文件数。"""
    n = 0
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        if keep_exts and p.suffix.lower() not in keep_exts:
            continue
        rel = p.relative_to(src)
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst / rel)
        n += 1
    return n


def _write_source(commit: str | None, help_pages: int, agents: int, channel: str) -> None:
    UPSTREAM.mkdir(parents=True, exist_ok=True)
    meta = {
        "repo": SRC_REPO_URL,
        "commit": commit,
        "synced_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "help_pages": help_pages,
        "agents": agents,
        "channel": channel,
    }
    (UPSTREAM / ".source.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- fetch channels
def _fetch_git() -> tuple[Path, str]:
    """git 通道：浅克隆到暂存目录，返回 (仓库根, commit)。"""
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["git", "clone", "--depth", "1", SRC_REPO_URL, str(STAGE)],
        capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()
        raise SyncError("git clone 失败: " + (tail[-1][:200] if tail else f"exit={proc.returncode}"))
    commit = subprocess.run(["git", "-C", str(STAGE), "rev-parse", "HEAD"],
                            capture_output=True, text=True).stdout.strip() or ""
    return STAGE, commit


def _fetch_archive() -> tuple[Path, str]:
    """tarball 通道：下载归档到暂存目录并解包，返回 (仓库根, commit?)。

    归档不含 commit sha，返回空串由调用方按 "archive" 记录。
    """
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(SRC_ARCHIVE_URL, headers={
        "User-Agent": "fenixd-website-sync", "Accept": "application/gzip"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        blob = resp.read()
    if len(blob) < 1024:
        raise SyncError(f"归档响应异常小（{len(blob)} 字节）")
    with tempfile.TemporaryDirectory(dir=str(STAGE.parent)) as td:
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
            members = tf.getmembers()
            top = members[0].name.split("/")[0]
            tf.extractall(td, members=members, filter="data")  # type: ignore[call-arg]
        shutil.move(str(Path(td) / top), str(STAGE))
    return STAGE, ""


def _fetch() -> tuple[Path, str, str]:
    """双通道拉取：git 优先，连续失败降级 tarball。返回 (根, commit, 通道名)。"""
    last = ""
    for attempt in range(1, GIT_ATTEMPTS + 1):
        try:
            root, commit = _fetch_git()
            return root, commit, "git"
        except Exception as exc:
            last = str(exc)
            print(f"[sync] git 通道 {attempt}/{GIT_ATTEMPTS} 失败：{last}", file=sys.stderr)
            time.sleep(min(2 ** attempt, 8))
    print("[sync] git 通道不可用，降级 tarball", file=sys.stderr)
    for attempt in range(1, ARCHIVE_ATTEMPTS + 1):
        try:
            root, commit = _fetch_archive()
            return root, commit, "archive"
        except Exception as exc:
            last = str(exc)
            print(f"[sync] tarball 通道 {attempt}/{ARCHIVE_ATTEMPTS} 失败：{last}", file=sys.stderr)
            time.sleep(min(2 ** attempt, 8))
    raise SyncError(f"上游拉取失败（git ×{GIT_ATTEMPTS} + tarball ×{ARCHIVE_ATTEMPTS}）：{last}")


# ---------------------------------------------------------------- public API
def refresh() -> dict:
    """联网刷新 upstream/ 副本。返回新写入的 .source.json 内容。"""
    root, commit, channel = _fetch()
    try:
        if not (root / "docs" / "help").is_dir():
            raise SyncError("上游缺少 docs/help/，疑似结构变更")
        if not (root / "agents").is_dir():
            raise SyncError("上游缺少 agents/，疑似结构变更")
        # 先写到临时目录再整体替换，避免半成品
        tmp = UPSTREAM.parent / (UPSTREAM.name + ".tmp")
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        n_help = _copy_tree(root / "docs" / "help", tmp / "docs" / "help")
        n_agents = _copy_tree(root / "agents", tmp / "agents", keep_exts=(".md",))
        if n_help < 5:
            raise SyncError(f"docs/help 仅复制到 {n_help} 个文件，疑似结构变更")
        if n_agents < 5:
            raise SyncError(f"agents/ 仅复制到 {n_agents} 个文件，疑似结构变更")
        if UPSTREAM.exists():
            shutil.rmtree(UPSTREAM)
        shutil.move(str(tmp), str(UPSTREAM))
    finally:
        if STAGE.exists():
            shutil.rmtree(STAGE, ignore_errors=True)
    _write_source(commit, n_help, n_agents, channel)
    meta = json.loads((UPSTREAM / ".source.json").read_text(encoding="utf-8"))
    print(f"[sync] 已同步到 upstream/：docs/help {n_help} 文件、agents {n_agents} 文件"
          f"（通道 {channel}，commit {(commit or 'n/a')[:12]}）")
    return meta


def verify_snapshot() -> dict:
    """校验仓库副本可用；返回 .source.json（缺失则给最小元数据）。"""
    help_dir = UPSTREAM / "docs" / "help"
    agents_dir = UPSTREAM / "agents"
    if not help_dir.is_dir():
        raise SyncError(f"upstream/docs/help 不存在（{help_dir}）")
    if not agents_dir.is_dir():
        raise SyncError(f"upstream/agents 不存在（{agents_dir}）")
    mds = list(help_dir.rglob("*.md"))
    agents = list(agents_dir.glob("*.md"))
    if len(mds) < 5:
        raise SyncError(f"upstream/docs/help 仅 {len(mds)} 篇 markdown，副本疑似损坏")
    if len(agents) < 5:
        raise SyncError(f"upstream/agents 仅 {len(agents)} 篇 markdown，副本疑似损坏")
    meta_path = UPSTREAM / ".source.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    meta.setdefault("help_pages", len(mds))
    meta.setdefault("agents", len(agents))
    return meta


def ensure(force_offline: bool = False) -> tuple[Path, dict, bool]:
    """构建期入口：尝试刷新副本，失败则回退。

    返回 (上游根路径, 元数据, 是否刚刷新)。
    构建只读 UPSTREAM，不再直接触碰网络克隆目录。
    """
    if force_offline:
        meta = verify_snapshot()
        return UPSTREAM, meta, False
    try:
        meta = refresh()
        return UPSTREAM, meta, True
    except Exception as exc:
        print(f"[build_site]   WARN 上游同步失败，回退到仓库副本：{exc}", file=sys.stderr)
        meta = verify_snapshot()
        stale = meta.get("synced_at", "unknown")
        print(f"[build_site]   使用 upstream/ 副本（同步于 {stale}）", file=sys.stderr)
        return UPSTREAM, meta, False


if __name__ == "__main__":
    if "--check" in sys.argv:
        m = verify_snapshot()
        print("upstream/ 副本可用：", json.dumps(m, ensure_ascii=False))
        sys.exit(0)
    try:
        if "--offline" in sys.argv:
            m = verify_snapshot()
            print("upstream/ 副本可用（未联网）：", json.dumps(m, ensure_ascii=False))
        else:
            refresh()
    except SyncError as e:
        print(f"[sync] 失败：{e}", file=sys.stderr)
        sys.exit(1)
