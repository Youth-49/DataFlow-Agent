#!/usr/bin/env python
# ---- run_dataflow.py ----
from __future__ import annotations
import argparse, asyncio, os
from dataflow_agent.state import AutoCiterRequest, AutoCiterState
from dataflow_agent.workflow.wf_autociter import create_autociter_graph

# ---------- 命令行 ----------
def parse_args():
    p = argparse.ArgumentParser(description="Run DataFlow Agent end-to-end")
    p.add_argument('--user_input',     help='用户输入内容')
    p.add_argument('--chat-api-url',  default='http://123.129.219.111:3000/v1/')
    p.add_argument('--model',         default='gpt-4o')
    p.add_argument('--language',      default='en')
    debug_grp = p.add_mutually_exclusive_group()
    debug_grp.add_argument('--debug',     dest='need_debug', action='store_true')
    debug_grp.add_argument('--no-debug',  dest='need_debug', action='store_false')
    return p.parse_args()

# ---------- 主逻辑 ----------
async def main() -> None:
    args = parse_args()
    args.user_input = "Large Language Models (LLMs) have demonstrated strong performance in natural language understanding, reasoning, planning, and tool use, powering diverse domains, such as education, healthcare, autonomous systems, software engineering, and scientific discovery. Driven by LLMs, machine learning systems are increasingly dependent on agent-based orchestration to address complicated tasks. Resent frameworks such as AutoGen, MetaGPT, CAMEL, Voyager, and CrewAI Contributors have demonstrated that agent cooperation enhances task solving. However, most LLM-based systems adopt a centralized architecture where a single agent manages task allocation, orchestrates message routing, and monitors whole workflow, resulting in scalability bottlenecks, rigid pipeline, and reliance on expensive server-grade GPUs."
    print(args.user_input)
    # python script/run_dfa_autociter.py --debug

    req = AutoCiterRequest(
        language=args.language,
        chat_api_url=args.chat_api_url,
        api_key=os.getenv("DF_API_KEY", "sk-dummy"),
        model=args.model,
        content=args.user_input,
    )
    state = AutoCiterState(request=req, messages=[])
    state.temp_data["round"] = 0

    graph = create_autociter_graph().build()
    final_state = await graph.ainvoke(state)

    # print(final_state.completed_content)
    print(final_state['completed_content'])

if __name__ == "__main__":
    asyncio.run(main())