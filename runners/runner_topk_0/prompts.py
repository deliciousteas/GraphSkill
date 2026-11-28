"""Code-generation prompt without retrieved material."""


def create_code_generation_prompt(question_text, is_weighted, is_directed, args):
    directed = 'directed' if is_directed else 'undirected'
    weighted = 'weighted' if is_weighted else 'unweighted'
    graph_class = 'nx.DiGraph()' if is_directed else 'nx.Graph()'
    args_desc = 'Additional parameters: ' + ', '.join(f'{k}={v}' for k, v in args.items()) if args else 'None'
    return f'''You are tasked with implementing a Python function to solve a graph problem.

# Task Description:
{question_text}

Graph Properties:
- Type: {directed}, {weighted}

Input:
- edge_list: A {weighted} {directed} graph represented as a list of edges.
  - If weighted: Each edge is [source, target, weight] where weight is a float.
  - If unweighted: Each edge is [source, target].
- {args_desc}

# Requirements:
1. Implement a function that takes an edge list representation of the graph
2. Convert the edge list to a NetworkX {graph_class} object
3. Use NetworkX functions to solve the task
4. Return the result as specified in the task description
5. Return None if any error occurs during execution

# Important Notes:
- Pay attention to parameter names, types, and return values
- Handle edge cases (empty graphs, disconnected components, etc.)
- Use try-except blocks to catch errors and return None on failure

# Your Task:
Generate a complete Python function that solves this problem. Include:
1. Necessary imports (networkx as nx, etc.)
2. Function definition with clear parameter names
3. Edge list to NetworkX graph conversion
4. NetworkX operations to solve the task
5. Return statement with the correct result type
6. Error handling (return None on errors)

Provide your implementation in a Python code block:
'''
