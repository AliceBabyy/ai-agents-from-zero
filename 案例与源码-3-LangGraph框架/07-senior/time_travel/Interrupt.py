from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver


class State(TypedDict):
    action: str
    approved: Optional[bool]


def approval_node(state: State):
    # 1. 暂停点：interrupt 接收一个可序列化的 payload，会返回给调用方
    # 这里将等待审批的 action 信息传出去
    user_decision = interrupt({"question": f"是否批准操作: {state['action']}?"})

    # 3. 恢复后，user_decision 就是 Command(resume=...) 中传入的值
    # 这里将审批结果写回状态
    return {"approved": user_decision}


# 构建图
builder = StateGraph(State)
builder.add_node("approval_node", approval_node)
builder.add_edge(START, "approval_node")
builder.add_edge("approval_node", END)

# 2. 必须挂载 checkpointer，否则 interrupt 无法保存状态
app = builder.compile(checkpointer=InMemorySaver())

# 首次调用，图会暂停在 interrupt 处
config = {"configurable": {"thread_id": "approval-thread-1"}}
result = app.invoke({"action": "删除数据库"}, config)

# 查看暂停时暴露的信息 (在 result["__interrupt__"] 中)
print("--- 等待审批 ---")
print(result["__interrupt__"])

# 4. 恢复执行：通过 Command(resume=...) 将人工决定传回图中
# 传入的 True 会成为 approval_node 中 user_decision 的值
print("\n--- 审批通过，恢复执行 ---")
final_result = app.invoke(Command(resume=True), config)
print(final_result)