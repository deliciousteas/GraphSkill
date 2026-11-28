from utils.llm_agent.openai_code_generator import OpenAICodeGenerator
from utils.llm_agent.deepseek_code_generator import DeepSeekCodeGenerator
from utils.llm_agent.llama_code_generator import LlaMaGenerator
from utils.llm_agent.opencoder_code_generator import OpenCoderGenerator
from typing import List
from rapidfuzz import fuzz, process
import ast
import json
import re

def to_python_list(s: str):
    # Regex to check if string looks exactly like a Python list
    # (starts with [ , ends with ], allows nested structures)
    list_pattern = r'^\s*\[.*\]\s*$'

    if re.match(list_pattern, s):
        try:
            # Safely evaluate to Python object
            return ast.literal_eval(s)
        except (SyntaxError, ValueError):
            pass  # fall back to fixing

    # --- Try to fix "similar to list" strings ---
    fixed = s.strip()

    # Common fixes
    if not fixed.startswith("["):
        fixed = "[" + fixed
    if not fixed.endswith("]"):
        fixed = fixed + "]"

    # Replace semicolons with commas, remove extra spaces
    fixed = re.sub(r';', ',', fixed)
    fixed = re.sub(r'\s+', ' ', fixed)

    try:
        return ast.literal_eval(fixed)
    except Exception as e:
        raise ValueError(f"Could not convert to list: {s} (fixed: {fixed})") from e


def retrieve_documentation_chapter(
    query: str,
    openai_model: OpenAICodeGenerator|DeepSeekCodeGenerator|OpenCoderGenerator|LlaMaGenerator,
    chapters_and_descs: dict[str: str] = None,
    explored_choices: List[str] = None,
    top_k: int = 3,
    llm_descision: bool = False,
) -> str:
    """
    If retrieved_docs is provided, append them to the user query as context before generation.
    """
    # The caller supplies top_k; llm_descision controls how the model chooses.
    # 1. LLM 根据任务描述和可用章节的名称、描述，返回它认为相关的章节名列表。
    
    instrcution = "You will be provided with a description of graph task and a dictionary of chapter names and their descriptions.\n**For NP-hard Problem, you MUST first check 'Approximations and Heuristics'**"
    if llm_descision:
        select_chapter_prompt = "Choose UNIQUE items from **Available Chapters** that are essential for the given task."
    else:
        select_chapter_prompt = f"Choose exactly {top_k} UNIQUE items from **Available Chapters** that are essential for the given task."

    # 第一次检索，返回<=top_k个chapter，
    # 第N次检索，通知大模型哪些章节已经探索过，并要求排除这些章节
    # 概要 由大模型自行决定，缺点在于可解释性不强。
    if chapters_and_descs and not explored_choices:
        string_representation = json.dumps(chapters_and_descs)
        prompt = (
            f"{instrcution}\n"
            f"Task: Select the chapter keys that most directly help solve the user query.\n\n"
            f"User Query:\n{query}\n\n"
            "Step 1: Determine the most appropriate NetworkX function required to solve the task.\n"
            "Step 2: Based on the selected function, identify the documentation chapter "
            "Available Chapters (key -> description):\n"
            f"{string_representation}\n\n"
            "Requirements:\n"
            f"- {select_chapter_prompt}\n"
            "- Keys MUST match exactly and be case-sensitive (use the dictionary keys as-is).\n"
            f"- If fewer than {top_k} eligible keys exist, return as many as exist (>= 0).\n\n"
            "Selection Guidelines (apply in order):\n"
            "1) Direct capability: prefer chapters whose descriptions indicate functions/algorithms/APIs that can directly fulfill the query.\n"
            "2) Specificity over breadth: prefer narrowly-scoped chapters that target the requested operation.\n"
            "3) Disambiguation: when multiple are similar, pick the one most likely to lead to an immediately usable function.\n\n"
            "Output format (STRICT):\n"
            f"- Return ONLY a Python list literal, using double quotes, e.g.: "
            '["key1", "key2", "key3"]\n'
            "- No explanations, no code fences, no extra text.\n"
            "- If nothing fits, return [].\n\n"
            "Validate internally before answering:\n"
            "- All items are present in **Available Chapters** keys.\n"
            f"- Items are unique.\n"
        )
         # 由大模型检索得到的chapter -key
        chapter_name = openai_model.generate(prompt)
    elif chapters_and_descs and explored_choices:
        string_representation = json.dumps(chapters_and_descs)
        explored_choices_str = json.dumps(explored_choices)
        prompt = (
            f"{instrcution}\n"
            f"Task: Select the chapter keys that most directly help solve the user query.\n\n"
            f"User Query:\n{query}\n\n"
            "Step 1: Determine the most appropriate NetworkX function required to solve the task.\n"
            "Step 2: Based on the selected function, identify the documentation chapter "
            "Available Chapters (key -> description):\n"
            f"{string_representation}\n\n"
            "Already Explored (exclude these exact keys):\n"
            f"{explored_choices_str}\n\n"
            "Requirements:\n"
            f"- {select_chapter_prompt}\n"
            "- Keys MUST match exactly and be case-sensitive (use the dictionary keys as-is).\n"
            "- Do NOT include any key that appears in **Already Explored**.\n"
            "Selection Guidelines (apply in order):\n"
            "1) Direct capability: prefer chapters whose descriptions indicate functions/algorithms/APIs that can directly fulfill the query.\n"
            "2) Specificity over breadth: prefer narrowly-scoped chapters that target the requested operation.\n"
            "3) Disambiguation: when multiple are similar, pick the one most likely to lead to an immediately usable function.\n\n"
            "Output format (STRICT):\n"
            f"- Return ONLY a Python list literal, using double quotes, e.g.: "
            '["key1", "key2", "key3"]\n'
            "- No explanations, no code fences, no extra text.\n"
            "- If nothing fits, return [].\n\n"
            "Validate internally before answering:\n"
            "- All items are present in **Available Chapters** keys.\n"
            "- No item appears in **Already Explored**.\n"
            f"- Items are unique.\n"
        )
        # 由大模型检索得到的chapter -key
        chapter_name = openai_model.generate(prompt)
    else:
        print("Bug in chapter dict")
        import pdb;pdb.set_trace()
        chapter_name = None
    if chapter_name == "None":
        chapter_name = None
        print("str Nooone")
    if chapter_name == None:
        print("None typeeeeeee")
    # import pdb;pdb.set_trace()
    chapter_name_lst_type = to_python_list(chapter_name.strip())
    chapter_name = []
    all_chapters = list(chapters_and_descs.keys())

    #大模型根据任务描述，从当前可用的章节中选择 top_k 个章节名称
    # 如果返回的名称与可用章节键不完全匹配，程序会尝试模糊匹配
    # 相似度达到 75 分才保留最佳匹配，低于阈值的名称会被丢弃。

    if not set(chapter_name_lst_type).issubset(chapters_and_descs):
        for name in chapter_name_lst_type:
            best_match = process.extractOne(name, all_chapters, scorer=fuzz.ratio) #模糊字符匹配
            if name in all_chapters:
                chapter_name.append(name)
            elif best_match[1] >= 75:
                chapter_name.append(best_match[0])
    else:
        chapter_name = chapter_name_lst_type
        

    excluded = set(explored_choices or [])
    chapter_name = list(dict.fromkeys(name for name in chapter_name if name not in excluded))[:top_k]
    print(f"\n[chpater name]: {chapter_name}\n")
    return chapter_name
