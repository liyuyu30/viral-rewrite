# 逐字稿提取：已验证流程与坑

本文档记录「小红书视频 → 带时间戳口播逐字稿」的完整链路。SKILL.md 只给概要，执行细节看这里。

## 为什么必须扒视频音频

- **网页抓到的「正文」常常只是简介/浓缩文案，不是口播原话。** 实际案例：《ai 做了个 0.99 的测试帖 爆单了》网页正文是一段三步摘要，但视频里实际口播多出「不是零成本、不是谁都能复制」「粉丝五百一千」「想看看你们出的题目」等大量内容——这些才是差异化的来源。
- **判断是不是视频**：页面 HTML 里出现 `video-main`、`video-container`、`sns-video-qc.xhscdn.com`、时长 `00:00 01:44` 之类，就是视频。只凭 WebFetch 返回的一段文字判断图文会翻车。
- 图文笔记才可以直接用正文；只要判定是视频，就必须走音频转写。

## 完整链路（已实操验证）

### 1. 短链转真实地址

```bash
curl -s -o /dev/null -w "%{url_effective}\n" -L "<xhslink短链>" -H "User-Agent: Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15"
```

返回形如 `https://www.xiaohongshu.com/discovery/item/xxxx?...&xsec_token=...`。
**注意**：`xsec_token` 必须在，直接拿掉会拿不到视频。

### 2. 抓页面 HTML 并提取 mp4 地址

页面里的视频地址被转义成 `https:\u002F\u002F...`，要先替换 `\\u002F` → `/` 再正则。
`scripts/fetch_xhs_video.py` 已封装这步：解析 → 提取 → 选码率最高的流 → 下载。
筛选项：`sns-video-qc.xhscdn.com` 优先、带 `sign=` 优先、文件名末尾 `_259/_520/_537` 是码率标识，取大者。

### 3. 音频转文字

用 `AudioTranscribe` 工具（deferred tool）：

1. `ToolSearch` 查 `AudioTranscribe` 的 schema
2. `DeferExecuteTool` 调用，参数 `{"filePath": "/绝对路径/xxx.mp4"}`
3. 返回带时间戳的文本，形如 `[0:0.300,0:17.450,0] 之前呢，给大家分享了一些AI的方法...`

它直接吃 mp4，无需先转 mp3。

### 4. 评论区抓取

WebFetch 或 curl 页面 HTML 都能拿到部分评论。评论区原文很重要：

- 高频提问（新手能做吗/手机能做吗/平台门槛/求提示词）＝观众真实痛点，是仿写时「回答别人没回答的」素材
- 作者置顶和自评（「第2步卡过」「先发个半成品」）＝额外的方法论素材

## 已知坑与规避

| 坑 | 表现 | 规避 |
|---|---|---|
| 误判图文 | 拿简介当口播，漏掉一半内容 | 看 HTML 是否有 `video-main`，有就必扒音频 |
| 短链不跟随 | 拿不到真实 note id 和 xsec_token | 必须 `curl -L` 跟随并保留 query |
| URL 转义 | 正则找不到 mp4 | 先 `\\u002F` → `/` |
| 草率取第一条流 | 下到 259 低码率，转写错字多 | 按码率分数挑最高的一条 |
| 删除线的误解 | 标 `~~...~~` 是「不要这段」 | 表格里保留痕迹，最终文案必须剔除 |
