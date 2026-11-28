"""Independent OpenAI-compatible code generation client."""
import os
from pathlib import Path


def create_code_generator(model_name):
    # Keep the project .env convention without importing other project modules.
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parents[2] / '.env', override=True)
    except ImportError:
        pass
    from openai import OpenAI
    if model_name.startswith('deepseek'):
        key, base_url = os.getenv('DEEPSEEK_API_KEY'), 'https://api.deepseek.com'
    elif model_name.startswith(('gpt-', 'o1', 'o3', 'o4')):
        key, base_url = os.getenv('OPENAI_API_KEY'), None
    else:
        raise ValueError('Supported models: DeepSeek and OpenAI model names')
    if not key:
        raise ValueError('Missing API key for selected model')
    return CodeGenerator(OpenAI(api_key=key, base_url=base_url), model_name)


class CodeGenerator:
    def __init__(self, client, model_name):
        self.client, self.model_name = client, model_name

    def generate(self, prompt):
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{'role': 'system', 'content': 'You are a helpful assistant in graph tasks.'},
                      {'role': 'user', 'content': prompt}],
            temperature=0.0, stream=False,
        )
        usage = response.usage
        return {'text': response.choices[0].message.content or '',
                'input_tokens': usage.prompt_tokens if usage else None,
                'output_tokens': usage.completion_tokens if usage else None}
