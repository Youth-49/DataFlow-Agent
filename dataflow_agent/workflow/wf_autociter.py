"""
autociter workflow
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
生成时间: 2025-11-09 16:01:24

1. 在 **TOOLS** 区域定义需要暴露给 Prompt 的前置工具
2. 在 **NODES**  区域实现异步节点函数 (await-able)
3. 在 **EDGES**  区域声明有向边
4. 最后返回 builder.compile() 或 GenericGraphBuilder
"""

from __future__ import annotations
import json
from dataclasses import Field
from pydantic import BaseModel
from dataflow_agent.state import AutoCiterRequest, AutoCiterState
from dataflow_agent.graghbuilder.gragh_builder import GenericGraphBuilder
from dataflow_agent.workflow.registry import register
# from dataflow_agent.agentroles import get_agent_cls, create_agent
from dataflow_agent.agentroles.paper_analyzer_agent import create_paper_analyzer
from dataflow_agent.agentroles.searcher_agent import create_searcher
from dataflow_agent.agentroles.ranker_agent import create_ranker
from dataflow_agent.agentroles.citation_generator_agent import create_citation_generator

from dataflow_agent.toolkits.searchtool.search_arxiv_api import search_arxiv

from dataflow_agent.toolkits.tool_manager import get_tool_manager
from langchain.tools import tool
from langgraph.graph import StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from dataflow_agent.graghbuilder.gragh_builder import GenericGraphBuilder
from dataflow_agent.logger import get_logger

log = get_logger(__name__)

@register("autociter")
def create_autociter_graph() -> GenericGraphBuilder:  # noqa: N802
    """
    Workflow factory: dfa run --wf autociter
    """
    builder = GenericGraphBuilder(state_model=AutoCiterState,
                                  entry_point="paper_analyzer")  # 自行修改入口

    # ----------------------------------------------------------------------
    # TOOLS (pre_tool definitions)
    # ----------------------------------------------------------------------
    @builder.pre_tool("user_input", "paper_analyzer")
    def get_user_input(state: AutoCiterState):
        state.original_content = state.request.content
        return state.request.content
    
    @builder.pre_tool("claims_with_papers", "ranker")
    def get_argument_paper_mapping(state: AutoCiterState):
        for claim in state.claims_with_papers:
            paper_list = search_arxiv(search_query=claim["claim_text"])
            claim["searched_papers"] = paper_list
            print(claim["claim_text"])
            print([paper["id"] for paper in paper_list])
        return state.claims_with_papers
    
    @builder.pre_tool("user_input", "citation_generator")
    def get_original_content(state: AutoCiterState):
        return state.original_content
    
    @builder.pre_tool("claims_with_ranked_papers", "citation_generator")
    def get_argument_paper_mapping(state: AutoCiterState):
        return state.claims_with_ranked_papers
    
    # @builder.pre_tool("search_arxiv", "searcher")
    # def search_arxiv(state: AutoCiterState):
    #     for argument in state.argument_list:
    #         paper_list = search_arxiv_api(search_query=argument)
    #         state.argument2paper[argument] = paper_list
    #     return 
    
    # class ArxivSearchInput(BaseModel):
    #     query:str = Field(description="search query for arxiv")

    # @builder.post_tool("searcher")
    # @tool(args_schema=ArxivSearchInput)
    # def search_arxiv(query):
    #     for argument in state.argument_list:
    #         paper_list = search_arxiv_api(search_query=argument)
    #         state.argument2paper[argument] = paper_list

    # # 后置工具就是让agent选择的工具，可以定制多个；
    # class ModuleListInput(BaseModel):
    #     #这里要写好工具的描述，agent会根据实际上下文输入参数：
    #     module_list: list = Field(
    #         description="List of dotted-path python modules or file paths"
    #     )
    # @builder.post_tool("step2")
    # @tool(args_schema=ModuleListInput)
    # def _post_tool1(module_list):
    #     return func(module_list)

    # ----------------------------------------------------------------------

    # ==============================================================
    # NODES
    # ==============================================================
    async def paper_analyzer_node(state: AutoCiterState) -> AutoCiterState:
        paper_analyzer = create_paper_analyzer(tool_manager=get_tool_manager(), model_name='gpt-4o')
        state = await paper_analyzer.execute(state, use_agent=False)
        return state

    async def searcher_node(state: AutoCiterState) -> AutoCiterState:
        searcher = create_searcher(tool_manager=get_tool_manager(), model_name='gpt-4o')
        state = await searcher.execute(state, use_agent=False)
        return state

    async def ranker_node(state: AutoCiterState) -> AutoCiterState:
        ranker = create_ranker(tool_manager=get_tool_manager(), model_name='gpt-4o')
        state = await ranker.execute(state, use_agent=False)
        return state

    async def citation_generator_node(state: AutoCiterState) -> AutoCiterState:
        citation_generator = create_citation_generator(tool_manager=get_tool_manager(), model_name='gpt-4o')
        state = await citation_generator.execute(state, use_agent=False)
        return state
    
    # ==============================================================
    # 注册 nodes / edges
    # ==============================================================
    nodes = {
        "paper_analyzer": paper_analyzer_node,
        "ranker": ranker_node,
        "citation_generator": citation_generator_node,
    }

    # ------------------------------------------------------------------
    # EDGES  (从节点 A 指向节点 B)
    # ------------------------------------------------------------------
    edges = [
        ("paper_analyzer", "ranker"),
        ("ranker", "citation_generator"),
    ]

    builder.add_nodes(nodes).add_edges(edges)
    return builder