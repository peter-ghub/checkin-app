[app]
# 应用基本信息
title = 每日打卡
package.name = checkin
package.domain = org.checkinapp
source.dir = .
source.include_exts = py
version = 1.0.0

# 依赖: python3 + kivy + plyer(系统通知)
requirements = python3,kivy==2.2.1,plyer
p4a.branch = v2024.01.21

# Android 配置
orientation = portrait
fullscreen = False
android.api = 31
android.minapi = 24
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True

# 提醒通知需要的权限
android.permissions = POST_NOTIFICATIONS,SCHEDULE_EXACT_ALARM

# 应用名在桌面显示
android.app_name = 每日打卡

[buildozer]
log_level = 2
warn_on_root = 1
