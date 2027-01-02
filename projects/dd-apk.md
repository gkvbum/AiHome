# 项目卡：dd-apk

> 项目卡模板与接入步骤见 `docs/project-loop.md`。
> 检查日期：2027-01-02。依据：只读检查 `/Users/kvbu/workspace/dd-apk` 的 README、docs/、package.json、capacitor.config.json、`git ls-files`、`git remote -v`、`git branch`、`git status`、`git log`；`orca repo list`、`orca worktree ps`。未运行构建 / 测试，未改动 dd-apk 仓库。

## 基本信息

| 字段 | 内容 |
|---|---|
| 项目名 | dd-apk（DD 的安卓 APK 壳：Capacitor 8，页面不打进包，启动后远程加载 H5） |
| 本地路径 | `/Users/kvbu/workspace/dd-apk` |
| 远程 | `https://gitea.ddevatfxte7utru9.com/Trent/dd-apk.git`（Gitea，不是 GitHub） |
| Orca 注册 | 已注册：repo 名 `dd-apk`，id `c1fa0ee1-340e-4467-9fe4-decdf60b44aa` |
| 分支 | 主分支 `dev`（`origin/HEAD -> origin/dev`）；当前在 `dev`，HEAD `fd727ba`，与 `origin/dev` 一致；另有 `dev_kvbu`、`dev_trent`、`kvbu/fibase` 远端分支 |
| 技术栈 | Capacitor 8.5.3（`@capacitor/android`、`@capacitor/push-notifications`）、Android 原生 Java（包 `com.dd.shell`）、Gradle（`mirrors.init.gradle` 阿里云镜像）、JDK 21、Node 22+、pnpm |
| 包信息 | `applicationId` `com.ddtest.netlan`（测试包名）；`namespace` `com.dd.shell`；最低 / 目标 SDK 24 / 36 |
| 工程结构 | `android/app/src/main/java/com/dd/shell/`：`MainActivity`；`attribution/`（`core` 管理与配置、`af` AppsFlyer、`adjust` Adjust、`self` 自研归因、`device` 设备 ID / GAID / Firebase ID）；`bridge/`（Capacitor 插件 `Native`、`System`、`Attribution`、`Update`）；`update/`（壳内更新：下载、校验、安装）；`system/`；`util/`；`src/test/` 单测；`src/debug` / `src/release` 各一份 `DebugHooks` |
| 关系 | H5 页面在 dd-h5（`src/shared/core/nativeBridge`），壳与 H5 的桥接契约以 `docs/bridge.md` 为准 |

## 文档与规范

| 字段 | 内容 |
|---|---|
| 人读入口 | `README.md`（环境、本地配置 `android/local.properties`、构建期参数、构建命令） |
| 桥接契约 | `docs/bridge.md`（唯一权威文档；接口只增不改；改能力要同时改本文件、壳侧插件和 H5 的 TS 类型） |
| 推送 | `docs/fcm-push.md`（FCM 推送重新验证步骤） |
| Agent 入口 | 无 `AGENTS.md` / `CLAUDE.md` |

## 验证命令

| 项 | 命令 | 说明 |
|---|---|---|
| 同步 | `pnpm sync`（`cap sync android`） | |
| 调试包 | `pnpm apk:debug` | 输出 `android/app/build/outputs/apk/debug/app-debug.apk` |
| 发布包 | `pnpm apk:release` | 未签名，签名配置待定 |
| 单测 | `cd android && ./gradlew --init-script mirrors.init.gradle test`（推断，仓库未写） | `android/app/src/test/` 下有 JUnit 测试 |
| 环境 | `JAVA_HOME` 指向 JDK 21（Homebrew `openjdk@21`）；`android/local.properties` 写 `sdk.dir` 和归因 key（不入库） | |

## 完成标准（done-means）

待确认。仓库里的相关约束：桥接接口只增不改，改能力要同步更新 `docs/bridge.md`、壳侧插件和 H5 类型；归因 key / `google-services.json` 不入库。

## 记忆归属

| 项 | 内容 |
|---|---|
| EverOS scope | `user_id=owner` / `app_id=aihome` / `project_id=dd-apk` |
| 项目决策 / 教训写回 | 项目仓库 `README.md`、`docs/` |
| 知识库 | 2027-01-02 初始化：文档 3 篇（LLM 拆条，107 条；其中 2 条因 EverOS flush 503 缺失）+ 项目卡 19 条 + 代码地图 + 10 个 Java 包模块摘要；状态文件 `~/.everos/doc-index/aihome-dd-apk.json`，`last_commit` 记 dev 的 commit；更新脚本 `scripts/project-knowledge.py --project dd-apk update` |
| 检索 | `python3 scripts/search-project-memory.py --project dd-apk --query "问题"` |

## 谁能审批

待确认。远程在 Gitea（`Trent/dd-apk`），Orca 的 GitHub 连接器管不到它，PR / 评审走 Gitea。

## 负责 bot

DdApkBot（2027-01-02 创建，已关联 dd-apk 项目（skillProjects）；EverOS scope `project_id=dd-apk`，bot home `~/.orca/bots/ddapkbot`，已配 everos / raven MCP、gateway.json、research-design-doc 技能）。

## 待确认清单

- 完成标准（done-means）、审批人。
- 单测命令是否就是 `gradlew test`。
- release 签名配置（README 标注待定）。

## 已定（2027-01-02）

- 项目知识库用 `scripts/project-knowledge.py` 初始化，主分支（dev）变动时 `update` 增量更新（Orca automation 每小时预检）。
- 脚本适配：`android/app/src/main/java/` 下每个 Java / Kotlin 包算一个模块，导出符号按 `public class/interface/enum` 提取。
