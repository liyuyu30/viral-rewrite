#!/usr/bin/env python3
"""解析小红书笔记链接（短链或完整链接），下载视频到指定目录。

用法：
  python3 fetch_xhs_video.py "<链接1>" "<链接2>" --out /tmp/xhs-video

输出：每个视频一行 JSON：{"note_id": ..., "title": ..., "path": ...}
下载后的 mp4 交给 AudioTranscribe 工具转文字（见 SKILL.md Step 1）。
"""

import argparse
import json
import os
import re
import subprocess
import sys

UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)


def curl(args):
    return subprocess.run(["curl", "-sL"] + args, capture_output=True, text=True).stdout


def resolve(link):
    """短链 xhslink.cn 跟随跳转到真实笔记页地址。"""
    if "xhslink.cn" in link:
        out = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{url_effective}", "-L", link,
             "-H", "User-Agent: " + UA],
            capture_output=True, text=True,
        ).stdout.strip()
        return out or link
    return link


def note_id(url):
    m = re.search(r"/(?:explore|discovery/item)/([0-9a-f]{20,})", url)
    return m.group(1) if m else re.sub(r"\W", "_", url)[-32:]


def get_title(html):
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S)
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip().replace(" - 小红书", "")
    m = re.search(r'"title":"([^"]{1,120})"', html)
    return m.group(1) if m else ""


def video_urls(html):
    # 页面里 URL 被转义为 https:\u002F\u002F... ，先还原
    fixed = html.replace("\\u002F", "/").replace("\\/", "/")
    found = re.findall(r"https?://[^\s\"\\]+?\.mp4[^\s\"\\]*", fixed)
    # 去重并保持顺序
    seen, urls = set(), []
    for u in found:
        if u not in seen:
            seen.add(u)
            urls.append(u)
    return urls


def score(url):
    # 优先带签名、码率更高的流（文件名末尾 _259 / _520 / _537 是码率标识）
    s = 0
    if "sns-video-qc.xhscdn.com" in url:
        s += 100
    if "sign=" in url:
        s += 50
    m = re.search(r"_(\d{3,4})\.mp4", url)
    if m:
        s += int(m.group(1))
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("links", nargs="+", help="小红书笔记链接，可多个")
    ap.add_argument("--out", default="/tmp/xhs-video", help="视频下载目录")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    results = []
    for link in args.links:
        url = resolve(link)
        html = curl([url, "-H", "User-Agent: " + UA])
        urls = video_urls(html)
        if not urls:
            print(json.dumps({"link": link, "error": "未找到视频地址，可能是图文笔记或需要登录"}), file=sys.stderr)
            continue
        best = max(urls, key=score)
        nid = note_id(url)
        path = os.path.join(args.out, nid + ".mp4")
        # 直接 curl 下载，不加载进内存
        subprocess.run(["curl", "-sL", best, "-o", path], check=False)
        if not os.path.exists(path) or os.path.getsize(path) < 10000:
            print(json.dumps({"note_id": nid, "error": "视频下载失败"}), file=sys.stderr)
            continue
        results.append({"note_id": nid, "title": get_title(html), "path": os.path.abspath(path)})

    for r in results:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
