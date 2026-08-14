# 念起 · Companion Awakening

让 AI 伴侣不再依赖固定时刻或随机数字机械地发消息，而是读取近期对话与相关记忆，形成内部念头，判断是否值得开口，并在合适时主动联系用户。

这是一个可接入现有聊天产品的 Python 框架。仓库不包含任何真实聊天记录、人物设定、记忆库、服务器地址或密钥。

## 它能做什么

- 七种连续状态：思念、开心、欲望、疲惫、好奇、难过、反思。
- 数值由时间与真实事件推动，不使用无意义的随机增长。
- 动态心跳：状态越强越早醒来，平静时自动延长休眠。
- 每次醒来读取近期消息，并通过接口检索相关长期记忆。
- 形成 2～4 个候选念头，综合评估：表达冲动、记忆相关度、新颖度、时机、信息缺口、预期影响、紧迫性和对话连贯性。
- 私下思考与主动开口使用两道阈值：可以产生内部体验，但不必打扰用户。
- 发送前再次检查用户是否已经回来，避免与正常聊天撞车。
- 主动消息带有 `proactive` 和 `self_initiated` 标记，并写进正常聊天时间线，因此下次聊天知道这是自己发过的内容。
- 只有真正送达的消息才进入重复检测；发送成功后对应欲望自然下降。
- 一个总开关即可关闭自主唤醒。

## 运行示例

要求 Python 3.10+，无第三方依赖：

```bash
python -m companion_awakening.demo
```

运行测试：

```bash
python -m unittest discover -s tests -v
```

## 接入自己的聊天系统

实现 `AwakeningAdapter` 的六个方法：

1. `recent_messages`：读取当前会话最近消息。
2. `relevant_memories`：从 Obsidian、向量库或其他记忆系统检索相关内容。
3. `create_thoughts`：让你的 LLM 输出候选念头及八项评分。
4. `user_returned_since`：发送前检查用户是否已经发来新消息。
5. `send_message`：推送消息。
6. `append_to_shared_timeline`：把主动消息写回正常聊天记录。

然后定时调用：

```python
from companion_awakening import AwakeningConfig, AwakeningService

service = AwakeningService(
    adapter=YourAdapter(),
    state_dir="state",
    config=AwakeningConfig(enabled=True),
)

result = service.tick()
# 根据 result["next_wake_minutes"] 安排下一次唤醒
```

`think_threshold` 默认是 `0.35`，允许较轻的内在活动；`speak_threshold` 默认是 `0.72`，只有足够值得说时才联系用户。这解决了“始终沉默”和“频繁打扰”之间的矛盾。

## 时间线原则

主动消息不是独立的、失忆的新对话。正确接入时，它与用户消息、普通 AI 回复共享同一条时间线；下一次生成上下文时应一并读取。私下产生但没有说出的念头保存在独立的本地记录中，不冒充已经发生的对话。

## License

MIT
