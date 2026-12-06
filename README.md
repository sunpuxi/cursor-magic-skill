# ✨ Cursor Magic Skill — 自定义全局鼠标指针 & 桌面特效

一个兼容 **Claude Code / Cursor / Antigravity / OpenClaw** 等主流 AI Agent 的开源 **Skill**。
自带 **本地可视化工作台（Web Studio）** 和 **8 套免传图精选萌宠指针**——支持 **macOS & Windows 零第三方软件直接替换全局鼠标**，还可按需开启**星光/樱花拖尾、跟屁虫宠物、点击烟花**全桌面特效！

---

## 🎯 核心亮点

- **零第三方软件全局直换**：
  - **macOS**：内置原生 Swift CoreGraphics 引擎，**无需安装 Mousecape**，点一下直接替换全局鼠标，随时一键还原。
  - **Windows**：原生 `.cur`/`.ani` 导出 + 注册表自动备份与一键实时生效/还原。
- **内置 8 套精选指针库（免传图，点一下即用）**：橘猫大王、柴犬团子、呆萌熊猫、软萌幽灵、草莓小甜、像素外星人、樱花团子、赛博箭头。
- **传图秒变专属贴纸指针**：拖入任意宠物照/头像，自动去底、加贴纸白边与阴影，一键切换复古像素风，生成全套 8 种状态（含动态加载动画）。
- **全桌面 60fps 实时特效（按需勾选）**：星光/樱花拖尾、弹簧物理跟屁虫（停下自动冒 `z` 打盹）、点击烟花，macOS 顶部菜单栏 `✨` 随时开关。

---

## 📦 安装方式

```bash
# 方式 1：使用 skills CLI 一键安装
npx skills add sunpuxi/cursor-magic-skill

# 方式 2：手动克隆到全局 Skills 目录
git clone https://github.com/sunpuxi/cursor-magic-skill.git ~/.agents/skills/custom-cursor
```

> 运行依赖：推荐安装 [`uv`](https://docs.astral.sh/uv/)（自动拉取 `pillow`，零配置）；或本地 Python 3.9+ 安装 `pip install pillow`。

---

## 🚀 快速开始

安装后，在 AI 助手中直接说：**「打开自定义鼠标制作台」**，或在终端运行：

```bash
uv run scripts/studio_server.py
```

浏览器会自动打开本地工作台（`http://127.0.0.1:8765`），所有操作点点按钮即可完成：
1. 点击内置精选库，或拖入自己的照片一键生成。
2. 按需勾选全桌面特效（星光/樱花拖尾、跟屁虫、点击烟花）。
3. 点击 **🌍 一键应用到系统** 全局生效，随时点 **↩️ 恢复默认鼠标** 还原。
