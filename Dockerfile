FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GEMINI_API_KEY="" \
    BAICHUAN_API_KEY="" \
    KIMI_API_KEY="" \
    MOONSHOT_API_KEY="" \
    OPENGPT_API_KEY="" \
    DASHSCOPE_API_KEY="" \
    GEMINI_GEN_MODEL="gemini-2.5-pro" \
    DASHSCOPE_MODEL="qwen-plus" \
    TZ=Asia/Shanghai

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential wget curl git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY run_tagger.py /app/run_tagger.py
COPY data /app/data

RUN pip install --upgrade pip && \
    pip install google-genai faiss-cpu pandas numpy tqdm tenacity openpyxl openai

CMD ["python", "run_tagger.py"]