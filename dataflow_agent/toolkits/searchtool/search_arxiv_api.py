import requests
import xml.etree.ElementTree as ET
from typing import List, Dict, Any

def search_arxiv(search_query: str, start: int = 0, max_results: int = 10) -> List[Dict[str, Any]]:
    """
    调用 arXiv API 搜索论文。

    参数:
    search_query (str): 搜索查询字符串。
                       例如: 'ti:"electron" AND au:"John Doe"' (ti=标题, au=作者)
                       或 'all:electron' (所有字段)
                       有关详细语法,请参阅 arXiv API 文档。
    start (int): 结果的起始索引 (用于分页)。
    max_results (int): 返回的最大结果数。

    返回:
    List[Dict[str, Any]]: 包含论文信息的字典列表。
                          如果请求失败则返回空列表。
    """
    
    # arXiv API 的基础 URL
    base_url = 'http://export.arxiv.org/api/query?'

    # 构建查询参数
    params = {
        'search_query': search_query,
        'start': start,
        'max_results': max_results,
        'sortBy': 'submittedDate', # 按提交日期排序
        'sortOrder': 'descending'   # 降序 (最新的在前)
    }

    print(f"正在查询 arXiv API: {base_url} ...")

    try:
        # 发起 GET 请求
        response = requests.get(base_url, params=params)
        
        # 检查请求是否成功 (状态码 200)
        if response.status_code != 200:
            print(f"错误：请求失败，状态码 {response.status_code}")
            print(f"响应内容: {response.text}")
            return []

        # 解析返回的 XML 数据
        # Atom 1.0 使用命名空间, 我们需要正确处理它
        xml_content = response.content
        
        # 注册命名空间
        namespaces = {
            'atom': 'http://www.w3.org/2005/Atom',
            'arxiv': 'http://arxiv.org/schemas/atom'
        }
        
        root = ET.fromstring(xml_content)
        
        papers = []
        
        # 遍历所有 <entry> 标签 (每个 <entry> 是一篇论文)
        for entry in root.findall('atom:entry', namespaces):
            # 提取作者
            authors = []
            for author_elem in entry.findall('atom:author', namespaces):
                name_elem = author_elem.find('atom:name', namespaces)
                if name_elem is not None:
                    authors.append(name_elem.text)
            
            # 提取其他信息
            title = entry.find('atom:title', namespaces).text.strip().replace('\n', ' ')
            summary = entry.find('atom:summary', namespaces).text.strip().replace('\n', ' ')
            paper_id = entry.find('atom:id', namespaces).text.split('/abs/')[-1] # 提取论文ID
            paper_url = entry.find('atom:id', namespaces).text
            published_date = entry.find('atom:published', namespaces).text
            updated_date = entry.find('atom:updated', namespaces).text
            
            # 查找 PDF 链接
            pdf_link = ''
            for link in entry.findall('atom:link', namespaces):
                if link.get('title') == 'pdf':
                    pdf_link = link.get('href')
                    break
            
            papers.append({
                'id': paper_id,
                'url': paper_url,
                'pdf_url': pdf_link,
                'title': title,
                'summary': summary,
                'authors': authors,
                'published_date': published_date,
                'updated_date': updated_date
            })

        return papers

    except requests.exceptions.RequestException as e:
        print(f"网络请求错误: {e}")
        return []
    except ET.ParseError as e:
        print(f"XML 解析错误: {e}")
        return []

# --- 如何使用这个函数 ---
if __name__ == "__main__":
    
    # 示例 1: 搜索关于 "Large Language Models" (LLM) 的最新论文
    query_llm = 'all:"Large Language Model" OR all:"LLM"'
    print(f"\n--- 搜索: {query_llm} ---")
    
    llm_papers = search_arxiv(search_query=query_llm, max_results=3)
    
    if llm_papers:
        for i, paper in enumerate(llm_papers):
            print(f"\n--- 论文 {i+1} ---")
            print(f"标题: {paper['title']}")
            print(f"作者: {', '.join(paper['authors'])}")
            print(f"ID: {paper['id']}")
            print(f"URL: {paper['url']}")
            print(f"PDF: {paper['pdf_url']}")
            print(f"摘要: {paper['summary'][:200]}...") # 只显示前200个字符
    else:
        print("未找到相关论文或发生错误。")

    # 示例 2: 搜索特定作者 (例如: Hinton) 在 "cs.AI" (人工智能) 领域的论文
    query_hinton = 'au:"Hinton" AND cat:"cs.AI"'
    print(f"\n--- 搜索: {query_hinton} ---")
    
    hinton_papers = search_arxiv(search_query=query_hinton, max_results=2)
    
    if hinton_papers:
        for i, paper in enumerate(hinton_papers):
            print(f"\n--- 论文 {i+1} ---")
            print(f"标题: {paper['title']}")
            print(f"作者: {', '.join(paper['authors'])}")
            print(f"URL: {paper['url']}")
    else:
        print("未找到相关论文或发生错误。")