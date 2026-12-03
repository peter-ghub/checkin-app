[app]
# 应用基本信息
title = 每日打卡
package.name = checkin
package.domain = org.checkinapp
source.dir = .
source.include_exts = py,png,jpg
version = 1.0.2

# 依赖: python3 + kivy + plyer(系统通知)
requirements = python3,kivy==2.3.1,plyer

# 图标 / 启动图
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png

# Android 配置
orientation = portrait
fullscreen = 0
android.api = 31
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a
android.allow_backup = True
android.accept_sdk_license = True
android.release_artifact = checkin

# 通知权限 (POST_NOTIFICATIONS 供 Android 13+ 使用)
android.permissions = POST_NOTIFICATIONS,SCHEDULE_EXACT_ALARM

# 桌面显示的应用名
android.app_name = 每日打卡

# p4a 的 master 分支在安装"纯 Python 模块"时，把解析出来的
# Android 专用 wheel 写进 requirements.txt，安装时却不再传
# --platform，导致 pip 认为该 wheel 不适用于当前主机
# (charset-normalizer 由 kivy recipe 的 python_depends -> requests 带入)。
# develop 分支的安装命令带了 --platform/--only-binary，可正常处理。
# 注意：buildozer 从 [app] 段读取此项（targets/android.py: getdefault('app', 'p4a.branch')）
p4a.branch = develop

# 锁定到本次构建成功的 p4a commit（develop @ 2026-11-30，修复
# "纯 Python 模块安装不带 --platform" 的那一版），避免上游漂移导致构建不稳定。
# 升级 p4a 时删掉本行或改成新的 SHA 即可。
p4a.commit = 699e62353398b08aaa18eb6695b6cc49c4628f69

[buildozer]
log_level = 2
warn_on_root = 1
