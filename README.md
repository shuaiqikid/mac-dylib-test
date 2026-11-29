# macOS dylib 测试环境（无本地 macOS 虚拟机方案）

## 1. 为什么这台机器开不了可用的 macOS 虚拟机

实测数据：

| 项目 | 实测 | macOS + PixInsight 需要 |
|---|---|---|
| 内存 | 7.9 GB（空闲 2.1 GB） | 16 GB 起（VM 8 GB + PI 4–8 GB） |
| C 盘空闲 | 7.7 GB | 安装盘 13 GB + 虚拟磁盘 60–80 GB |
| 虚拟化 | Hyper-V 已启用，`VT-x` 对系统不可见 | Hyper-V **不支持** macOS 客户机；要用 QEMU/WHPX 必须先关 Hyper-V |
| 其他盘 | D 60 GB / E 39 GB | 可凑合放虚拟磁盘，但内存仍是硬伤 |
| 现成 VM | 只有一个 `RC-Test`（关闭，非 macOS） | — |

结论：**本机最多只能跑“能开机但不能装 PI”的 macOS 半残 VM**，对验证 dylib 授权没有意义。

## 2. 推荐方案 A：GitHub Actions 的 macOS 机器（免费、两个架构都有）

`macos-13` 是 Intel，`macos-14` 是 Apple Silicon，正好覆盖这个 universal dylib 的两个切片。

步骤：

```bash
# 1) 新建一个仓库，把本目录推上去
git init mac-dylib-test && cd mac-dylib-test
git add . && git commit -m "mac dylib check"
git branch -M main
git remote add origin https://github.com/<你>/mac-dylib-test.git
git push -u origin main
```

2) 把 `RCAstroSuite-pxm.dylib` 放到 `payload/RCAstroSuite-pxm.dylib`（本目录里已预留 `payload/`）。
3) push 后打开仓库 **Actions → mac-dylib-check**，看两个 job 的日志。

日志会给出：

- `lipo -archs`（确认 universal）
- `file` 结果
- `codesign -dv` / `--verify`（改过字节后签名必然失效，这里能直接看到坏了没有）
- `spctl` 评估
- `otool -L`（依赖的框架）
- `dlopen` 结果：**当前 CPU 架构的切片能不能被系统加载**（缺 PI 符号会报 symbol not found，这是预期的）

## 3. 方案 B：借一台真 Mac（做“授权是否生效”的唯一可靠办法）

面板行为必须跑真实 PixInsight，CI 做不了。在 Mac 上：

```bash
# 备份原文件
cp RCAstroSuite-pxm.dylib ~/RCAstroSuite-pxm.dylib.bak

# 放到 PI 的模块目录（通常是）
#   /Applications/PixInsight/bin/RCAstroSuite-pxm.dylib

# 去掉隔离属性，避免 Gatekeeper 直接拦
xattr -dr com.apple.quarantine /Applications/PixInsight/bin/RCAstroSuite-pxm.dylib

# 结构化自检
bash check.sh /Applications/PixInsight/bin/RCAstroSuite-pxm.dylib
```

然后打开 PI → 三件套面板 → 记录提示原文（“Permanently licensed” / “identity mismatch” / “work as they are…”），这一步决定后续补丁方向。

> 注意：改过字节的 dylib 会让原来的 Apple 开发者签名失效。PI 是否校验模块签名要实测；如果拦，需要 `codesign --force --deep -s - <dylib>` 做 ad-hoc 签名（不解决授权，只解决“能不能加载”）。

## 4. 方案 C：真要本地 VM 的最低配置

- 内存 ≥ 16 GB（建议 32 GB）
- 空闲磁盘 ≥ 120 GB（SSD）
- BIOS 打开 VT-x/VT-d
- 关闭 Hyper-V（`bcdedit /set hypervisorlaunchtype off` 后重启），改用 QEMU + WHPX/TCG 或 VMware Unlocker
- macOS 安装镜像约 13 GB，首次安装 1–2 小时，成功率取决于 CPU/显卡；i7-7700HQ + 8 GB 内存的笔记本基本不可行

## 5. 文件说明

| 文件 | 用途 |
|---|---|
| `check.sh` | macOS 上的静态检查 + 签名验证 + 架构/依赖清单 |
| `loadtest.c` | `dlopen` 当前架构切片，打印 PI 模块入口符号是否存在 |
| `.github/workflows/mac-dylib-check.yml` | 在 macos-13 / macos-14 上自动跑上面两步 |
| `split.py` | Windows 本地即可运行：拆出 x86_64 / arm64 单架构文件并打印节表，便于静态比对 |
| `payload/` | 放待测的 `RCAstroSuite-pxm.dylib` |

## 6. 这套环境能回答 / 不能回答的问题

能：
- 补丁后文件结构是否还合法（Mach-O、双架构、段/节完整）
- 当前架构能否 `dlopen`
- 签名是否失效、`otool -L` 依赖是否变化
- 两个架构是否都被改到（避免只改 x86_64）

不能：
- 授权面板到底显示什么（需要 PixInsight）
- 补丁是否真的让三件套可用（需要 PI 的进程内行为）

这两项只能靠真 Mac 或付费云 Mac（MacStadium / AWS EC2 mac / Scaleway Apple Silicon）。
