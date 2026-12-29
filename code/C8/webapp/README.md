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

## 使用阿里云百炼

在 GitHub 个人 Settings → Codespaces → Codespaces secrets 保存北京地域的 `DASHSCOPE_API_KEY`，仅授权目标仓库，停止再启动 Codespace。可选的 `DASHSCOPE_WORKSPACE_ID` 只填业务空间 ID，不含括号、域名或协议。提供 ID 时使用专属域名，否则走北京公共 DashScope 接入点。密钥只供后端使用。请保持端口私有，勿将密钥粘贴到网页、源码或命令行。

程序使用 Python 标准库调用百炼的 OpenAI 兼容 Chat Completions 接口，模型固定为 `qwen4-max`。查询页面默认勾选「流式显示」，取消勾选则一次性返回全文。点击「用千问解答」会把问题和一至两份菜谱节选发送给百炼，可能产生费用。浏览、收藏和搜索均不请求模型。当前版本不读取旧的 OpenAI 或 AIHubMix 密钥，也不切换供应商。

关闭深度思考，每次最多输出 350 个 token。每个后端进程最多发出 5 次请求，失败也计数，且不自动重试。流式与非流式共享缓存，仅保存完整回答。重启进程清空缓存和次数计数，平台的计费和限额独立计算。

`python check_access.py` 只检查配置是否存在及格式是否有效，不请求远端。`python check_live.py` 测试普通问答，最多触发一次真实调用。单元测试全部使用模拟响应。

接口说明见[北京地域接入信息](https://help.aliyun.com/zh/model-studio/beijing-access-information)和[百炼流式输出](https://help.aliyun.com/zh/model-studio/stream)。

## 检索实现

按标题拆分父文档，长段按 228 字窗口切分并重叠 18 字。对子块执行中文单字和双字 BM25 检索与 BGE-small-zh-v1.5 量化 ONNX 向量检索，FAISS 内积排序后用 RRF 融合，归并到完整菜谱。加入别名、类别、食材、难度和精确菜名规则。模型不可用时回退到 BM25，页脚显示实际模式。无原图时使用图标。原图下载仅接受与仓库 Git LFS 指针摘要一致的文件。

基于 [Datawhale All-in-RAG](https://github.com/datawhalechina/all-in-rag) 第八章改编，沿用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。菜谱与原图来自 [HowToCook](https://github.com/Anduin2017/HowToCook)，模型来自 [Xenova/bge-small-zh-v1.5](https://huggingface.co/Xenova/bge-small-zh-v1.5)。
