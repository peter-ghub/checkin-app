# 每日打卡 - 安卓版 (Kivy)

## 功能(与桌面版一致)
- 日历视图展示每月打卡记录, 已打卡日期显示 ✓
- 每天打卡一次, 显示打卡时间
- 中午 12 点未打卡 -> 系统通知提醒(每 15 分钟重复, 可开关)
- 连续打卡 / 累计统计
- 数据保存在手机应用目录 `checkin_data.json`

## 快速预览(电脑上先看效果)
```bash
pip install kivy plyer
python main.py
```

## 打包 APK
### 方式一: GitHub Actions 自动构建(推荐, 无需本地环境)
1. 把本项目推送到 GitHub 仓库
2. 仓库页面 Actions -> 选择 "Build Android APK" -> Run workflow
3. 构建完成后在 Artifacts 下载 APK, 传到手机安装(需允许"未知来源安装")

### 方式二: 本地/WSL Buildozer
Buildozer 只支持 Linux/macOS, Windows 用户建议用 WSL:
```bash
# WSL Ubuntu 内执行
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo6 cmake libffi-dev libssl-dev build-essential
pip install buildozer
cd /mnt/e/Codex903/CheckInAppAndroid
buildozer android debug    # 首次构建会自动下载 Android SDK/NDK, 约 30-60 分钟
# 产物: bin/checkin-1.0.0-arm64-v8a-debug.apk
```

## 注意
- Kivy 默认字体不含中文, 程序会自动探测系统 CJK 字体(安卓的 NotoSansSC / Windows 的微软雅黑), 无需额外文件
- 通知提醒需要 App 保持运行; 完全杀掉进程后提醒不可用, 建议不要在后台清理中杀掉本应用
