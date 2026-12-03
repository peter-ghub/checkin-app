# 每日打卡 - 安卓版 (Kivy)

## 功能
- 日历视图展示每月打卡记录, 已打卡日期绿底高亮, 补打卡浅绿, 今天蓝框标记, 周末红色
- 每天打卡一次, 显示打卡时间
- **补打卡**: 点日历里任意过去的日期即可补上(弹窗确认), 未来日期会提示"还没到"
- 中午 12 点未打卡 -> 系统通知提醒(每 15 分钟重复, 可开关)
- 连续打卡 / 累计 / 本月 三项统计
- 数据保存在手机应用目录 `checkin_data.json`

## 界面
- 面向手机竖屏设计, 尺寸全部用 dp/sp 自适应不同屏幕密度
- 浅色卡片风格: 顶部标题 + 月份切换、圆角日期格、统计卡片、大号打卡按钮
- 打卡结果 / 提醒使用白卡片弹窗(带半透明遮罩), 取代系统默认深色弹窗
- 中文字体自动探测, 安卓优先 NotoSansCJK, 桌面用微软雅黑

## 快速预览(电脑上先看效果)
```bash
pip install kivy plyer pillow
python main.py
```

## 打包 APK
### 方式一: GitHub Actions 自动构建(无需本地环境)
1. 把本项目推送到 GitHub 仓库
2. 仓库页面 Actions -> 选择 "Build Android APK" -> Run workflow
3. 构建完成后在 Artifacts 下载 APK, 传到手机安装(需允许"未知来源安装")

### 方式二: Linux / WSL Buildozer
Buildozer 只支持 Linux/macOS, Windows 用户建议用 WSL:
```bash
# WSL Ubuntu 内执行
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo6 cmake libffi-dev libssl-dev build-essential
pip install buildozer
cd /mnt/e/Codex903/CheckInAppAndroid
buildozer android debug    # 首次构建会自动下载 Android SDK/NDK, 约 30-60 分钟
# 产物: bin/checkin-1.0.1-arm64-v8a-debug.apk
```

## 更新记录
### v1.0.2
- 新增补打卡: 点日历上任何过去的空白日期 -> 弹窗确认 -> 记为补打卡并计入统计
- 补打卡格子用浅绿底深绿字, 与正常打卡(实心绿)区分; 点击已打卡日期只显示时间
- 数据格式升级为 `{"time": "HH:MM:SS", "makeup": true/false}`, 自动兼容旧版本数据
- 提醒在桌面预览时改用应用内弹窗(避免 Windows 通知图标报错)

### v1.0.1
- 修复启动即崩溃: 原代码给控件传了不存在的 `font=` 参数, Kivy 会抛
  `TypeError: Properties ['font'] passed to __init__ may not be existing property names`
- 字体改为正确的 `font_name` / `font_size` / `bold`, 中文正常显示
- `✓` `◀` `▶` 在部分中文字体缺字形显示成方框, 换成 `√` `<` `>`
- 补上白色背景(此前深色文字压在默认黑底上, 几乎看不清)
- 数据写入改为临时文件 + 原子替换, 避免写坏 JSON
- 跨天自动刷新日历; 提醒间隔 15 分钟按当天重新计算
- Android 13+ 自动申请通知权限; 通知失败时回退为应用内弹窗
- 补充应用图标 `icon.png`、启动图 `presplash.png` 与 buildozer 配置

## 注意
- Kivy 默认字体不含中文, 程序会自动探测系统 CJK 字体(安卓的 NotoSansCJK / Windows 的微软雅黑), 也可放 `assets/fonts/cjk.ttf` 自带字体
- 通知提醒需要 App 保持运行; 完全杀掉进程后提醒不可用, 建议不要在后台清理中杀掉本应用
