[app]
# 应用基本信息
title = 每日打卡
package.name = checkin
package.domain = org.checkinapp
source.dir = .
source.include_exts = py,png,jpg,ttf,ttc,otf
version = 1.0.2

# 依赖: python3 + kivy + plyer(系统通知)
requirements = python3==3.12.0,hostpython3==3.12.0,kivy==2.3.1,plyer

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

[buildozer]
log_level = 2
warn_on_root = 1
