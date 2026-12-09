# 故障排查

> 上级：[用户指南](./README.zh-CN.md)

[English](./troubleshooting.md) | 简体中文

修改配置前先判断故障所在层。项目不会自动切换 provider、model、endpoint、认证、协议或安装路线。

## 安装问题

| 现象 | 检查 | 处理 |
| --- | --- | --- |
| 无法添加 marketplace | Git 已安装且能访问 GitHub | 运行 `codex plugin marketplace list --json`，解决 Git 错误后再重试 |
| Marketplace 快照过期 | 配置的 Git 来源和 ref 正确 | 运行 `codex plugin marketplace upgrade openai-compatible-imagegen --json`，再检查返回的错误 |
| Plugin 未列出 | Marketplace 名称和快照存在 | 运行 `codex plugin list --available --json`，然后重启 Codex App 或开始新的 CLI 会话 |
| Plugin 删除不完整 | 已安装 Plugin 和 marketplace 名称正确 | 先运行 `codex plugin remove openai-compatible-imagegen@openai-compatible-imagegen --json`，再运行 `codex plugin marketplace remove openai-compatible-imagegen --json` |
| MCP server 无法启动 | `node --version` 为 20 或更高 | 在 Plugin 外部安装或选择受支持的 Node 运行环境 |
| Python helper 无法启动 | 平台映射命令报告 Python 3.12 或更高版本 | Windows 检查 `python --version`，macOS/Linux 检查 `python3 --version`。需要指定可执行文件时设置 `OPENAI_COMPATIBLE_IMAGEGEN_PYTHON`。预检失败会停止，Plugin 不会切换命令。 |
| 未发现 Standalone Skill | 已安装包根目录存在 `SKILL.md` | 修正解压层级并开始新会话 |
| Skills CLI 更新未发现项目 Skill | `skills-lock.json` 中的安装来源是本地解压目录 | 保留当前安装并使用新的版本化 ZIP 目录；`skills update` 不会更新本地复制安装 |
| Skills CLI 卸载后仍出现在列表中 | `skills remove` 对复制型本地 Skill 报告成功 | 把 CLI 路线只用于首次安装；保留 `auth.json`，并使用版本化 ZIP 回滚流程 |

## 配置问题

选模与原生协议问题先核对[多模型配置](./models.zh-CN.md)：同模型多个渠道需指定 profile 或唯一别名；删除或修改了草稿模型配置后需重新选择；通用参数不属于所选协议时使用该协议原生 `parameters` 或独立本地交付。API 返回不支持或结果未知时不自动换模型、端点、协议或凭据。

| 现象 | 检查 | 处理 |
| --- | --- | --- |
| 缺少用户配置 | Plugin 用户配置路径存在 | 要求 Agent 调用 `initialize_image_config`，或根据包内示例创建 |
| 使用 Plugin 时提示缺少 `dist/auth.json` | 可能误用了 Standalone 命令行入口 | 让 Codex 使用 Plugin 的 `inspect_image_config` 检查配置；Plugin 不使用安装目录中的 `auth.json` |
| 缺少凭据 | Codex 进程中存在配置指定的环境变量 | 设置环境变量，不要在会话中粘贴其值 |
| 项目覆盖被拒绝 | 项目文件只修改四个允许字段 | 删除 provider、model、endpoint、auth、timeout、concurrency 和 route 字段 |
| 输出目录被拒绝 | 值是安全的项目相对子目录 | 使用 `output/imagegen/` 这类相对子目录 |
| 本地忽略保护被拒绝 | 目标配置或输出目录的 `.gitignore` 内容仅为 `*` | 检查现有规则；Plugin 不会覆盖不兼容的本地忽略文件 |
| Model 未列出 | 用户配置中是否有该 model 对应的 profile | 添加模型 profile 后重新绑定项目，只声明服务支持的能力 |
| ChatGPT 对话改图提示参数无效 | 父图与修改要求是否完整，是否误带画布参数 | 让 Codex 修正请求后继续内置路线；普通对话改图无需先在画布提交 |
| 因返回声明含 `image_url` 而被告知内置生图不可用 | 当前可调用的内置工具，以及包含 `output_hint` 的完整回执 | 让 Codex 使用本次内置调用回执给出的本地文件路径入库。已生成图片但缺少本地路径时，应保留图片与原交接，继续恢复同一份输出并完成入库 |
| 宿主图片交接回执丢失或结果未知 | 原交接的提交键或交接 ID | 让 Codex 用 `get_host_image_handoff` 查询原交接。`prepared` 只表示尚未记录本地快照，不证明模型未调用；不要重新生成 |
| 内置图片已生成，但暂存、入库或画布收尾失败 | 本次输出、原交接和提交占用 | 让 Codex 继续同一次暂存或提交；终止交接后确认画布占用已释放。这些本地错误不能作为切换 API 的依据 |

## 运行时问题

| 现象 | 含义 | 处理 |
| --- | --- | --- |
| 图片卡片提示“读取较慢，仍在等待” | 读取已保存的图片超过 8 秒，不代表生成失败 | 保持卡片打开，原读取请求完成后会自动显示图片，或报告实际读取错误；无需重新生成 |
| Provider 拒绝请求 | 配置的服务返回 API 错误 | 查看安全错误码和 provider 日志，不要自动切换路线 |
| 等待图片工具超时 | 等待结束，生成可能仍在继续 | 查询原 `jobId`；提交回执丢失时复用原提交键，不创建重复请求。见[任务恢复](./image-jobs.zh-CN.md) |
| 结果卡报告无效数据 | 产物 metadata 或字节未通过验证 | 保留原始错误，并检查已安装 Plugin 版本和构建身份 |
| 画布无法打开 | 产物、绑定或编辑器会话不可用 | 返回会话，从同一结果重新打开画布。仍然失败时，让 Codex 检查项目绑定和具体错误；刚更新 Plugin 时，完全退出并重启 Codex |
| 画布或图片预览展开后白屏，调整面板宽度后出现 | 可能与 Codex App 的面板显示刷新有关，参见[相关问题报告](https://github.com/openai/codex/issues/42694) | 轻拖右侧面板的分隔线调整宽度。这只能临时恢复显示；报告问题时请附上 Codex App 版本和复现步骤 |
| 切换任务后侧栏显示结果卡 | Codex 恢复了行内结果，而不是已打开画布 | 在同一卡片上选择 **继续编辑**；Plugin 会恢复保留的未发送草稿 |
| 未满足透明要求 | 原图成功，但透明检查未通过 | 保留原图并查看报告中的路线。[透明设置](./configuration.zh-CN.md#透明设置)说明了原生透明行为和本地处理限制 |
| 交付未就绪 | 转换或 QA 要求失败 | 查看交付收据；只有确实需要新 API 请求时才重新生成 |

生成成功和交付就绪是两个不同状态。Standalone 使用 `delivery_ready`，Plugin 使用 `deliveryReady`。交付状态为 false 时，完整 API 原图仍会保留，并指出未满足的转换、透明或 QA 条件。

## 报告问题时提供的信息

- Plugin 或 Standalone 版本
- 操作系统、Node 版本和 Python 版本
- 安全错误码和简短错误消息
- 问题发生在安装、配置、生成、交付、结果显示还是画布编辑阶段
- 不包含凭据、签名 URL、本地私有路径或用户图片的复现步骤

安全问题使用仓库的私密漏洞报告渠道。非敏感缺陷使用普通 Issue。
