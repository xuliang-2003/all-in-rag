# 尝尝咸淡 · 菜谱问答

[在 GitHub Codespaces 打开 cook-rag-web](https://codespaces.new/xuliang-2003/all-in-rag?ref=cook-rag-web)

本目录是 All-in-RAG 第八章的独立网页版。保留原有命令行示例。使用仓库内 HowToCook 的 322 份 Markdown，跳过模板。菜名相同的文档按路径区分。

## 开始

选择上面的分支创建 Codespace。容器安装依赖、下载校验过的 BGE 小模型和部分精选原图，首次构建索引需要一点时间。到 Ports 打开 8000 的浏览器链接，保持端口为 Private。关闭 Codespace 前请停止它以节约计算时间。

本地 Python 3.12 及以上，先进入 code/C8/webapp。直接运行 `python server.py` 即可用 BM25 检索，浏览器打开 http://127.0.0.1:8000 。完整安装方式如下。

```sh
python -m pip install -r requirements.txt
python vectors.py
python photos.py
python -m unittest -v
python server.py
```

在 Linux 也可运行 `bash setup.sh`，随后用 `.venv/bin/python server.py` 启动。Codespaces 自动启动日志在本目录 .cache/server.log。

若自动启动未完成，在云编辑器的「运行和调试」中选择「启动菜谱服务」。需要验证后端时，可在服务已启动的情况下单独运行「验证菜谱问答」，或用 `python check_live.py`。该检查会在有密钥时发起至多一次真实请求，计入同一服务的次数上限。请勿把 8000 端口设为公开。

## 查询与额度

试试「推荐几个简单的素菜」「红烧肉需要什么食材」「宫保鸡丁怎么做」。点击菜谱查看用量、步骤和来源路径。收藏和最近 15 条问题保存在此浏览器。关键词限制和难度分类来自菜谱，无法保证过敏原、素食或忌口要求，请核对原料。

AI 解答通过 https://aihubmix.com/v1 接入。优先读取后端环境变量 AIHUBMIX_API_KEY。仅在 xuliang-2003/all-in-rag 的 Codespaces 中兼容以 OPENAI_API_KEY 为名存储的 AIHubMix 密钥。请勿把 OpenAI 官方密钥用于此网关。可在 GitHub 个人 Settings → Codespaces → Codespaces secrets 添加，Repository access 仅选自己的目标仓库，随后重新启动 Codespace。勿将密钥写入源码或聊天。个人密钥适用于该仓库下你的 Codespace，务必只运行可信代码。应用供个人开发使用，不带账户认证。

浏览、收藏和查菜谱不会请求 AIHubMix。点击查询结果里的 「用 AIHubMix 解答」才会向 AIHubMix 发送当前问题和一至两份相关菜谱节选。模型为 coding-glm-5-turbo-free，每次最多输出 350 tokens，不自动重试。每个后端进程最多发起 5 次请求，失败也计数，成功回答按问题在内存缓存，重启会重置。这不是账户级费用上限。

## 检索实现

若 AIHubMix 将试用上限提示包装成普通回复，后端会暂停新生成请求，不会把提示作为答案保存。账户额度和进程计数独立，重启不能重置平台额度。平台额度可用后再重启服务。

按标题拆分父文档，长段按 228 字窗口切分并重叠 18 字。对子块执行中文单字和双字 BM25 检索与 BGE-small-zh-v1.5 量化 ONNX 向量检索，FAISS 内积排序后用 RRF 融合，归并到完整菜谱。加入别名、类别、食材、难度和精确菜名规则。模型不可用时回退到 BM25，页脚显示实际模式。无原图时使用图标。原图下载仅接受与仓库 Git LFS 指针摘要一致的文件。

基于 [Datawhale All-in-RAG](https://github.com/datawhalechina/all-in-rag) 第八章改编，沿用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。菜谱与原图来自 [HowToCook](https://github.com/Anduin2017/HowToCook)，模型来自 [Xenova/bge-small-zh-v1.5](https://huggingface.co/Xenova/bge-small-zh-v1.5)。
