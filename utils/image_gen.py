import os
from openai import OpenAI


def generate_landscape_image(prompt: str) -> tuple[str | None, str | None]:
    """
    Generate a landscape design image using DALL-E 3.

    Returns:
        (image_url, error_message) — one of them will be None
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None, "未设置 OPENAI_API_KEY 环境变量"

    client = OpenAI(api_key=api_key)

    try:
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="standard",
            n=1,
        )
        image_url = response.data[0].url
        return image_url, None
    except Exception as e:
        return None, f"图片生成失败：{str(e)}"
