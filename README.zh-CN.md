# speech2text-linux

[English README](README.md)

Ubuntu 22.04 上的快捷键语音输入工具：按一次开始录音，再按一次停止录音并调用腾讯云 ASR，结果写入剪切板；之后可以用 DeepSeek 清理文本，或整理成简洁/详细版本。

## 1. 安装

```bash
cd <project-dir>
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .
chmod +x scripts/s2t-shortcut
```

系统工具：

```bash
sudo apt install alsa-utils xclip libnotify-bin
```

当前实现直接用 `arecord` 录制 16kHz mono WAV，不依赖 `ffmpeg`。

## 2. 配置 API key

```bash
cp .env.example .env
```

然后编辑 `.env`：

```bash
TENCENTCLOUD_SECRET_ID=...
TENCENTCLOUD_SECRET_KEY=...
TENCENTCLOUD_REGION=ap-guangzhou
TENCENT_ASR_ENGINE=16k_zh-PY

DEEPSEEK_API_KEY=...
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

`scripts/s2t-shortcut` 会自动读取项目目录下的 `.env`，这比依赖桌面快捷键继承 shell 环境更稳。

DeepSeek 官方已说明旧模型名 `deepseek-chat` 和 `deepseek-reasoner` 会在 2026-07-24 停止使用。这里默认直接使用 `deepseek-v4-flash`。

## 3. 命令

```bash
scripts/s2t-shortcut record-toggle
scripts/s2t-shortcut clean
scripts/s2t-shortcut summary --style brief
scripts/s2t-shortcut summary --style detailed
scripts/s2t-shortcut status
```

已有 WAV 文件也可以单独测试：

```bash
scripts/s2t-shortcut transcribe-file /path/to/audio.wav
```

## 4. Ubuntu 快捷键建议

在 Settings -> Keyboard -> View and Customize Shortcuts -> Custom Shortcuts 里添加。

如果你已经在项目目录里，可以先用下面这些命令测试：

```bash
./scripts/s2t-shortcut record-toggle
./scripts/s2t-shortcut clean
./scripts/s2t-shortcut summary --style brief
./scripts/s2t-shortcut summary --style detailed
```

Ubuntu 自定义快捷键通常需要绝对路径。进入项目目录后可以用 `pwd` 查看当前路径，然后把 `<project-dir>` 替换成这个路径：

| 用途 | 命令 |
| --- | --- |
| 开始/停止录音并 ASR | `<project-dir>/scripts/s2t-shortcut record-toggle` |
| 清理剪切板文本 | `<project-dir>/scripts/s2t-shortcut clean` |
| 简洁整理 | `<project-dir>/scripts/s2t-shortcut summary --style brief` |
| 详细整理 | `<project-dir>/scripts/s2t-shortcut summary --style detailed` |

建议快捷键：

- `Ctrl+Alt+R`：录音开关
- `Ctrl+Alt+C`：清理文本
- `Ctrl+Alt+B`：简洁整理
- `Ctrl+Alt+D`：详细整理

## 5. 行为和限制

- 录音文件默认保存在 `/tmp/speech2text-<uid>/recordings/`。
- 最近一次结果默认保存在 `/tmp/speech2text-<uid>/last_result.json`。
- 历史记录默认追加到 `/tmp/speech2text-<uid>/history.jsonl`。
- 如果想改到别的位置，可以显式设置 `S2T_CACHE_DIR`。
- 腾讯云一句话识别默认限制为 60 秒、3MB。可以用 `.env` 里的 `S2T_MAX_SECONDS` 和 `S2T_MAX_BYTES` 调整本地检查阈值，但云端服务本身仍有自己的限制。
- 程序只写入剪切板，不自动粘贴到当前窗口，避免桌面焦点问题。
