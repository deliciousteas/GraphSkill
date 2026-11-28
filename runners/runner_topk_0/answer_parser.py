from typing import Any

def parse_answer(answer_str: str, ground_truth: Any) -> Any:
    """
    Parse answer string to appropriate type based on ground truth.

    Attempts to convert the extracted answer string to the same type as the ground truth
    for fair comparison. Handles numbers, lists, booleans, and strings.

    Args:
        answer_str: Extracted answer string from LLM
        ground_truth: Ground truth value (determines expected type)

    Returns:
        Parsed answer in appropriate type, or original string if parsing fails
    """
    import re
    import ast

    if answer_str is None:
        return None

    answer_str = str(answer_str).strip()

    # Handle boolean ground truth
    if isinstance(ground_truth, bool):
        answer_lower = answer_str.lower()
        if 'true' in answer_lower or answer_lower == '1':
            return True
        elif 'false' in answer_lower or answer_lower == '0':
            return False
        return answer_str

    # Handle list ground truth
    if isinstance(ground_truth, (list, tuple)):
        # Try to find and parse a list pattern [...]
        list_match = re.search(r'\[([^\]]*)\]', answer_str)
        if list_match:
            try:
                parsed_list = ast.literal_eval(list_match.group(0))
                return parsed_list
            except:
                pass
        return answer_str

    # Handle numeric ground truth (int or float)
    if isinstance(ground_truth, (int, float)):
        # Extract first number from answer
        num_match = re.search(r'-?\d+\.?\d*', answer_str)
        if num_match:
            num_str = num_match.group(0)
            try:
                if isinstance(ground_truth, int):
                    return int(float(num_str))
                else:
                    return float(num_str)
            except:
                pass
        return answer_str

    # Handle None ground truth (no parsing needed)
    if ground_truth is None:
        return answer_str

    # Default: return as string
    return answer_str

