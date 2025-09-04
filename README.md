# AutoTagFlow

**AutoTagFlow** 是一个基于大模型的 **测试用例自动打标签工具**，支持大规模用例（10万条）处理，同时提供批次调试和自动抽样功能，便于人工审核标签质量。

---

## 📂 项目结构

```
AutoTagFlow/
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── run_tagger.py
├── README.md
├── .env                 # 环境变量 (API密钥等)
└── data/
    ├── cases.csv        # 待打标签用例 (列: case_id, text)
    └── labels.csv       # 标签库 (列: label, optional_desc(可选))
└── out/                 # 输出目录 (自动创建)
    ├── tags.csv         # 打标结果
    ├── tags.xlsx        # Excel 版本
    ├── sample_for_review.csv  # 自动抽样用于人工审查
    ├── checkpoint.jsonl       # 断点恢复文件
    ├── labels.faiss          # FAISS 索引文件 (首次运行生成)
    └── labels_meta.parquet   # 标签元数据文件 (首次运行生成)
```

---

## ⚡ 功能概览

1. **自动打标签**：使用多种大语言模型对测试用例进行多标签标注。
2. **向量召回**：利用模型生成的向量和 FAISS 索引，快速召回候选标签。
3. **LLM 精排**：通过大语言模型 API，对候选标签进行精细化语义判断，输出最相关的标签。
4. **Token 预算控制**：智能调整候选标签数量，确保 LLM 输入不超上下文限制。
5. **批次处理**：支持按批次（batch）处理大规模数据，防止内存或 token 超限。
6. **断点恢复**：生成 `checkpoint.jsonl`，支持中断后从上次进度继续处理。
7. **自动抽样**：每批处理完成后自动生成 `sample_for_review.csv`，便于人工检查标签质量。
8. **调试模式**：可只处理前 100 条用例，快速验证流程。
9. **限制处理条数**：通过命令行参数处理前 N 条。
10. **多模型支持**：支持 Google Gemini、阿里云百炼(Qwen)、百炼、Kimi、OpenGPT 等多种大语言模型。
11. **Docker & Makefile 一键运行**：无需本地环境配置，直接通过命令启动。

---

## 🔑 环境配置

### 1. `.env` 文件

在项目根目录（与 `Dockerfile`, `Makefile` 同级）创建一个名为 `.env` 的文件，并添加你的模型 API Key：

> ⚠️ **安全提醒**: `.env` 文件包含敏感信息，已经添加到 `.gitignore` 中，不会被提交到版本控制系统。请确保不要手动将其添加到 Git 跟踪中。

```env
# .env 文件内容

# Google Gemini API Key (默认使用)
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
# 可选: 指定要使用的 Gemini 模型 (默认 gemini-2.5-pro)
# GEMINI_GEN_MODEL=gemini-2.0-pro

# 阿里云百炼平台(DashScope) API Key (如需使用Qwen模型)
DASHSCOPE_API_KEY=YOUR_DASHSCOPE_API_KEY_HERE
# 可选: 指定要使用的百炼模型 (默认 qwen-plus)
# DASHSCOPE_MODEL=qwen-turbo

# 百炼 API Key (如需使用百炼模型)
BAICHUAN_API_KEY=YOUR_BAICHUAN_API_KEY_HERE

# Kimi API Key (Moonshot AI) (如需使用 Kimi 模型)
MOONSHOT_API_KEY=YOUR_MOONSHOT_API_KEY_HERE

# OpenGPT API Key (如需使用 OpenGPT 模型)
OPENGPT_API_KEY=YOUR_OPENGPT_API_KEY_HERE
```

### 2. data 目录

在项目根目录创建 data 文件夹，并放入以下文件：

**cases.csv**: 包含待打标签的测试用例。至少需要 case_id 和 text 两列。

```csv
case_id,text
1,用户登录失败后重试三次
2,输入错误验证码提示
3,系统无响应，用户无法进行任何操作
...
```

**labels.csv**: 包含标签库。至少需要 label 列，可选 optional_desc 列。

```csv
label,optional_desc
登录,用户进行登录操作
密码验证,用户输入密码时的校验
验证码,用于身份验证的动态码
系统异常,系统出现非预期行为
...
```

---

## 🚀 使用指南

### 1. 构建 Docker 镜像

```bash
make build
```

### 2. 运行打标任务

**全量运行 (10 万条用例)**：

```bash
make run
```

> 注意: 全量运行可能需要较长时间，建议在后台运行或使用 `make logs` 监控。

**调试模式 (只处理前 100 条)**：

```bash
make debug
```

**处理指定数量的用例 (例如前 500 条)**：

```bash
make limit N=500
```

> 将 500 替换为你需要的数量

### 3. 使用不同模型

默认使用 Google Gemini 模型，如需使用其他模型，可通过命令行参数指定：

```bash
# 使用阿里云百炼(Qwen)模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type dashscope

# 使用百炼模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type baichuan

# 使用 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi

# 使用指定的 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi --model-name moonshot-v1-32k

# 使用 OpenGPT 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type opengpt

# 指定具体模型名称
docker compose run --rm autotaqflow-run python run_tagger.py --model-type gemini --model-name gemini-2.0-pro
docker compose run --rm autotaqflow-run python run_tagger.py --model-type dashscope --model-name qwen-turbo
```

### 4. 查看日志

**查看全量运行日志**：

```bash
make logs
```

**查看调试模式日志**：

```bash
make logs-debug
```

### 5. 手动生成/更新抽样文件

在任何数据处理任务完成后，都可以手动运行此命令来生成或更新 `out/sample_for_review.csv`（最多 50 条）。

```bash
make review
```

### 6. 停止和清理 Docker 容器

```bash
make clean
```

---

## 📊 输出文件说明

- `out/tags.csv`: 包含所有处理过的用例的打标结果。
- `out/tags.xlsx`: tags.csv 的 Excel 版本，方便直接查看。
- `out/sample_for_review.csv`: 自动抽样生成的用例样本，用于人工评估打标质量。
- `out/checkpoint.jsonl`: 记录已处理的用例 ID，支持中断后恢复。
- `out/labels.faiss` & `out/labels_meta.parquet`: FAISS 索引和标签元数据，仅在首次构建时生成。

---

## 💡 自动抽样机制

每完成一个批次的处理，脚本会自动从所有已成功处理的用例中随机抽取 SAMPLE_SIZE 条（默认 50 条），并覆盖更新 `out/sample_for_review.csv`。

这意味着你可以在任务运行时随时查看最新的抽样结果。

`make review` 命令可用于在任务完成后手动重新生成抽样文件。

---

## 🔐 安全说明

项目通过 `.gitignore` 文件确保敏感信息不会被意外提交到代码仓库：

- `.env` 文件已被添加到 `.gitignore` 中，包含 API 密钥等敏感信息
- `out/` 目录中的输出文件不包含敏感信息，但可能包含业务相关数据，请根据实际需求处理

为确保安全：
1. 请勿手动将 `.env` 文件添加到 Git 跟踪中
2. 在共享代码仓库时，需单独告知协作者如何配置 `.env` 文件
3. 生产环境中应使用更安全的密钥管理方案

---

## 🤖 多模型支持

AutoTagFlow 现已支持多种大语言模型：

| 模型类型 | 参数值 | 默认模型 | API密钥环境变量 |
|---------|--------|---------|---------------|
| Google Gemini | `gemini` | `gemini-2.5-pro` | `GEMINI_API_KEY` |
| 阿里云百炼 | `dashscope` | `qwen-plus` | `DASHSCOPE_API_KEY` |
| 百炼 | `baichuan` | `baichuan-default` | `BAICHUAN_API_KEY` |
| Kimi | `kimi` | `kimi-default` | `KIMI_API_KEY` |
| OpenGPT | `opengpt` | `opengpt-default` | `OPENGPT_API_KEY` |

> ⚠️ 注意：百炼和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

### 模型切换示例

```bash
# 使用默认的 Gemini 模型
make run

# 使用阿里云百炼(Qwen)模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type dashscope

# 使用指定的百炼模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type dashscope --model-name qwen-turbo
```

---

## ⚙️ run_tagger.py 参数说明

- `--debug`: 启用调试模式，只处理前 100 条用例。
- `--limit N`: 限制处理前 N 条用例（优先级高于 --debug）。
- `--batch-size N`: 设置每批处理的用例数量（默认 1000）。
- `--topk K`: 设置 FAISS 检索的候选标签数量（默认 20）。
- `--max-labels N`: 设置 LLM 最终最多返回的标签数量（默认 5）。
- `--min-conf FLOAT`: 设置 LLM 输出标签的最小置信度阈值（默认 0.45）。
- `--model-type TYPE`: 设置使用的模型类型（gemini, dashscope, kimi, baichuan, opengpt）。
- `--model-name NAME`: 设置具体的模型名称。

### 示例:

```bash
# 运行前 500 条，每批处理 200 条，LLM 最多返回 3 个标签，置信度至少 0.6
make limit N=500

# 使用阿里云百炼模型处理前 1000 条
docker compose run --rm autotaqflow-run python run_tagger.py --model-type dashscope --limit 1000

# 使用指定的百炼模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type dashscope --model-name qwen-turbo --limit 1000
```

> 注意: 若要自定义 batch-size, topk 等参数，可直接修改 Makefile 的 command 部分，或使用 docker compose run 命令传递参数，例如:
> 
> ```bash
> docker compose run --rm autotaqflow-run python run_tagger.py --limit 500 --batch-size 200 --max-labels 3 --min-conf 0.6 --model-type dashscope
> ```

---

## ⚠️ 注意事项

- **API Key**: 确保 .env 文件中对应模型的 API_KEY 设置正确。
- **数据文件**: 确认 `data/cases.csv` 和 `data/labels.csv` 文件存在且格式正确。
- **首次运行**: 首次运行时，脚本会生成 FAISS 索引，这可能需要一些时间。
- **资源消耗**: 处理大量数据时，可能会占用一定的 CPU、内存和网络带宽。
- **模型支持**: 百炼、Kimi 和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

AutoTagFlow 提供了一套完整、自动化、可扩展的解决方案，帮助您高效地为海量测试用例进行智能打标签。


---

### 6. `.env` (示例，你需要自己创建并填写 Key)

```env
# .env 文件内容
# 你的 Google Gemini API Key
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE

# 可选: 指定要使用的 Gemini 模型 (默认 gemini-2.5-pro)
# GEMINI_GEN_MODEL=gemini-2.0-pro
# GEMINI_GEN_MODEL=gemini-2.5-flash
操作步骤：
```

```
AutoTagFlow/
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── run_tagger.py
├── README.md
├── .env
└── data/
├── cases.csv
└── labels.csv

1. Dockerfile
# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GEMINI_API_KEY="" \
    GEMINI_GEN_MODEL="gemini-2.5-pro" \
    TZ=Asia/Shanghai

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    wget \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory in the container
WORKDIR /app

# Copy the Python script and data directory into the container
COPY run_tagger.py /app/run_tagger.py
COPY data /app/data

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install --no-cache-dir google-genai faiss-cpu pandas numpy tqdm tenacity openpyxl

# Default command to run the script
CMD ["python", "run_tagger.py"]
2. docker-compose.yml
version: "3.9"

services:
  # Service for full run (100K cases)
  autotaqflow-run:
    build: .
    container_name: autotaqflow-run
    environment:
      # API Key is injected via .env file or system environment variables
      GEMINI_API_KEY: "$"
      # Model can be overridden via .env or system env, defaults to gemini-2.5-pro
      GEMINI_GEN_MODEL: "${GEMINI_GEN_MODEL:-gemini-2.5-pro}"
    volumes:
      # Mount the data directory read-only
      - ./data:/app/data:ro
      # Mount the output directory for results and checkpoints
      - ./out:/app/out
    # Default command to run the script for full processing
    command: ["python", "run_tagger.py"]
    restart: unless-stopped # Restart policy for the container

  # Service for debug run (first 100 cases)
  autotaqflow-debug:
    build: .
    container_name: autotaqflow-debug
    environment:
      GEMINI_API_KEY: "$"
      GEMINI_GEN_MODEL: "${GEMINI_GEN_MODEL:-gemini-2.5-pro}"
      # Environment variable to signal debug mode within the script
      DEBUG_MODE: "true"
    volumes:
      - ./data:/app/data:ro
      # Use a separate output directory for debug to avoid overwriting full run results
      - ./out:/app/out_debug
    # Command to run the script in debug mode (passes --debug flag)
    command: ["python", "run_tagger.py", "--debug"]
    # No restart for debug runs, as they are typically user-initiated
    restart: "no"
3. Makefile
# Project Name and Setup
IMAGE_NAME=autotaqflow:latest
COMPOSE_FILE=docker-compose.yml
OUT_DIR=out
OUT_DEBUG_DIR=out_debug
SAMPLE_FILE_NAME=sample_for_review.csv

# Helper function to get the absolute path to the output directory
ABS_OUT_DIR := $(shell cd $(OUT_DIR) && pwd)

# -----------------------------
# Build the Docker image
# -----------------------------
build:
	@echo "🚀 Building Docker image $(IMAGE_NAME)..."
	docker compose -f $(COMPOSE_FILE) build

# -----------------------------
# Run the full process (100K cases)
# -----------------------------
run:
	@echo "🚀 Starting full AutoTagFlow run..."
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-run

# -----------------------------
# Run in debug mode (first 100 cases)
# -----------------------------
debug:
	@echo "🚀 Starting AutoTagFlow in debug mode..."
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-debug

# -----------------------------
# Process first N cases
# Usage: make limit N=500
# -----------------------------
limit:
	@if [ -z "$$N" ]; then \
		echo "❌ Usage: make limit N=<number_of_cases>"; \
	else \
		echo "🚀 Processing first $$N cases..."; \
		docker compose -f $(COMPOSE_FILE) run --rm autotaqflow-run python run_tagger.py --limit $$N; \
	fi

# -----------------------------
# View logs
# -----------------------------
logs:
	@echo "🔗 Following logs for autotaqflow-run..."
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-run

logs-debug:
	@echo "🔗 Following logs for autotaqflow-debug..."
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-debug

# -----------------------------
# Stop and remove containers and networks
# -----------------------------
clean:
	@echo "🧹 Cleaning up Docker containers and networks..."
	docker compose -f $(COMPOSE_FILE) down
	@echo "✅ Cleanup complete."

# -----------------------------
# Generate sample file for manual review from the latest full run results
# Note: This assumes the 'out' directory contains the results from a 'make run' or 'make limit' command.
# -----------------------------
review:
	@echo "⚡ Generating sample file for manual review ($(SAMPLE_FILE_NAME))..."
	@if [ ! -f "$(OUT_DIR)/tags.csv" ]; then \
		echo "❌ Error: $(OUT_DIR)/tags.csv not found. Please run the process first (e.g., 'make run' or 'make limit N=xxx')."; \
	else \
		docker run --rm \
		-v "$$(pwd)/$(OUT_DIR):/app/out" \
		python:3.11-slim \
		bash -c 'cd /app/out && python -c " \
import pandas as pd; \
import json; \
df = pd.read_csv(\'tags.csv\'); \
n_sample = min(50, len(df)); \
if n_sample > 0: \
    sample_df = df.sample(n=n_sample, random_state=42); \
    sample_df.to_csv(\'sample_for_review.csv\', index=False, encoding=\'utf-8-sig\'); \
    print(f\'✅ Sample file generated: $(OUT_DIR)/sample_for_review.csv ( cases)\'); \
else: \
    print(\'⚠️ No data found in tags.csv to generate samples.\'); \
"'; \
	fi
4. run_tagger.py (核心 Python 脚本)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoTagFlow - 测试用例自动打标签工具
该脚本集成了 Gemini Embedding, FAISS 向量检索, Gemini Pro LLM 打标,
批处理, 断点续跑, 自动抽样等功能, 用于大规模自动化用例打标签.
"""

import os
import argparse
import pandas as pd
import numpy as np
import asyncio
from tqdm.asyncio import tqdm
import faiss
import json
import random
import time
import math
import sys

# -----------------------------
# Google GenAI SDK & Utilities
# -----------------------------
try:
    from google import genai
    from google.genai import types
except ImportError:
    print("❌ [AutoTagFlow] 错误：未找到 google-genai 库。请先安装：pip install google-genai")
    sys.exit(1)

from tenacity import retry, stop_after_attempt, wait_exponential_jitter

# -----------------------------
# 配置项
# -----------------------------
# 默认参数
DEFAULT_BATCH_SIZE = 1000      # 每批处理条数
DEFAULT_TOPK_LABELS = 20       # 每条用例检索候选标签 Top-K
SAMPLE_SIZE = 50               # 每批抽样条数
EMBEDDING_SIZE = 768           # Gemini Embedding 输出维度，推荐 768
TOKEN_BUDGET = 12000           # LLM 输入 Token 预算 (保守值)
MAX_FINAL_LABELS = 5           # LLM 最终最多返回的标签数
MIN_CONFIDENCE = 0.45          # LLM 输出标签的最小置信度阈值

# 文件和目录配置
OUT_DIR = "out"
DATA_DIR = "data"
CASES_CSV = os.path.join(DATA_DIR, "cases.csv")
LABELS_CSV = os.path.join(DATA_DIR, "labels.csv")
FAISS_INDEX_PATH = os.path.join(OUT_DIR, "labels.faiss")
LABELS_META_PATH = os.path.join(OUT_DIR, "labels_meta.parquet")
CHECKPOINT_FILE = os.path.join(OUT_DIR, "checkpoint.jsonl")
TAGS_CSV = os.path.join(OUT_DIR, "tags.csv")
TAGS_XLSX = os.path.join(OUT_DIR, "tags.xlsx")
SAMPLE_CSV = os.path.join(OUT_DIR, "sample_for_review.csv")

# 模型配置
GEMINI_EMB_MODEL = "gemini-embedding-001"
GEMINI_GEN_MODEL = os.getenv("GEMINI_GEN_MODEL", "gemini-2.5-pro") # 默认 2.5 Pro，可配置

# -----------------------------
# 命令行参数解析
# -----------------------------
parser = argparse.ArgumentParser(description="AutoTagFlow - 用例自动打标签工具")
parser.add_argument("--debug", action="store_true", help="调试模式，只处理前100条")
parser.add_argument("--limit", type=int, default=None, help="限制处理前N条用例")
parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="每批处理条数")
parser.add_argument("--topk", type=int, default=DEFAULT_TOPK_LABELS, help="候选标签Top-K")
parser.add_argument("--max-labels", type=int, default=MAX_FINAL_LABELS, help="LLM 最终最多返回的标签数")
parser.add_argument("--min-conf", type=float, default=MIN_CONFIDENCE, help="LLM 输出标签的最小置信度阈值")
args = parser.parse_args()

# -----------------------------
# 初始化 Google GenAI 客户端
# -----------------------------
API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    print("❌ [AutoTagFlow] 错误：请先设置环境变量 GEMINI_API_KEY（或 GOOGLE_API_KEY）")
    sys.exit(1)
try:
    genai.configure(api_key=API_KEY)
    # 初始化 Gemini 模型客户端
    generation_model = genai.GenerativeModel(GEMINI_GEN_MODEL)
    embedding_model = genai.GenerativeModel(GEMINI_EMB_MODEL)
    print(f"🚀 [AutoTagFlow] Gemini 客户端初始化成功，模型：{GEMINI_GEN_MODEL}")
except Exception as e:
    print(f"❌ [AutoTagFlow] 错误：初始化 GenAI 客户端失败 - {e}")
    sys.exit(1)

# -----------------------------
# 结构化输出 schema (用于 LLM)
# -----------------------------
class TagResult(types.Schema.TypedDict):
    labels: List[str]
    scores: List[float]
TAG_SCHEMA = TagResult

# -----------------------------
# 工具函数
# -----------------------------
def load_labels() -> pd.DataFrame:
    """加载并预处理标签库，确保格式正确"""
    print(f"🚀 [AutoTagFlow] 加载标签库：{LABELS_CSV}")
    if not os.path.exists(LABELS_CSV):
        print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在。")
        sys.exit(1)
    try:
        df = pd.read_csv(LABELS_CSV)
        if 'label' not in df.columns:
            print(f"❌ [AutoTagFlow] 错误：标签库 {LABELS_CSV} 必须包含 'label' 列。")
            sys.exit(1)
        df['label_norm'] = df['label'].astype(str).str.strip().str.lower()
        df['label_with_desc'] = df['label_norm']
        if 'optional_desc' in df.columns and not df['optional_desc'].isnull().all():
            df['label_with_desc'] = df['label_norm'] + df['optional_desc'].fillna('').astype(str).apply(lambda x: f" - {x}" if x else "")
        
        df.drop_duplicates(subset=["label_norm"], inplace=True)
        df.reset_index(drop=True, inplace=True)
        print(f"✅ [AutoTagFlow] 加载完成：{len(df)} 个唯一标签。")
        return df
    except Exception as e:
        print(f"❌ [AutoTagFlow] 加载标签库时发生错误：{e}")
        sys.exit(1)

def embed_texts(texts: List[str]) -> np.ndarray:
    """为文本列表生成 Embeddings，支持批量处理"""
    print(f"🚀 [AutoTagFlow] 为 {len(texts)} 条文本生成 Embeddings...")
    embs = []
    batch_size_embed = 128 # Gemini Embedding API 的推荐 batch size
    for i in tqdm(range(0, len(texts), batch_size_embed), desc="  Embedding progress"):
        batch = texts[i:i+batch_size_embed]
        try:
            response = embedding_model.embed_content(
                content=batch,
                config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_SIZE),
            )
            for emb_obj in response.embeddings:
                embs.append(np.array(emb_obj.values, dtype="float32"))
        except Exception as e:
            print(f"⚠️ [AutoTagFlow] Embedding API 调用失败 (批次 {i//batch_size_embed+1})：{e}")
            embs.extend([np.full(EMBEDDING_SIZE, np.nan, dtype="float32")] * len(batch))
    print("✅ [AutoTagFlow] Embeddings 生成完成。")
    return np.vstack(embs)

def build_or_load_faiss(label_df: pd.DataFrame):
    """构建或加载 FAISS 索引"""
    if os.path.exists(FAISS_INDEX_PATH) and os.path.exists(LABELS_META_PATH):
        print(f"🚀 [AutoTagFlow] 加载现有 FAISS 索引...")
        try:
            index = faiss.read_index(FAISS_INDEX_PATH)
            meta_df = pd.read_parquet(LABELS_META_PATH)
            print(f"✅ [AutoTagFlow] 加载成功：索引 ({len(index.get_idx_table())} 个向量) 和元数据 ({len(meta_df)} 个标签)。")
            return index, meta_df
        except Exception as e:
            print(f"❌ [AutoTagFlow] 加载 FAISS 索引失败：{e}。将重新构建。")

    print("🚀 [AutoTagFlow] 为标签库生成向量并构建 FAISS 索引...")
    label_texts_for_embedding = label_df['label_with_desc'].tolist()
    label_embs = embed_texts(label_texts_for_embedding)

    if np.isnan(label_embs).any():
        print("⚠️ [AutoTagFlow] 警告：Embedding 生成过程中出现 NaN 值，FAISS 索引可能不稳定。")

    index = faiss.IndexHNSWFlat(EMBEDDING_SIZE, 32) 
    index.hnsw.efConstruction = 80 

    try:
        index.add(label_embs)
        faiss.write_index(index, FAISS_INDEX_PATH)
        label_df[['label_norm', 'label_with_desc']].to_parquet(LABELS_META_PATH, index=False)
        print(f"✅ [AutoTagFlow] FAISS 索引构建完成并保存到：")
        print(f"   索引文件: {FAISS_INDEX_PATH}")
        print(f"   元数据文件: {LABELS_META_PATH}")
        return index, label_df[['label_norm', 'label_with_desc']]
    except Exception as e:
        print(f"❌ [AutoTagFlow] FAISS 索引构建或保存失败：{e}")
        sys.exit(1)

def faiss_search(index, qvec: np.ndarray, topk: int) -> tuple[List[int], List[float]]:
    """在 FAISS 索引中搜索最相似的 K 个标签"""
    try:
        D, I = index.search(qvec.astype("float32"), topk)
        return I[0].tolist(), D[0].tolist()
    except Exception as e:
        print(f"❌ [AutoTagFlow] FAISS 搜索失败：{e}")
        return [], []

def count_tokens_safe(prompt_text: str) -> int:
    """安全地估算 Token 数量"""
    try:
        response = generation_model.count_tokens(prompt_text)
        return response.total_token_count
    except Exception as e:
        print(f"⚠️ [AutoTagFlow] 警告：无法精确计算 Token 数量 ({e})。使用近似估算。")
        return max(1, len(prompt_text) // 3)

def read_checkpoint_done_ids() -> set:
    """读取断点续跑的已完成用例 ID"""
    if not os.path.exists(CHECKPOINT_FILE):
        return set()
    done_ids = set()
    try:
        with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if 'case_id' in data:
                        done_ids.add(str(data['case_id']))
                except json.JSONDecodeError:
                    print(f"⚠️ [AutoTagFlow] 警告：检查点文件 {CHECKPOINT_FILE} 中存在无效 JSON 行，已忽略。")
                except Exception as e:
                    print(f"⚠️ [AutoTagFlow] 警告：读取检查点时出错 ({e})，此行可能被跳过。")
    except Exception as e:
        print(f"❌ [AutoTagFlow] 严重错误：无法读取检查点文件 {CHECKPOINT_FILE}：{e}")
    print(f"✅ [AutoTagFlow] 读取到 {len(done_ids)} 条已完成的用例 ID (来自 {CHECKPOINT_FILE})。")
    return done_ids

def append_checkpoint(case_id: str):
    """追加记录已完成的用例 ID 到检查点文件"""
    try:
        with open(CHECKPOINT_FILE, 'a', encoding='utf-8') as f:
            f.write(json.dumps({"case_id": str(case_id), "timestamp": int(time.time())}, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"❌ [AutoTagFlow] 严重错误：无法写入检查点文件 {CHECKPOINT_FILE}：{e}")

def build_labeling_prompt(case_text: str, candidates: List[str], max_labels: int, min_conf: float) -> str:
    """构建用于大模型打标签的 Prompt，严格要求 JSON 输出"""
    prompt = f"""你是资深测试分析专家。请从以下“候选标签列表”中为“用例”选择**最相关的1~{max_labels}个标签**，并为每个选中的标签提供0~1之间的小数置信度（两位小数）。

### 用例
{case_text.strip()}

### 候选标签列表（仅可从中选择）
{json.dumps(candidates, ensure_ascii=False, indent=2)}

### 规则
- **严格只能从候选列表里选择**；禁止输出列表中不存在的标签。
- **最多返回 {max_labels} 个标签**；如果相关性不足，可以返回更少的标签。
- **只保留置信度 ≥ {min_conf:.2f} 的标签**。
- **严格按照以下 JSON 格式输出**，键为：`labels`（字符串数组）、`scores`（数字数组），两个数组的长度必须严格一致。
- **不要输出任何解释、说明或多余文本**，直接输出 JSON 对象。

### 输出格式示例
``json
{{
  "labels": ["登录", "密码验证"],
  "scores": [0.95, 0.88]
}}
"""
return prompt

@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1, 4))
async def llm_label_once(prompt_text: str, max_labels: int, min_conf: float) -> Dict[str, Any]:
"""
调用 Gemini API 进行一次打标签，并强制结构化 JSON 输出。
"""
try:
response = await generation_model.generate_content_async(
prompt_text,
generation_config=types.GenerationConfig(
response_mime_type="application/json", # 强制 JSON 输出
temperature=0.1, # 较低的 temperature 确保输出稳定
),
)

    content = response.text
    if not content:
        print("⚠️ [AutoTagFlow] LLM 返回内容为空。")
        return {"labels": [], "scores": []}

    data = json.loads(content)

    labels = data.get("labels", [])
    scores = data.get("scores", [])

    final_labels = []
    final_scores = []
    for label, score in zip(labels, scores):
        try:
            score_float = float(score)
            if score_float >= min_conf and len(final_labels) < max_labels:
                final_labels.append(str(label))
                final_scores.append(round(score_float, 2))
        except (ValueError, TypeError):
            print(f"⚠️ [AutoTagFlow] LLM 输出的 score '{score}' 格式无效，已忽略。")
    
    return {"labels": final_labels, "scores": final_scores}

except json.JSONDecodeError:
    print(f"❌ [AutoTagFlow] LLM 返回的 JSON 解析失败。原始输出：\n---\n{content}\n---")
    return {"labels": [], "scores": []}
except Exception as e:
    print(f"❌ [AutoTagFlow] LLM 调用或处理失败：{e}")
    return {"labels": [], "scores": []}
async def process_single_case(row, semaphore, index, label_meta, topk):
"""
处理单个用例：Embedding + FAISS 检索 + Token 预算控制 + LLM 打标
"""
case_id = str(row.get("case_id"))
text = str(row.get("text", "")).strip()

if not case_id or not text:
    print(f"⚠️ [AutoTagFlow] 跳过无效用例：ID='{case_id}', Text='{text[:50]}...'")
    return None

try:
    vec = embed_texts([text]) 

    candidate_indices, distance_scores = faiss_search(index, vec, topk)
    
    candidates_with_scores = []
    if candidate_indices:
        for idx, dist in zip(candidate_indices, distance_scores):
            if idx < len(label_meta): 
                candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
    
    if not candidates_with_scores:
        print(f"⚠️ [AutoTagFlow] 用例 {case_id} 未找到候选标签。")
        return {"case_id": case_id, "text": text, "tags": "", "scores": "", "model": GEMINI_GEN_MODEL, "candidate_k": 0}

    current_topk = topk
    prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], args.max_labels, args.min_conf)
    token_count = count_tokens_safe(prompt_template_base)
    
    while token_count > TOKEN_BUDGET and current_topk > 10: 
        current_topk = max(10, int(current_topk * 0.75)) 
        candidate_indices, distance_scores = faiss_search(index, vec, current_topk)
        candidates_with_scores = []
        if candidate_indices:
            for idx, dist in zip(candidate_indices, distance_scores):
                if idx < len(label_meta):
                     candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
        
        prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], args.max_labels, args.min_conf)
        token_count = count_tokens_safe(prompt_template_base)

    async with semaphore: 
        llm_result = await llm_label_once(
            prompt_template_base, 
            max_labels=args.max_labels,
            min_conf=args.min_conf
        )
    
    tags_str = ";".join(llm_result.get("labels", []))
    scores_str = ";".join(map(str, llm_result.get("scores", [])))

    return {
        "case_id": case_id,
        "text": text,
        "tags": tags_str,
        "scores": scores_str,
        "model": GEMINI_GEN_MODEL,
        "candidate_k": current_topk 
    }

except Exception as e:
    print(f"❌ [AutoTagFlow] 处理用例 {case_id} 时发生意外错误：{e}")
    return None
async def main():
os.makedirs(OUT_DIR, exist_ok=True)
if not os.path.exists(DATA_DIR):
os.makedirs(DATA_DIR)

label_df = load_labels()
index, label_meta = build_or_load_faiss(label_df)

print(f"🚀 [AutoTagFlow] 加载用例数据：{CASES_CSV}")
if not os.path.exists(CASES_CSV):
    print(f"❌ [AutoTagFlow] 错误：用例文件 {CASES_CSV} 不存在，请创建。")
    sys.exit(1)

try:
    all_cases_df = pd.read_csv(CASES_CSV)
except Exception as e:
    print(f"❌ [AutoTagFlow] 读取 {CASES_CSV} 时发生错误：{e}")
    sys.exit(1)

df_to_process = all_cases_df
if args.limit:
    df_to_process = df_to_process.head(args.limit)
    print(f"⚠️ [AutoTagFlow] 限制处理模式：仅处理前 {args.limit} 条用例")
elif args.debug:
    df_to_process = df_to_process.head(100)
    print("⚠️ [AutoTagFlow] 调试模式：仅处理前100条用例")

if df_to_process.empty:
    print("✅ [AutoTagFlow] 无需处理的用例（可能文件为空或已全部处理）。")
    return

done_ids = read_checkpoint_done_ids()
df_to_process = df_to_process[~df_to_process["case_id"].astype(str).isin(done_ids)]

if df_to_process.empty:
    print("✅ [AutoTagFlow] 所有用例均已在检查点中标记为完成。")
    return

print(f"🚀 [AutoTagFlow] 发现 {len(df_to_process)} 条待处理用例。")

all_rows_to_process = df_to_process.to_dict('records')
batched_tasks = [
    all_rows_to_process[i:i+args.batch_size]
    for i in range(0, len(all_rows_to_process), args.batch_size)
]

all_processed_results = [] 
semaphore = asyncio.Semaphore(8) 

print(f"🚀 [AutoTagFlow] 开始分批处理（共 {len(batched_tasks)} 批，每批最多 {args.batch_size} 条）...")

for batch_index, current_batch in enumerate(batched_tasks):
    if not current_batch: continue 
    
    print(f"  >>> 正在处理批次 {batch_index + 1}/{len(batched_tasks)} ({len(current_batch)} 条)...")
    
    batch_results = []
    tasks = []

    for row in current_batch:
        task = asyncio.create_task(
            process_single_case(row, semaphore, index, label_meta, args.topk)
        )
        tasks.append(task)
    
    for f in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc=f"  [批次 {batch_index+1}]"):
        result = await f
        if result: 
            batch_results.append(result)
    
    all_processed_results.extend(batch_results)

    save_checkpoint([r for r in batch_results]) 
    save_sample(all_processed_results)
    
    print(f"  ✅ [AutoTagFlow] 批次 {batch_index + 1} 完成。")

print("\n🚀 [AutoTagFlow] 所有用例处理完毕，开始生成最终输出文件...")
save_tags(all_processed_results) 

print("✅ [AutoTagFlow] 打标流程完成！")
print(f"   结果文件已保存至：")
print(f"   - CSV: {TAGS_CSV}")
print(f"   - Excel: {TAGS_XLSX}")
print(f"   - 抽样文件: ")
print(f"   - 检查点文件: {CHECKPOINT_FILE}")
def save_checkpoint(rows):
"""将本次成功处理的行写入检查点文件"""
if not rows: return
try:
with open(CHECKPOINT_FILE, 'a', encoding='utf-8') as f:
for r in rows:
if r and 'case_id' in r:
f.write(json.dumps({"case_id": r['case_id'], "timestamp": int(time.time())}, ensure_ascii=False) + "\n")
except Exception as e:
print(f"❌ [AutoTagFlow] 严重错误：无法写入检查点文件 {CHECKPOINT_FILE}：{e}")

def save_tags(results):
"""保存所有打标结果到 CSV 和 Excel"""
if not results:
print("⚠️ [AutoTagFlow] 无结果可保存。")
return
try:
df = pd.DataFrame(results)
df.to_csv(TAGS_CSV, index=False, encoding='utf-8-sig')
df.to_excel(TAGS_XLSX, index=False)
print(f"✅ [AutoTagFlow] 最终结果已保存到 {TAGS_CSV} 和 {TAGS_XLSX}")
except Exception as e:
print(f"❌ [AutoTagFlow] 保存最终结果时发生错误：{e}")

def save_sample(results):
"""根据当前所有处理过的结果，生成抽样文件"""
if not results: return
try:
df = pd.DataFrame(results)
n_sample = min(SAMPLE_SIZE, len(df))
if n_sample > 0:
sample_df = df.sample(n=n_sample, random_state=42)
sample_df.to_csv(SAMPLE_CSV, index=False, encoding='utf-8-sig')
print(f" ✅ [AutoTagFlow] 已生成/更新抽样文件： ( 条)")
except Exception as e:
print(f"❌ [AutoTagFlow] 保存抽样文件时发生错误：{e}")

if name == "main":
if not os.path.exists(CASES_CSV):
print(f"❌ [AutoTagFlow] 错误：用例文件 {CASES_CSV} 不存在，请创建。")
sys.exit(1)
if not os.path.exists(LABELS_CSV):
print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在，请创建。")
sys.exit(1)

asyncio.run(main())

---

### 5. `README.md`

```
# AutoTagFlow

**AutoTagFlow** 是一个基于大模型的 **测试用例自动打标签工具**，支持大规模用例（10万条）处理，同时提供批次调试和自动抽样功能，便于人工审核标签质量。

---

## 📂 项目结构

```
AutoTagFlow/
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── run_tagger.py
├── README.md
├── .env                 # 环境变量 (API密钥等)
└── data/
    ├── cases.csv        # 待打标签用例 (列: case_id, text)
    └── labels.csv       # 标签库 (列: label, optional_desc(可选))
└── out/                 # 输出目录 (自动创建)
    ├── tags.csv         # 打标结果
    ├── tags.xlsx        # Excel 版本
    ├── sample_for_review.csv  # 自动抽样用于人工审查
    ├── checkpoint.jsonl       # 断点恢复文件
    ├── labels.faiss          # FAISS 索引文件 (首次运行生成)
    └── labels_meta.parquet   # 标签元数据文件 (首次运行生成)
```

---

## ⚡ 功能概览

1. **自动打标签**：使用多种大语言模型对测试用例进行多标签标注。
2. **向量召回**：利用模型生成的向量和 FAISS 索引，快速召回候选标签。
3. **LLM 精排**：通过大语言模型 API，对候选标签进行精细化语义判断，输出最相关的标签。
4. **Token 预算控制**：智能调整候选标签数量，确保 LLM 输入不超上下文限制。
5. **批次处理**：支持按批次（batch）处理大规模数据，防止内存或 token 超限。
6. **断点恢复**：生成 `checkpoint.jsonl`，支持中断后从上次进度继续处理。
7. **自动抽样**：每批处理完成后自动生成 `sample_for_review.csv`，便于人工检查标签质量。
8. **调试模式**：可只处理前 100 条用例，快速验证流程。
9. **限制处理条数**：通过命令行参数处理前 N 条。
10. **多模型支持**：支持 Google Gemini、百炼、Kimi、OpenGPT 等多种大语言模型。
11. **Docker & Makefile 一键运行**：无需本地环境配置，直接通过命令启动。

---

## 🔑 环境配置

### 1. `.env` 文件

在项目根目录（与 `Dockerfile`, `Makefile` 同级）创建一个名为 `.env` 的文件，并添加你的模型 API Key：

``env
# .env 文件内容

# Google Gemini API Key (默认使用)
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
# 可选: 指定要使用的 Gemini 模型 (默认 gemini-2.5-pro)
# GEMINI_GEN_MODEL=gemini-2.0-pro

# 百炼 API Key (如需使用百炼模型)
BAICHUAN_API_KEY=YOUR_BAICHUAN_API_KEY_HERE

# Kimi API Key (如需使用 Kimi 模型)
KIMI_API_KEY=YOUR_KIMI_API_KEY_HERE

# OpenGPT API Key (如需使用 OpenGPT 模型)
OPENGPT_API_KEY=YOUR_OPENGPT_API_KEY_HERE
```

### 2. data 目录

在项目根目录创建 data 文件夹，并放入以下文件：

**cases.csv**: 包含待打标签的测试用例。至少需要 case_id 和 text 两列。

```csv
case_id,text
1,用户登录失败后重试三次
2,输入错误验证码提示
3,系统无响应，用户无法进行任何操作
...
```

**labels.csv**: 包含标签库。至少需要 label 列，可选 optional_desc 列。

```csv
label,optional_desc
登录,用户进行登录操作
密码验证,用户输入密码时的校验
验证码,用于身份验证的动态码
系统异常,系统出现非预期行为
...
```

---

## 🚀 使用指南

### 1. 构建 Docker 镜像

```bash
make build
```

### 2. 运行打标任务

**全量运行 (10 万条用例)**：

```bash
make run
```

> 注意: 全量运行可能需要较长时间，建议在后台运行或使用 `make logs` 监控。

**调试模式 (只处理前 100 条)**：

```bash
make debug
```

**处理指定数量的用例 (例如前 500 条)**：

```bash
make limit N=500
```

> 将 500 替换为你需要的数量

### 3. 使用不同模型

默认使用 Google Gemini 模型，如需使用其他模型，可通过命令行参数指定：

```bash
# 使用百炼模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type baichuan

# 使用 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi

# 使用 OpenGPT 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type opengpt

# 指定具体模型名称
docker compose run --rm autotaqflow-run python run_tagger.py --model-type gemini --model-name gemini-2.0-pro
```

### 4. 查看日志

**查看全量运行日志**：

```bash
make logs
```

**查看调试模式日志**：

```bash
make logs-debug
```

### 5. 手动生成/更新抽样文件

在任何数据处理任务完成后，都可以手动运行此命令来生成或更新 `out/sample_for_review.csv`（最多 50 条）。

```bash
make review
```

### 6. 停止和清理 Docker 容器

```bash
make clean
```

---

## 📊 输出文件说明

- `out/tags.csv`: 包含所有处理过的用例的打标结果。
- `out/tags.xlsx`: tags.csv 的 Excel 版本，方便直接查看。
- `out/sample_for_review.csv`: 自动抽样生成的用例样本，用于人工评估打标质量。
- `out/checkpoint.jsonl`: 记录已处理的用例 ID，支持中断后恢复。
- `out/labels.faiss` & `out/labels_meta.parquet`: FAISS 索引和标签元数据，仅在首次构建时生成。

---

## 💡 自动抽样机制

每完成一个批次的处理，脚本会自动从所有已成功处理的用例中随机抽取 SAMPLE_SIZE 条（默认 50 条），并覆盖更新 `out/sample_for_review.csv`。

这意味着你可以在任务运行时随时查看最新的抽样结果。

`make review` 命令可用于在任务完成后手动重新生成抽样文件。

---

## 🔐 安全说明

项目通过 `.gitignore` 文件确保敏感信息不会被意外提交到代码仓库：

- `.env` 文件已被添加到 `.gitignore` 中，包含 API 密钥等敏感信息
- `out/` 目录中的输出文件不包含敏感信息，但可能包含业务相关数据，请根据实际需求处理

为确保安全：
1. 请勿手动将 `.env` 文件添加到 Git 跟踪中
2. 在共享代码仓库时，需单独告知协作者如何配置 `.env` 文件
3. 生产环境中应使用更安全的密钥管理方案

---

## 🤖 多模型支持

AutoTagFlow 现已支持多种大语言模型：

| 模型类型 | 参数值 | 默认模型 | API密钥环境变量 |
|---------|--------|---------|---------------|
| Google Gemini | `gemini` | `gemini-2.5-pro` | `GEMINI_API_KEY` |
| 百炼 | `baichuan` | `baichuan-default` | `BAICHUAN_API_KEY` |
| Kimi | `kimi` | `kimi-default` | `KIMI_API_KEY` |
| OpenGPT | `opengpt` | `opengpt-default` | `OPENGPT_API_KEY` |

> ⚠️ 注意：百炼、Kimi 和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

### 模型切换示例

```
# 使用默认的 Gemini 模型
make run

# 使用 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi

# 使用指定的 Gemini 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type gemini --model-name gemini-2.0-pro
```

---

## ⚙️ run_tagger.py 参数说明

- `--debug`: 启用调试模式，只处理前 100 条用例。
- `--limit N`: 限制处理前 N 条用例（优先级高于 --debug）。
- `--batch-size N`: 设置每批处理的用例数量（默认 1000）。
- `--topk K`: 设置 FAISS 检索的候选标签数量（默认 20）。
- `--max-labels N`: 设置 LLM 最终最多返回的标签数量（默认 5）。
- `--min-conf FLOAT`: 设置 LLM 输出标签的最小置信度阈值（默认 0.45）。
- `--model-type TYPE`: 设置使用的模型类型（gemini, baichuan, kimi, opengpt）。
- `--model-name NAME`: 设置具体的模型名称。

### 示例:

```
# 运行前 500 条，每批处理 200 条，LLM 最多返回 3 个标签，置信度至少 0.6
make limit N=500

# 使用 Kimi 模型处理前 1000 条
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi --limit 1000
```

> 注意: 若要自定义 batch-size, topk 等参数，可直接修改 Makefile 的 command 部分，或使用 docker compose run 命令传递参数，例如:
> 
> ```bash
> docker compose run --rm autotaqflow-run python run_tagger.py --limit 500 --batch-size 200 --max-labels 3 --min-conf 0.6 --model-type kimi
> ```

---

## ⚠️ 注意事项

- **API Key**: 确保 .env 文件中对应模型的 API_KEY 设置正确。
- **数据文件**: 确认 `data/cases.csv` 和 `data/labels.csv` 文件存在且格式正确。
- **首次运行**: 首次运行时，脚本会生成 FAISS 索引，这可能需要一些时间。
- **资源消耗**: 处理大量数据时，可能会占用一定的 CPU、内存和网络带宽。
- **模型支持**: 百炼、Kimi 和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

AutoTagFlow 提供了一套完整、自动化、可扩展的解决方案，帮助您高效地为海量测试用例进行智能打标签。
```

```
AutoTagFlow/
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── run_tagger.py
├── README.md
├── .env
└── data/
├── cases.csv
└── labels.csv

1. Dockerfile
# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GEMINI_API_KEY="" \
    GEMINI_GEN_MODEL="gemini-2.5-pro" \
    TZ=Asia/Shanghai

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    wget \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory in the container
WORKDIR /app

# Copy the Python script and data directory into the container
COPY run_tagger.py /app/run_tagger.py
COPY data /app/data

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install --no-cache-dir google-genai faiss-cpu pandas numpy tqdm tenacity openpyxl

# Default command to run the script
CMD ["python", "run_tagger.py"]
2. docker-compose.yml
version: "3.9"

services:
  # Service for full run (100K cases)
  autotaqflow-run:
    build: .
    container_name: autotaqflow-run
    environment:
      # API Key is injected via .env file or system environment variables
      GEMINI_API_KEY: "$"
      # Model can be overridden via .env or system env, defaults to gemini-2.5-pro
      GEMINI_GEN_MODEL: "${GEMINI_GEN_MODEL:-gemini-2.5-pro}"
    volumes:
      # Mount the data directory read-only
      - ./data:/app/data:ro
      # Mount the output directory for results and checkpoints
      - ./out:/app/out
    # Default command to run the script for full processing
    command: ["python", "run_tagger.py"]
    restart: unless-stopped # Restart policy for the container

  # Service for debug run (first 100 cases)
  autotaqflow-debug:
    build: .
    container_name: autotaqflow-debug
    environment:
      GEMINI_API_KEY: "$"
      GEMINI_GEN_MODEL: "${GEMINI_GEN_MODEL:-gemini-2.5-pro}"
      # Environment variable to signal debug mode within the script
      DEBUG_MODE: "true"
    volumes:
      - ./data:/app/data:ro
      # Use a separate output directory for debug to avoid overwriting full run results
      - ./out:/app/out_debug
    # Command to run the script in debug mode (passes --debug flag)
    command: ["python", "run_tagger.py", "--debug"]
    # No restart for debug runs, as they are typically user-initiated
    restart: "no"
3. Makefile
# Project Name and Setup
IMAGE_NAME=autotaqflow:latest
COMPOSE_FILE=docker-compose.yml
OUT_DIR=out
OUT_DEBUG_DIR=out_debug
SAMPLE_FILE_NAME=sample_for_review.csv

# Helper function to get the absolute path to the output directory
ABS_OUT_DIR := $(shell cd $(OUT_DIR) && pwd)

# -----------------------------
# Build the Docker image
# -----------------------------
build:
	@echo "🚀 Building Docker image $(IMAGE_NAME)..."
	docker compose -f $(COMPOSE_FILE) build

# -----------------------------
# Run the full process (100K cases)
# -----------------------------
run:
	@echo "🚀 Starting full AutoTagFlow run..."
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-run

# -----------------------------
# Run in debug mode (first 100 cases)
# -----------------------------
debug:
	@echo "🚀 Starting AutoTagFlow in debug mode..."
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-debug

# -----------------------------
# Process first N cases
# Usage: make limit N=500
# -----------------------------
limit:
	@if [ -z "$$N" ]; then \
		echo "❌ Usage: make limit N=<number_of_cases>"; \
	else \
		echo "🚀 Processing first $$N cases..."; \
		docker compose -f $(COMPOSE_FILE) run --rm autotaqflow-run python run_tagger.py --limit $$N; \
	fi

# -----------------------------
# View logs
# -----------------------------
logs:
	@echo "🔗 Following logs for autotaqflow-run..."
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-run

logs-debug:
	@echo "🔗 Following logs for autotaqflow-debug..."
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-debug

# -----------------------------
# Stop and remove containers and networks
# -----------------------------
clean:
	@echo "🧹 Cleaning up Docker containers and networks..."
	docker compose -f $(COMPOSE_FILE) down
	@echo "✅ Cleanup complete."

# -----------------------------
# Generate sample file for manual review from the latest full run results
# Note: This assumes the 'out' directory contains the results from a 'make run' or 'make limit' command.
# -----------------------------
review:
	@echo "⚡ Generating sample file for manual review ($(SAMPLE_FILE_NAME))..."
	@if [ ! -f "$(OUT_DIR)/tags.csv" ]; then \
		echo "❌ Error: $(OUT_DIR)/tags.csv not found. Please run the process first (e.g., 'make run' or 'make limit N=xxx')."; \
	else \
		docker run --rm \
		-v "$$(pwd)/$(OUT_DIR):/app/out" \
		python:3.11-slim \
		bash -c 'cd /app/out && python -c " \
import pandas as pd; \
import json; \
df = pd.read_csv(\'tags.csv\'); \
n_sample = min(50, len(df)); \
if n_sample > 0: \
    sample_df = df.sample(n=n_sample, random_state=42); \
    sample_df.to_csv(\'sample_for_review.csv\', index=False, encoding=\'utf-8-sig\'); \
    print(f\'✅ Sample file generated: $(OUT_DIR)/sample_for_review.csv ( cases)\'); \
else: \
    print(\'⚠️ No data found in tags.csv to generate samples.\'); \
"'; \
	fi
4. run_tagger.py (核心 Python 脚本)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoTagFlow - 测试用例自动打标签工具
该脚本集成了 Gemini Embedding, FAISS 向量检索, Gemini Pro LLM 打标,
批处理, 断点续跑, 自动抽样等功能, 用于大规模自动化用例打标签.
"""

import os
import argparse
import pandas as pd
import numpy as np
import asyncio
from tqdm.asyncio import tqdm
import faiss
import json
import random
import time
import math
import sys

# -----------------------------
# Google GenAI SDK & Utilities
# -----------------------------
try:
    from google import genai
    from google.genai import types
except ImportError:
    print("❌ [AutoTagFlow] 错误：未找到 google-genai 库。请先安装：pip install google-genai")
    sys.exit(1)

from tenacity import retry, stop_after_attempt, wait_exponential_jitter

# -----------------------------
# 配置项
# -----------------------------
# 默认参数
DEFAULT_BATCH_SIZE = 1000      # 每批处理条数
DEFAULT_TOPK_LABELS = 20       # 每条用例检索候选标签 Top-K
SAMPLE_SIZE = 50               # 每批抽样条数
EMBEDDING_SIZE = 768           # Gemini Embedding 输出维度，推荐 768
TOKEN_BUDGET = 12000           # LLM 输入 Token 预算 (保守值)
MAX_FINAL_LABELS = 5           # LLM 最终最多返回的标签数
MIN_CONFIDENCE = 0.45          # LLM 输出标签的最小置信度阈值

# 文件和目录配置
OUT_DIR = "out"
DATA_DIR = "data"
CASES_CSV = os.path.join(DATA_DIR, "cases.csv")
LABELS_CSV = os.path.join(DATA_DIR, "labels.csv")
FAISS_INDEX_PATH = os.path.join(OUT_DIR, "labels.faiss")
LABELS_META_PATH = os.path.join(OUT_DIR, "labels_meta.parquet")
CHECKPOINT_FILE = os.path.join(OUT_DIR, "checkpoint.jsonl")
TAGS_CSV = os.path.join(OUT_DIR, "tags.csv")
TAGS_XLSX = os.path.join(OUT_DIR, "tags.xlsx")
SAMPLE_CSV = os.path.join(OUT_DIR, "sample_for_review.csv")

# 模型配置
GEMINI_EMB_MODEL = "gemini-embedding-001"
GEMINI_GEN_MODEL = os.getenv("GEMINI_GEN_MODEL", "gemini-2.5-pro") # 默认 2.5 Pro，可配置

# -----------------------------
# 命令行参数解析
# -----------------------------
parser = argparse.ArgumentParser(description="AutoTagFlow - 用例自动打标签工具")
parser.add_argument("--debug", action="store_true", help="调试模式，只处理前100条")
parser.add_argument("--limit", type=int, default=None, help="限制处理前N条用例")
parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="每批处理条数")
parser.add_argument("--topk", type=int, default=DEFAULT_TOPK_LABELS, help="候选标签Top-K")
parser.add_argument("--max-labels", type=int, default=MAX_FINAL_LABELS, help="LLM 最终最多返回的标签数")
parser.add_argument("--min-conf", type=float, default=MIN_CONFIDENCE, help="LLM 输出标签的最小置信度阈值")
args = parser.parse_args()

# -----------------------------
# 初始化 Google GenAI 客户端
# -----------------------------
API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    print("❌ [AutoTagFlow] 错误：请先设置环境变量 GEMINI_API_KEY（或 GOOGLE_API_KEY）")
    sys.exit(1)
try:
    genai.configure(api_key=API_KEY)
    # 初始化 Gemini 模型客户端
    generation_model = genai.GenerativeModel(GEMINI_GEN_MODEL)
    embedding_model = genai.GenerativeModel(GEMINI_EMB_MODEL)
    print(f"🚀 [AutoTagFlow] Gemini 客户端初始化成功，模型：{GEMINI_GEN_MODEL}")
except Exception as e:
    print(f"❌ [AutoTagFlow] 错误：初始化 GenAI 客户端失败 - {e}")
    sys.exit(1)

# -----------------------------
# 结构化输出 schema (用于 LLM)
# -----------------------------
class TagResult(types.Schema.TypedDict):
    labels: List[str]
    scores: List[float]
TAG_SCHEMA = TagResult

# -----------------------------
# 工具函数
# -----------------------------
def load_labels() -> pd.DataFrame:
    """加载并预处理标签库，确保格式正确"""
    print(f"🚀 [AutoTagFlow] 加载标签库：{LABELS_CSV}")
    if not os.path.exists(LABELS_CSV):
        print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在。")
        sys.exit(1)
    try:
        df = pd.read_csv(LABELS_CSV)
        if 'label' not in df.columns:
            print(f"❌ [AutoTagFlow] 错误：标签库 {LABELS_CSV} 必须包含 'label' 列。")
            sys.exit(1)
        df['label_norm'] = df['label'].astype(str).str.strip().str.lower()
        df['label_with_desc'] = df['label_norm']
        if 'optional_desc' in df.columns and not df['optional_desc'].isnull().all():
            df['label_with_desc'] = df['label_norm'] + df['optional_desc'].fillna('').astype(str).apply(lambda x: f" - {x}" if x else "")
        
        df.drop_duplicates(subset=["label_norm"], inplace=True)
        df.reset_index(drop=True, inplace=True)
        print(f"✅ [AutoTagFlow] 加载完成：{len(df)} 个唯一标签。")
        return df
    except Exception as e:
        print(f"❌ [AutoTagFlow] 加载标签库时发生错误：{e}")
        sys.exit(1)

def embed_texts(texts: List[str]) -> np.ndarray:
    """为文本列表生成 Embeddings，支持批量处理"""
    print(f"🚀 [AutoTagFlow] 为 {len(texts)} 条文本生成 Embeddings...")
    embs = []
    batch_size_embed = 128 # Gemini Embedding API 的推荐 batch size
    for i in tqdm(range(0, len(texts), batch_size_embed), desc="  Embedding progress"):
        batch = texts[i:i+batch_size_embed]
        try:
            response = embedding_model.embed_content(
                content=batch,
                config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_SIZE),
            )
            for emb_obj in response.embeddings:
                embs.append(np.array(emb_obj.values, dtype="float32"))
        except Exception as e:
            print(f"⚠️ [AutoTagFlow] Embedding API 调用失败 (批次 {i//batch_size_embed+1})：{e}")
            embs.extend([np.full(EMBEDDING_SIZE, np.nan, dtype="float32")] * len(batch))
    print("✅ [AutoTagFlow] Embeddings 生成完成。")
    return np.vstack(embs)

def build_or_load_faiss(label_df: pd.DataFrame):
    """构建或加载 FAISS 索引"""
    if os.path.exists(FAISS_INDEX_PATH) and os.path.exists(LABELS_META_PATH):
        print(f"🚀 [AutoTagFlow] 加载现有 FAISS 索引...")
        try:
            index = faiss.read_index(FAISS_INDEX_PATH)
            meta_df = pd.read_parquet(LABELS_META_PATH)
            print(f"✅ [AutoTagFlow] 加载成功：索引 ({len(index.get_idx_table())} 个向量) 和元数据 ({len(meta_df)} 个标签)。")
            return index, meta_df
        except Exception as e:
            print(f"❌ [AutoTagFlow] 加载 FAISS 索引失败：{e}。将重新构建。")

    print("🚀 [AutoTagFlow] 为标签库生成向量并构建 FAISS 索引...")
    label_texts_for_embedding = label_df['label_with_desc'].tolist()
    label_embs = embed_texts(label_texts_for_embedding)

    if np.isnan(label_embs).any():
        print("⚠️ [AutoTagFlow] 警告：Embedding 生成过程中出现 NaN 值，FAISS 索引可能不稳定。")

    index = faiss.IndexHNSWFlat(EMBEDDING_SIZE, 32) 
    index.hnsw.efConstruction = 80 

    try:
        index.add(label_embs)
        faiss.write_index(index, FAISS_INDEX_PATH)
        label_df[['label_norm', 'label_with_desc']].to_parquet(LABELS_META_PATH, index=False)
        print(f"✅ [AutoTagFlow] FAISS 索引构建完成并保存到：")
        print(f"   索引文件: {FAISS_INDEX_PATH}")
        print(f"   元数据文件: {LABELS_META_PATH}")
        return index, label_df[['label_norm', 'label_with_desc']]
    except Exception as e:
        print(f"❌ [AutoTagFlow] FAISS 索引构建或保存失败：{e}")
        sys.exit(1)

def faiss_search(index, qvec: np.ndarray, topk: int) -> tuple[List[int], List[float]]:
    """在 FAISS 索引中搜索最相似的 K 个标签"""
    try:
        D, I = index.search(qvec.astype("float32"), topk)
        return I[0].tolist(), D[0].tolist()
    except Exception as e:
        print(f"❌ [AutoTagFlow] FAISS 搜索失败：{e}")
        return [], []

def count_tokens_safe(prompt_text: str) -> int:
    """安全地估算 Token 数量"""
    try:
        response = generation_model.count_tokens(prompt_text)
        return response.total_token_count
    except Exception as e:
        print(f"⚠️ [AutoTagFlow] 警告：无法精确计算 Token 数量 ({e})。使用近似估算。")
        return max(1, len(prompt_text) // 3)

def read_checkpoint_done_ids() -> set:
    """读取断点续跑的已完成用例 ID"""
    if not os.path.exists(CHECKPOINT_FILE):
        return set()
    done_ids = set()
    try:
        with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if 'case_id' in data:
                        done_ids.add(str(data['case_id']))
                except json.JSONDecodeError:
                    print(f"⚠️ [AutoTagFlow] 警告：检查点文件 {CHECKPOINT_FILE} 中存在无效 JSON 行，已忽略。")
                except Exception as e:
                    print(f"⚠️ [AutoTagFlow] 警告：读取检查点时出错 ({e})，此行可能被跳过。")
    except Exception as e:
        print(f"❌ [AutoTagFlow] 严重错误：无法读取检查点文件 {CHECKPOINT_FILE}：{e}")
    print(f"✅ [AutoTagFlow] 读取到 {len(done_ids)} 条已完成的用例 ID (来自 {CHECKPOINT_FILE})。")
    return done_ids

def append_checkpoint(case_id: str):
    """追加记录已完成的用例 ID 到检查点文件"""
    try:
        with open(CHECKPOINT_FILE, 'a', encoding='utf-8') as f:
            f.write(json.dumps({"case_id": str(case_id), "timestamp": int(time.time())}, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"❌ [AutoTagFlow] 严重错误：无法写入检查点文件 {CHECKPOINT_FILE}：{e}")

def build_labeling_prompt(case_text: str, candidates: List[str], max_labels: int, min_conf: float) -> str:
    """构建用于大模型打标签的 Prompt，严格要求 JSON 输出"""
    prompt = f"""你是资深测试分析专家。请从以下“候选标签列表”中为“用例”选择**最相关的1~{max_labels}个标签**，并为每个选中的标签提供0~1之间的小数置信度（两位小数）。

### 用例
{case_text.strip()}

### 候选标签列表（仅可从中选择）
{json.dumps(candidates, ensure_ascii=False, indent=2)}

### 规则
- **严格只能从候选列表里选择**；禁止输出列表中不存在的标签。
- **最多返回 {max_labels} 个标签**；如果相关性不足，可以返回更少的标签。
- **只保留置信度 ≥ {min_conf:.2f} 的标签**。
- **严格按照以下 JSON 格式输出**，键为：`labels`（字符串数组）、`scores`（数字数组），两个数组的长度必须严格一致。
- **不要输出任何解释、说明或多余文本**，直接输出 JSON 对象。

### 输出格式示例
``json
{{
  "labels": ["登录", "密码验证"],
  "scores": [0.95, 0.88]
}}
"""
return prompt

@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1, 4))
async def llm_label_once(prompt_text: str, max_labels: int, min_conf: float) -> Dict[str, Any]:
"""
调用 Gemini API 进行一次打标签，并强制结构化 JSON 输出。
"""
try:
response = await generation_model.generate_content_async(
prompt_text,
generation_config=types.GenerationConfig(
response_mime_type="application/json", # 强制 JSON 输出
temperature=0.1, # 较低的 temperature 确保输出稳定
),
)

    content = response.text
    if not content:
        print("⚠️ [AutoTagFlow] LLM 返回内容为空。")
        return {"labels": [], "scores": []}

    data = json.loads(content)

    labels = data.get("labels", [])
    scores = data.get("scores", [])

    final_labels = []
    final_scores = []
    for label, score in zip(labels, scores):
        try:
            score_float = float(score)
            if score_float >= min_conf and len(final_labels) < max_labels:
                final_labels.append(str(label))
                final_scores.append(round(score_float, 2))
        except (ValueError, TypeError):
            print(f"⚠️ [AutoTagFlow] LLM 输出的 score '{score}' 格式无效，已忽略。")
    
    return {"labels": final_labels, "scores": final_scores}

except json.JSONDecodeError:
    print(f"❌ [AutoTagFlow] LLM 返回的 JSON 解析失败。原始输出：\n---\n{content}\n---")
    return {"labels": [], "scores": []}
except Exception as e:
    print(f"❌ [AutoTagFlow] LLM 调用或处理失败：{e}")
    return {"labels": [], "scores": []}
async def process_single_case(row, semaphore, index, label_meta, topk):
"""
处理单个用例：Embedding + FAISS 检索 + Token 预算控制 + LLM 打标
"""
case_id = str(row.get("case_id"))
text = str(row.get("text", "")).strip()

if not case_id or not text:
    print(f"⚠️ [AutoTagFlow] 跳过无效用例：ID='{case_id}', Text='{text[:50]}...'")
    return None

try:
    vec = embed_texts([text]) 

    candidate_indices, distance_scores = faiss_search(index, vec, topk)
    
    candidates_with_scores = []
    if candidate_indices:
        for idx, dist in zip(candidate_indices, distance_scores):
            if idx < len(label_meta): 
                candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
    
    if not candidates_with_scores:
        print(f"⚠️ [AutoTagFlow] 用例 {case_id} 未找到候选标签。")
        return {"case_id": case_id, "text": text, "tags": "", "scores": "", "model": GEMINI_GEN_MODEL, "candidate_k": 0}

    current_topk = topk
    prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], args.max_labels, args.min_conf)
    token_count = count_tokens_safe(prompt_template_base)
    
    while token_count > TOKEN_BUDGET and current_topk > 10: 
        current_topk = max(10, int(current_topk * 0.75)) 
        candidate_indices, distance_scores = faiss_search(index, vec, current_topk)
        candidates_with_scores = []
        if candidate_indices:
            for idx, dist in zip(candidate_indices, distance_scores):
                if idx < len(label_meta):
                     candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
        
        prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], args.max_labels, args.min_conf)
        token_count = count_tokens_safe(prompt_template_base)

    async with semaphore: 
        llm_result = await llm_label_once(
            prompt_template_base, 
            max_labels=args.max_labels,
            min_conf=args.min_conf
        )
    
    tags_str = ";".join(llm_result.get("labels", []))
    scores_str = ";".join(map(str, llm_result.get("scores", [])))

    return {
        "case_id": case_id,
        "text": text,
        "tags": tags_str,
        "scores": scores_str,
        "model": GEMINI_GEN_MODEL,
        "candidate_k": current_topk 
    }

except Exception as e:
    print(f"❌ [AutoTagFlow] 处理用例 {case_id} 时发生意外错误：{e}")
    return None
async def main():
os.makedirs(OUT_DIR, exist_ok=True)
if not os.path.exists(DATA_DIR):
os.makedirs(DATA_DIR)

label_df = load_labels()
index, label_meta = build_or_load_faiss(label_df)

print(f"🚀 [AutoTagFlow] 加载用例数据：{CASES_CSV}")
if not os.path.exists(CASES_CSV):
    print(f"❌ [AutoTagFlow] 错误：用例文件 {CASES_CSV} 不存在，请创建。")
    sys.exit(1)

try:
    all_cases_df = pd.read_csv(CASES_CSV)
except Exception as e:
    print(f"❌ [AutoTagFlow] 读取 {CASES_CSV} 时发生错误：{e}")
    sys.exit(1)

df_to_process = all_cases_df
if args.limit:
    df_to_process = df_to_process.head(args.limit)
    print(f"⚠️ [AutoTagFlow] 限制处理模式：仅处理前 {args.limit} 条用例")
elif args.debug:
    df_to_process = df_to_process.head(100)
    print("⚠️ [AutoTagFlow] 调试模式：仅处理前100条用例")

if df_to_process.empty:
    print("✅ [AutoTagFlow] 无需处理的用例（可能文件为空或已全部处理）。")
    return

done_ids = read_checkpoint_done_ids()
df_to_process = df_to_process[~df_to_process["case_id"].astype(str).isin(done_ids)]

if df_to_process.empty:
    print("✅ [AutoTagFlow] 所有用例均已在检查点中标记为完成。")
    return

print(f"🚀 [AutoTagFlow] 发现 {len(df_to_process)} 条待处理用例。")

all_rows_to_process = df_to_process.to_dict('records')
batched_tasks = [
    all_rows_to_process[i:i+args.batch_size]
    for i in range(0, len(all_rows_to_process), args.batch_size)
]

all_processed_results = [] 
semaphore = asyncio.Semaphore(8) 

print(f"🚀 [AutoTagFlow] 开始分批处理（共 {len(batched_tasks)} 批，每批最多 {args.batch_size} 条）...")

for batch_index, current_batch in enumerate(batched_tasks):
    if not current_batch: continue 
    
    print(f"  >>> 正在处理批次 {batch_index + 1}/{len(batched_tasks)} ({len(current_batch)} 条)...")
    
    batch_results = []
    tasks = []

    for row in current_batch:
        task = asyncio.create_task(
            process_single_case(row, semaphore, index, label_meta, args.topk)
        )
        tasks.append(task)
    
    for f in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc=f"  [批次 {batch_index+1}]"):
        result = await f
        if result: 
            batch_results.append(result)
    
    all_processed_results.extend(batch_results)

    save_checkpoint([r for r in batch_results]) 
    save_sample(all_processed_results)
    
    print(f"  ✅ [AutoTagFlow] 批次 {batch_index + 1} 完成。")

print("\n🚀 [AutoTagFlow] 所有用例处理完毕，开始生成最终输出文件...")
save_tags(all_processed_results) 

print("✅ [AutoTagFlow] 打标流程完成！")
print(f"   结果文件已保存至：")
print(f"   - CSV: {TAGS_CSV}")
print(f"   - Excel: {TAGS_XLSX}")
print(f"   - 抽样文件: ")
print(f"   - 检查点文件: {CHECKPOINT_FILE}")
def save_checkpoint(rows):
"""将本次成功处理的行写入检查点文件"""
if not rows: return
try:
with open(CHECKPOINT_FILE, 'a', encoding='utf-8') as f:
for r in rows:
if r and 'case_id' in r:
f.write(json.dumps({"case_id": r['case_id'], "timestamp": int(time.time())}, ensure_ascii=False) + "\n")
except Exception as e:
print(f"❌ [AutoTagFlow] 严重错误：无法写入检查点文件 {CHECKPOINT_FILE}：{e}")

def save_tags(results):
"""保存所有打标结果到 CSV 和 Excel"""
if not results:
print("⚠️ [AutoTagFlow] 无结果可保存。")
return
try:
df = pd.DataFrame(results)
df.to_csv(TAGS_CSV, index=False, encoding='utf-8-sig')
df.to_excel(TAGS_XLSX, index=False)
print(f"✅ [AutoTagFlow] 最终结果已保存到 {TAGS_CSV} 和 {TAGS_XLSX}")
except Exception as e:
print(f"❌ [AutoTagFlow] 保存最终结果时发生错误：{e}")

def save_sample(results):
"""根据当前所有处理过的结果，生成抽样文件"""
if not results: return
try:
df = pd.DataFrame(results)
n_sample = min(SAMPLE_SIZE, len(df))
if n_sample > 0:
sample_df = df.sample(n=n_sample, random_state=42)
sample_df.to_csv(SAMPLE_CSV, index=False, encoding='utf-8-sig')
print(f" ✅ [AutoTagFlow] 已生成/更新抽样文件： ( 条)")
except Exception as e:
print(f"❌ [AutoTagFlow] 保存抽样文件时发生错误：{e}")

if name == "main":
if not os.path.exists(CASES_CSV):
print(f"❌ [AutoTagFlow] 错误：用例文件 {CASES_CSV} 不存在，请创建。")
sys.exit(1)
if not os.path.exists(LABELS_CSV):
print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在，请创建。")
sys.exit(1)

asyncio.run(main())

---

### 5. `README.md`

```
# AutoTagFlow

**AutoTagFlow** 是一个基于大模型的 **测试用例自动打标签工具**，支持大规模用例（10万条）处理，同时提供批次调试和自动抽样功能，便于人工审核标签质量。

---

## 📂 项目结构

```
AutoTagFlow/
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── run_tagger.py
├── README.md
├── .env                 # 环境变量 (API密钥等)
└── data/
    ├── cases.csv        # 待打标签用例 (列: case_id, text)
    └── labels.csv       # 标签库 (列: label, optional_desc(可选))
└── out/                 # 输出目录 (自动创建)
    ├── tags.csv         # 打标结果
    ├── tags.xlsx        # Excel 版本
    ├── sample_for_review.csv  # 自动抽样用于人工审查
    ├── checkpoint.jsonl       # 断点恢复文件
    ├── labels.faiss          # FAISS 索引文件 (首次运行生成)
    └── labels_meta.parquet   # 标签元数据文件 (首次运行生成)
```

---

## ⚡ 功能概览

1. **自动打标签**：使用多种大语言模型对测试用例进行多标签标注。
2. **向量召回**：利用模型生成的向量和 FAISS 索引，快速召回候选标签。
3. **LLM 精排**：通过大语言模型 API，对候选标签进行精细化语义判断，输出最相关的标签。
4. **Token 预算控制**：智能调整候选标签数量，确保 LLM 输入不超上下文限制。
5. **批次处理**：支持按批次（batch）处理大规模数据，防止内存或 token 超限。
6. **断点恢复**：生成 `checkpoint.jsonl`，支持中断后从上次进度继续处理。
7. **自动抽样**：每批处理完成后自动生成 `sample_for_review.csv`，便于人工检查标签质量。
8. **调试模式**：可只处理前 100 条用例，快速验证流程。
9. **限制处理条数**：通过命令行参数处理前 N 条。
10. **多模型支持**：支持 Google Gemini、百炼、Kimi、OpenGPT 等多种大语言模型。
11. **Docker & Makefile 一键运行**：无需本地环境配置，直接通过命令启动。

---

## 🔑 环境配置

### 1. `.env` 文件

在项目根目录（与 `Dockerfile`, `Makefile` 同级）创建一个名为 `.env` 的文件，并添加你的模型 API Key：

``env
# .env 文件内容

# Google Gemini API Key (默认使用)
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
# 可选: 指定要使用的 Gemini 模型 (默认 gemini-2.5-pro)
# GEMINI_GEN_MODEL=gemini-2.0-pro

# 百炼 API Key (如需使用百炼模型)
BAICHUAN_API_KEY=YOUR_BAICHUAN_API_KEY_HERE

# Kimi API Key (如需使用 Kimi 模型)
KIMI_API_KEY=YOUR_KIMI_API_KEY_HERE

# OpenGPT API Key (如需使用 OpenGPT 模型)
OPENGPT_API_KEY=YOUR_OPENGPT_API_KEY_HERE
```

### 2. data 目录

在项目根目录创建 data 文件夹，并放入以下文件：

**cases.csv**: 包含待打标签的测试用例。至少需要 case_id 和 text 两列。

```csv
case_id,text
1,用户登录失败后重试三次
2,输入错误验证码提示
3,系统无响应，用户无法进行任何操作
...
```

**labels.csv**: 包含标签库。至少需要 label 列，可选 optional_desc 列。

```csv
label,optional_desc
登录,用户进行登录操作
密码验证,用户输入密码时的校验
验证码,用于身份验证的动态码
系统异常,系统出现非预期行为
...
```

---

## 🚀 使用指南

### 1. 构建 Docker 镜像

```bash
make build
```

### 2. 运行打标任务

**全量运行 (10 万条用例)**：

```bash
make run
```

> 注意: 全量运行可能需要较长时间，建议在后台运行或使用 `make logs` 监控。

**调试模式 (只处理前 100 条)**：

```bash
make debug
```

**处理指定数量的用例 (例如前 500 条)**：

```bash
make limit N=500
```

> 将 500 替换为你需要的数量

### 3. 使用不同模型

默认使用 Google Gemini 模型，如需使用其他模型，可通过命令行参数指定：

```bash
# 使用百炼模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type baichuan

# 使用 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi

# 使用 OpenGPT 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type opengpt

# 指定具体模型名称
docker compose run --rm autotaqflow-run python run_tagger.py --model-type gemini --model-name gemini-2.0-pro
```

### 4. 查看日志

**查看全量运行日志**：

```bash
make logs
```

**查看调试模式日志**：

```bash
make logs-debug
```

### 5. 手动生成/更新抽样文件

在任何数据处理任务完成后，都可以手动运行此命令来生成或更新 `out/sample_for_review.csv`（最多 50 条）。

```bash
make review
```

### 6. 停止和清理 Docker 容器

```bash
make clean
```

---

## 📊 输出文件说明

- `out/tags.csv`: 包含所有处理过的用例的打标结果。
- `out/tags.xlsx`: tags.csv 的 Excel 版本，方便直接查看。
- `out/sample_for_review.csv`: 自动抽样生成的用例样本，用于人工评估打标质量。
- `out/checkpoint.jsonl`: 记录已处理的用例 ID，支持中断后恢复。
- `out/labels.faiss` & `out/labels_meta.parquet`: FAISS 索引和标签元数据，仅在首次构建时生成。

---

## 💡 自动抽样机制

每完成一个批次的处理，脚本会自动从所有已成功处理的用例中随机抽取 SAMPLE_SIZE 条（默认 50 条），并覆盖更新 `out/sample_for_review.csv`。

这意味着你可以在任务运行时随时查看最新的抽样结果。

`make review` 命令可用于在任务完成后手动重新生成抽样文件。

---

## 🔐 安全说明

项目通过 `.gitignore` 文件确保敏感信息不会被意外提交到代码仓库：

- `.env` 文件已被添加到 `.gitignore` 中，包含 API 密钥等敏感信息
- `out/` 目录中的输出文件不包含敏感信息，但可能包含业务相关数据，请根据实际需求处理

为确保安全：
1. 请勿手动将 `.env` 文件添加到 Git 跟踪中
2. 在共享代码仓库时，需单独告知协作者如何配置 `.env` 文件
3. 生产环境中应使用更安全的密钥管理方案

---

## 🤖 多模型支持

AutoTagFlow 现已支持多种大语言模型：

| 模型类型 | 参数值 | 默认模型 | API密钥环境变量 |
|---------|--------|---------|---------------|
| Google Gemini | `gemini` | `gemini-2.5-pro` | `GEMINI_API_KEY` |
| 百炼 | `baichuan` | `baichuan-default` | `BAICHUAN_API_KEY` |
| Kimi | `kimi` | `kimi-default` | `KIMI_API_KEY` |
| OpenGPT | `opengpt` | `opengpt-default` | `OPENGPT_API_KEY` |

> ⚠️ 注意：百炼、Kimi 和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

### 模型切换示例

```
# 使用默认的 Gemini 模型
make run

# 使用 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi

# 使用指定的 Gemini 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type gemini --model-name gemini-2.0-pro
```

---

## ⚙️ run_tagger.py 参数说明

- `--debug`: 启用调试模式，只处理前 100 条用例。
- `--limit N`: 限制处理前 N 条用例（优先级高于 --debug）。
- `--batch-size N`: 设置每批处理的用例数量（默认 1000）。
- `--topk K`: 设置 FAISS 检索的候选标签数量（默认 20）。
- `--max-labels N`: 设置 LLM 最终最多返回的标签数量（默认 5）。
- `--min-conf FLOAT`: 设置 LLM 输出标签的最小置信度阈值（默认 0.45）。
- `--model-type TYPE`: 设置使用的模型类型（gemini, baichuan, kimi, opengpt）。
- `--model-name NAME`: 设置具体的模型名称。

### 示例:

```
# 运行前 500 条，每批处理 200 条，LLM 最多返回 3 个标签，置信度至少 0.6
make limit N=500

# 使用 Kimi 模型处理前 1000 条
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi --limit 1000
```

> 注意: 若要自定义 batch-size, topk 等参数，可直接修改 Makefile 的 command 部分，或使用 docker compose run 命令传递参数，例如:
> 
> ```bash
> docker compose run --rm autotaqflow-run python run_tagger.py --limit 500 --batch-size 200 --max-labels 3 --min-conf 0.6 --model-type kimi
> ```

---

## ⚠️ 注意事项

- **API Key**: 确保 .env 文件中对应模型的 API_KEY 设置正确。
- **数据文件**: 确认 `data/cases.csv` 和 `data/labels.csv` 文件存在且格式正确。
- **首次运行**: 首次运行时，脚本会生成 FAISS 索引，这可能需要一些时间。
- **资源消耗**: 处理大量数据时，可能会占用一定的 CPU、内存和网络带宽。
- **模型支持**: 百炼、Kimi 和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

AutoTagFlow 提供了一套完整、自动化、可扩展的解决方案，帮助您高效地为海量测试用例进行智能打标签。
```

```
AutoTagFlow/
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── run_tagger.py
├── README.md
├── .env
└── data/
├── cases.csv
└── labels.csv

1. Dockerfile
# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GEMINI_API_KEY="" \
    GEMINI_GEN_MODEL="gemini-2.5-pro" \
    TZ=Asia/Shanghai

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    wget \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory in the container
WORKDIR /app

# Copy the Python script and data directory into the container
COPY run_tagger.py /app/run_tagger.py
COPY data /app/data

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install --no-cache-dir google-genai faiss-cpu pandas numpy tqdm tenacity openpyxl

# Default command to run the script
CMD ["python", "run_tagger.py"]
2. docker-compose.yml
version: "3.9"

services:
  # Service for full run (100K cases)
  autotaqflow-run:
    build: .
    container_name: autotaqflow-run
    environment:
      # API Key is injected via .env file or system environment variables
      GEMINI_API_KEY: "$"
      # Model can be overridden via .env or system env, defaults to gemini-2.5-pro
      GEMINI_GEN_MODEL: "${GEMINI_GEN_MODEL:-gemini-2.5-pro}"
    volumes:
      # Mount the data directory read-only
      - ./data:/app/data:ro
      # Mount the output directory for results and checkpoints
      - ./out:/app/out
    # Default command to run the script for full processing
    command: ["python", "run_tagger.py"]
    restart: unless-stopped # Restart policy for the container

  # Service for debug run (first 100 cases)
  autotaqflow-debug:
    build: .
    container_name: autotaqflow-debug
    environment:
      GEMINI_API_KEY: "$"
      GEMINI_GEN_MODEL: "${GEMINI_GEN_MODEL:-gemini-2.5-pro}"
      # Environment variable to signal debug mode within the script
      DEBUG_MODE: "true"
    volumes:
      - ./data:/app/data:ro
      # Use a separate output directory for debug to avoid overwriting full run results
      - ./out:/app/out_debug
    # Command to run the script in debug mode (passes --debug flag)
    command: ["python", "run_tagger.py", "--debug"]
    # No restart for debug runs, as they are typically user-initiated
    restart: "no"
3. Makefile
# Project Name and Setup
IMAGE_NAME=autotaqflow:latest
COMPOSE_FILE=docker-compose.yml
OUT_DIR=out
OUT_DEBUG_DIR=out_debug
SAMPLE_FILE_NAME=sample_for_review.csv

# Helper function to get the absolute path to the output directory
ABS_OUT_DIR := $(shell cd $(OUT_DIR) && pwd)

# -----------------------------
# Build the Docker image
# -----------------------------
build:
	@echo "🚀 Building Docker image $(IMAGE_NAME)..."
	docker compose -f $(COMPOSE_FILE) build

# -----------------------------
# Run the full process (100K cases)
# -----------------------------
run:
	@echo "🚀 Starting full AutoTagFlow run..."
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-run

# -----------------------------
# Run in debug mode (first 100 cases)
# -----------------------------
debug:
	@echo "🚀 Starting AutoTagFlow in debug mode..."
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-debug

# -----------------------------
# Process first N cases
# Usage: make limit N=500
# -----------------------------
limit:
	@if [ -z "$$N" ]; then \
		echo "❌ Usage: make limit N=<number_of_cases>"; \
	else \
		echo "🚀 Processing first $$N cases..."; \
		docker compose -f $(COMPOSE_FILE) run --rm autotaqflow-run python run_tagger.py --limit $$N; \
	fi

# -----------------------------
# View logs
# -----------------------------
logs:
	@echo "🔗 Following logs for autotaqflow-run..."
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-run

logs-debug:
	@echo "🔗 Following logs for autotaqflow-debug..."
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-debug

# -----------------------------
# Stop and remove containers and networks
# -----------------------------
clean:
	@echo "🧹 Cleaning up Docker containers and networks..."
	docker compose -f $(COMPOSE_FILE) down
	@echo "✅ Cleanup complete."

# -----------------------------
# Generate sample file for manual review from the latest full run results
# Note: This assumes the 'out' directory contains the results from a 'make run' or 'make limit' command.
# -----------------------------
review:
	@echo "⚡ Generating sample file for manual review ($(SAMPLE_FILE_NAME))..."
	@if [ ! -f "$(OUT_DIR)/tags.csv" ]; then \
		echo "❌ Error: $(OUT_DIR)/tags.csv not found. Please run the process first (e.g., 'make run' or 'make limit N=xxx')."; \
	else \
		docker run --rm \
		-v "$$(pwd)/$(OUT_DIR):/app/out" \
		python:3.11-slim \
		bash -c 'cd /app/out && python -c " \
import pandas as pd; \
import json; \
df = pd.read_csv(\'tags.csv\'); \
n_sample = min(50, len(df)); \
if n_sample > 0: \
    sample_df = df.sample(n=n_sample, random_state=42); \
    sample_df.to_csv(\'sample_for_review.csv\', index=False, encoding=\'utf-8-sig\'); \
    print(f\'✅ Sample file generated: $(OUT_DIR)/sample_for_review.csv ( cases)\'); \
else: \
    print(\'⚠️ No data found in tags.csv to generate samples.\'); \
"'; \
	fi
4. run_tagger.py (核心 Python 脚本)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoTagFlow - 测试用例自动打标签工具
该脚本集成了 Gemini Embedding, FAISS 向量检索, Gemini Pro LLM 打标,
批处理, 断点续跑, 自动抽样等功能, 用于大规模自动化用例打标签.
"""

import os
import argparse
import pandas as pd
import numpy as np
import asyncio
from tqdm.asyncio import tqdm
import faiss
import json
import random
import time
import math
import sys

# -----------------------------
# Google GenAI SDK & Utilities
# -----------------------------
try:
    from google import genai
    from google.genai import types
except ImportError:
    print("❌ [AutoTagFlow] 错误：未找到 google-genai 库。请先安装：pip install google-genai")
    sys.exit(1)

from tenacity import retry, stop_after_attempt, wait_exponential_jitter

# -----------------------------
# 配置项
# -----------------------------
# 默认参数
DEFAULT_BATCH_SIZE = 1000      # 每批处理条数
DEFAULT_TOPK_LABELS = 20       # 每条用例检索候选标签 Top-K
SAMPLE_SIZE = 50               # 每批抽样条数
EMBEDDING_SIZE = 768           # Gemini Embedding 输出维度，推荐 768
TOKEN_BUDGET = 12000           # LLM 输入 Token 预算 (保守值)
MAX_FINAL_LABELS = 5           # LLM 最终最多返回的标签数
MIN_CONFIDENCE = 0.45          # LLM 输出标签的最小置信度阈值

# 文件和目录配置
OUT_DIR = "out"
DATA_DIR = "data"
CASES_CSV = os.path.join(DATA_DIR, "cases.csv")
LABELS_CSV = os.path.join(DATA_DIR, "labels.csv")
FAISS_INDEX_PATH = os.path.join(OUT_DIR, "labels.faiss")
LABELS_META_PATH = os.path.join(OUT_DIR, "labels_meta.parquet")
CHECKPOINT_FILE = os.path.join(OUT_DIR, "checkpoint.jsonl")
TAGS_CSV = os.path.join(OUT_DIR, "tags.csv")
TAGS_XLSX = os.path.join(OUT_DIR, "tags.xlsx")
SAMPLE_CSV = os.path.join(OUT_DIR, "sample_for_review.csv")

# 模型配置
GEMINI_EMB_MODEL = "gemini-embedding-001"
GEMINI_GEN_MODEL = os.getenv("GEMINI_GEN_MODEL", "gemini-2.5-pro") # 默认 2.5 Pro，可配置

# -----------------------------
# 命令行参数解析
# -----------------------------
parser = argparse.ArgumentParser(description="AutoTagFlow - 用例自动打标签工具")
parser.add_argument("--debug", action="store_true", help="调试模式，只处理前100条")
parser.add_argument("--limit", type=int, default=None, help="限制处理前N条用例")
parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="每批处理条数")
parser.add_argument("--topk", type=int, default=DEFAULT_TOPK_LABELS, help="候选标签Top-K")
parser.add_argument("--max-labels", type=int, default=MAX_FINAL_LABELS, help="LLM 最终最多返回的标签数")
parser.add_argument("--min-conf", type=float, default=MIN_CONFIDENCE, help="LLM 输出标签的最小置信度阈值")
args = parser.parse_args()

# -----------------------------
# 初始化 Google GenAI 客户端
# -----------------------------
API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    print("❌ [AutoTagFlow] 错误：请先设置环境变量 GEMINI_API_KEY（或 GOOGLE_API_KEY）")
    sys.exit(1)
try:
    genai.configure(api_key=API_KEY)
    # 初始化 Gemini 模型客户端
    generation_model = genai.GenerativeModel(GEMINI_GEN_MODEL)
    embedding_model = genai.GenerativeModel(GEMINI_EMB_MODEL)
    print(f"🚀 [AutoTagFlow] Gemini 客户端初始化成功，模型：{GEMINI_GEN_MODEL}")
except Exception as e:
    print(f"❌ [AutoTagFlow] 错误：初始化 GenAI 客户端失败 - {e}")
    sys.exit(1)

# -----------------------------
# 结构化输出 schema (用于 LLM)
# -----------------------------
class TagResult(types.Schema.TypedDict):
    labels: List[str]
    scores: List[float]
TAG_SCHEMA = TagResult

# -----------------------------
# 工具函数
# -----------------------------
def load_labels() -> pd.DataFrame:
    """加载并预处理标签库，确保格式正确"""
    print(f"🚀 [AutoTagFlow] 加载标签库：{LABELS_CSV}")
    if not os.path.exists(LABELS_CSV):
        print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在。")
        sys.exit(1)
    try:
        df = pd.read_csv(LABELS_CSV)
        if 'label' not in df.columns:
            print(f"❌ [AutoTagFlow] 错误：标签库 {LABELS_CSV} 必须包含 'label' 列。")
            sys.exit(1)
        df['label_norm'] = df['label'].astype(str).str.strip().str.lower()
        df['label_with_desc'] = df['label_norm']
        if 'optional_desc' in df.columns and not df['optional_desc'].isnull().all():
            df['label_with_desc'] = df['label_norm'] + df['optional_desc'].fillna('').astype(str).apply(lambda x: f" - {x}" if x else "")
        
        df.drop_duplicates(subset=["label_norm"], inplace=True)
        df.reset_index(drop=True, inplace=True)
        print(f"✅ [AutoTagFlow] 加载完成：{len(df)} 个唯一标签。")
        return df
    except Exception as e:
        print(f"❌ [AutoTagFlow] 加载标签库时发生错误：{e}")
        sys.exit(1)

def embed_texts(texts: List[str]) -> np.ndarray:
    """为文本列表生成 Embeddings，支持批量处理"""
    print(f"🚀 [AutoTagFlow] 为 {len(texts)} 条文本生成 Embeddings...")
    embs = []
    batch_size_embed = 128 # Gemini Embedding API 的推荐 batch size
    for i in tqdm(range(0, len(texts), batch_size_embed), desc="  Embedding progress"):
        batch = texts[i:i+batch_size_embed]
        try:
            response = embedding_model.embed_content(
                content=batch,
                config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_SIZE),
            )
            for emb_obj in response.embeddings:
                embs.append(np.array(emb_obj.values, dtype="float32"))
        except Exception as e:
            print(f"⚠️ [AutoTagFlow] Embedding API 调用失败 (批次 {i//batch_size_embed+1})：{e}")
            embs.extend([np.full(EMBEDDING_SIZE, np.nan, dtype="float32")] * len(batch))
    print("✅ [AutoTagFlow] Embeddings 生成完成。")
    return np.vstack(embs)

def build_or_load_faiss(label_df: pd.DataFrame):
    """构建或加载 FAISS 索引"""
    if os.path.exists(FAISS_INDEX_PATH) and os.path.exists(LABELS_META_PATH):
        print(f"🚀 [AutoTagFlow] 加载现有 FAISS 索引...")
        try:
            index = faiss.read_index(FAISS_INDEX_PATH)
            meta_df = pd.read_parquet(LABELS_META_PATH)
            print(f"✅ [AutoTagFlow] 加载成功：索引 ({len(index.get_idx_table())} 个向量) 和元数据 ({len(meta_df)} 个标签)。")
            return index, meta_df
        except Exception as e:
            print(f"❌ [AutoTagFlow] 加载 FAISS 索引失败：{e}。将重新构建。")

    print("🚀 [AutoTagFlow] 为标签库生成向量并构建 FAISS 索引...")
    label_texts_for_embedding = label_df['label_with_desc'].tolist()
    label_embs = embed_texts(label_texts_for_embedding)

    if np.isnan(label_embs).any():
        print("⚠️ [AutoTagFlow] 警告：Embedding 生成过程中出现 NaN 值，FAISS 索引可能不稳定。")

    index = faiss.IndexHNSWFlat(EMBEDDING_SIZE, 32) 
    index.hnsw.efConstruction = 80 

    try:
        index.add(label_embs)
        faiss.write_index(index, FAISS_INDEX_PATH)
        label_df[['label_norm', 'label_with_desc']].to_parquet(LABELS_META_PATH, index=False)
        print(f"✅ [AutoTagFlow] FAISS 索引构建完成并保存到：")
        print(f"   索引文件: {FAISS_INDEX_PATH}")
        print(f"   元数据文件: {LABELS_META_PATH}")
        return index, label_df[['label_norm', 'label_with_desc']]
    except Exception as e:
        print(f"❌ [AutoTagFlow] FAISS 索引构建或保存失败：{e}")
        sys.exit(1)

def faiss_search(index, qvec: np.ndarray, topk: int) -> tuple[List[int], List[float]]:
    """在 FAISS 索引中搜索最相似的 K 个标签"""
    try:
        D, I = index.search(qvec.astype("float32"), topk)
        return I[0].tolist(), D[0].tolist()
    except Exception as e:
        print(f"❌ [AutoTagFlow] FAISS 搜索失败：{e}")
        return [], []

def count_tokens_safe(prompt_text: str) -> int:
    """安全地估算 Token 数量"""
    try:
        response = generation_model.count_tokens(prompt_text)
        return response.total_token_count
    except Exception as e:
        print(f"⚠️ [AutoTagFlow] 警告：无法精确计算 Token 数量 ({e})。使用近似估算。")
        return max(1, len(prompt_text) // 3)

def read_checkpoint_done_ids() -> set:
    """读取断点续跑的已完成用例 ID"""
    if not os.path.exists(CHECKPOINT_FILE):
        return set()
    done_ids = set()
    try:
        with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if 'case_id' in data:
                        done_ids.add(str(data['case_id']))
                except json.JSONDecodeError:
                    print(f"⚠️ [AutoTagFlow] 警告：检查点文件 {CHECKPOINT_FILE} 中存在无效 JSON 行，已忽略。")
                except Exception as e:
                    print(f"⚠️ [AutoTagFlow] 警告：读取检查点时出错 ({e})，此行可能被跳过。")
    except Exception as e:
        print(f"❌ [AutoTagFlow] 严重错误：无法读取检查点文件 {CHECKPOINT_FILE}：{e}")
    print(f"✅ [AutoTagFlow] 读取到 {len(done_ids)} 条已完成的用例 ID (来自 {CHECKPOINT_FILE})。")
    return done_ids

def append_checkpoint(case_id: str):
    """追加记录已完成的用例 ID 到检查点文件"""
    try:
        with open(CHECKPOINT_FILE, 'a', encoding='utf-8') as f:
            f.write(json.dumps({"case_id": str(case_id), "timestamp": int(time.time())}, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"❌ [AutoTagFlow] 严重错误：无法写入检查点文件 {CHECKPOINT_FILE}：{e}")

def build_labeling_prompt(case_text: str, candidates: List[str], max_labels: int, min_conf: float) -> str:
    """构建用于大模型打标签的 Prompt，严格要求 JSON 输出"""
    prompt = f"""你是资深测试分析专家。请从以下“候选标签列表”中为“用例”选择**最相关的1~{max_labels}个标签**，并为每个选中的标签提供0~1之间的小数置信度（两位小数）。

### 用例
{case_text.strip()}

### 候选标签列表（仅可从中选择）
{json.dumps(candidates, ensure_ascii=False, indent=2)}

### 规则
- **严格只能从候选列表里选择**；禁止输出列表中不存在的标签。
- **最多返回 {max_labels} 个标签**；如果相关性不足，可以返回更少的标签。
- **只保留置信度 ≥ {min_conf:.2f} 的标签**。
- **严格按照以下 JSON 格式输出**，键为：`labels`（字符串数组）、`scores`（数字数组），两个数组的长度必须严格一致。
- **不要输出任何解释、说明或多余文本**，直接输出 JSON 对象。

### 输出格式示例
``json
{{
  "labels": ["登录", "密码验证"],
  "scores": [0.95, 0.88]
}}
"""
return prompt

@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1, 4))
async def llm_label_once(prompt_text: str, max_labels: int, min_conf: float) -> Dict[str, Any]:
"""
调用 Gemini API 进行一次打标签，并强制结构化 JSON 输出。
"""
try:
response = await generation_model.generate_content_async(
prompt_text,
generation_config=types.GenerationConfig(
response_mime_type="application/json", # 强制 JSON 输出
temperature=0.1, # 较低的 temperature 确保输出稳定
),
)

    content = response.text
    if not content:
        print("⚠️ [AutoTagFlow] LLM 返回内容为空。")
        return {"labels": [], "scores": []}

    data = json.loads(content)

    labels = data.get("labels", [])
    scores = data.get("scores", [])

    final_labels = []
    final_scores = []
    for label, score in zip(labels, scores):
        try:
            score_float = float(score)
            if score_float >= min_conf and len(final_labels) < max_labels:
                final_labels.append(str(label))
                final_scores.append(round(score_float, 2))
        except (ValueError, TypeError):
            print(f"⚠️ [AutoTagFlow] LLM 输出的 score '{score}' 格式无效，已忽略。")
    
    return {"labels": final_labels, "scores": final_scores}

except json.JSONDecodeError:
    print(f"❌ [AutoTagFlow] LLM 返回的 JSON 解析失败。原始输出：\n---\n{content}\n---")
    return {"labels": [], "scores": []}
except Exception as e:
    print(f"❌ [AutoTagFlow] LLM 调用或处理失败：{e}")
    return {"labels": [], "scores": []}
async def process_single_case(row, semaphore, index, label_meta, topk):
"""
处理单个用例：Embedding + FAISS 检索 + Token 预算控制 + LLM 打标
"""
case_id = str(row.get("case_id"))
text = str(row.get("text", "")).strip()

if not case_id or not text:
    print(f"⚠️ [AutoTagFlow] 跳过无效用例：ID='{case_id}', Text='{text[:50]}...'")
    return None

try:
    vec = embed_texts([text]) 

    candidate_indices, distance_scores = faiss_search(index, vec, topk)
    
    candidates_with_scores = []
    if candidate_indices:
        for idx, dist in zip(candidate_indices, distance_scores):
            if idx < len(label_meta): 
                candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
    
    if not candidates_with_scores:
        print(f"⚠️ [AutoTagFlow] 用例 {case_id} 未找到候选标签。")
        return {"case_id": case_id, "text": text, "tags": "", "scores": "", "model": GEMINI_GEN_MODEL, "candidate_k": 0}

    current_topk = topk
    prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], args.max_labels, args.min_conf)
    token_count = count_tokens_safe(prompt_template_base)
    
    while token_count > TOKEN_BUDGET and current_topk > 10: 
        current_topk = max(10, int(current_topk * 0.75)) 
        candidate_indices, distance_scores = faiss_search(index, vec, current_topk)
        candidates_with_scores = []
        if candidate_indices:
            for idx, dist in zip(candidate_indices, distance_scores):
                if idx < len(label_meta):
                     candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
        
        prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], args.max_labels, args.min_conf)
        token_count = count_tokens_safe(prompt_template_base)

    async with semaphore: 
        llm_result = await llm_label_once(
            prompt_template_base, 
            max_labels=args.max_labels,
            min_conf=args.min_conf
        )
    
    tags_str = ";".join(llm_result.get("labels", []))
    scores_str = ";".join(map(str, llm_result.get("scores", [])))

    return {
        "case_id": case_id,
        "text": text,
        "tags": tags_str,
        "scores": scores_str,
        "model": GEMINI_GEN_MODEL,
        "candidate_k": current_topk 
    }

except Exception as e:
    print(f"❌ [AutoTagFlow] 处理用例 {case_id} 时发生意外错误：{e}")
    return None
async def main():
os.makedirs(OUT_DIR, exist_ok=True)
if not os.path.exists(DATA_DIR):
os.makedirs(DATA_DIR)

label_df = load_labels()
index, label_meta = build_or_load_faiss(label_df)

print(f"🚀 [AutoTagFlow] 加载用例数据：{CASES_CSV}")
if not os.path.exists(CASES_CSV):
    print(f"❌ [AutoTagFlow] 错误：用例文件 {CASES_CSV} 不存在，请创建。")
    sys.exit(1)

try:
    all_cases_df = pd.read_csv(CASES_CSV)
except Exception as e:
    print(f"❌ [AutoTagFlow] 读取 {CASES_CSV} 时发生错误：{e}")
    sys.exit(1)

df_to_process = all_cases_df
if args.limit:
    df_to_process = df_to_process.head(args.limit)
    print(f"⚠️ [AutoTagFlow] 限制处理模式：仅处理前 {args.limit} 条用例")
elif args.debug:
    df_to_process = df_to_process.head(100)
    print("⚠️ [AutoTagFlow] 调试模式：仅处理前100条用例")

if df_to_process.empty:
    print("✅ [AutoTagFlow] 无需处理的用例（可能文件为空或已全部处理）。")
    return

done_ids = read_checkpoint_done_ids()
df_to_process = df_to_process[~df_to_process["case_id"].astype(str).isin(done_ids)]

if df_to_process.empty:
    print("✅ [AutoTagFlow] 所有用例均已在检查点中标记为完成。")
    return

print(f"🚀 [AutoTagFlow] 发现 {len(df_to_process)} 条待处理用例。")

all_rows_to_process = df_to_process.to_dict('records')
batched_tasks = [
    all_rows_to_process[i:i+args.batch_size]
    for i in range(0, len(all_rows_to_process), args.batch_size)
]

all_processed_results = [] 
semaphore = asyncio.Semaphore(8) 

print(f"🚀 [AutoTagFlow] 开始分批处理（共 {len(batched_tasks)} 批，每批最多 {args.batch_size} 条）...")

for batch_index, current_batch in enumerate(batched_tasks):
    if not current_batch: continue 
    
    print(f"  >>> 正在处理批次 {batch_index + 1}/{len(batched_tasks)} ({len(current_batch)} 条)...")
    
    batch_results = []
    tasks = []

    for row in current_batch:
        task = asyncio.create_task(
            process_single_case(row, semaphore, index, label_meta, args.topk)
        )
        tasks.append(task)
    
    for f in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc=f"  [批次 {batch_index+1}]"):
        result = await f
        if result: 
            batch_results.append(result)
    
    all_processed_results.extend(batch_results)

    save_checkpoint([r for r in batch_results]) 
    save_sample(all_processed_results)
    
    print(f"  ✅ [AutoTagFlow] 批次 {batch_index + 1} 完成。")

print("\n🚀 [AutoTagFlow] 所有用例处理完毕，开始生成最终输出文件...")
save_tags(all_processed_results) 

print("✅ [AutoTagFlow] 打标流程完成！")
print(f"   结果文件已保存至：")
print(f"   - CSV: {TAGS_CSV}")
print(f"   - Excel: {TAGS_XLSX}")
print(f"   - 抽样文件: ")
print(f"   - 检查点文件: {CHECKPOINT_FILE}")
def save_checkpoint(rows):
"""将本次成功处理的行写入检查点文件"""
if not rows: return
try:
with open(CHECKPOINT_FILE, 'a', encoding='utf-8') as f:
for r in rows:
if r and 'case_id' in r:
f.write(json.dumps({"case_id": r['case_id'], "timestamp": int(time.time())}, ensure_ascii=False) + "\n")
except Exception as e:
print(f"❌ [AutoTagFlow] 严重错误：无法写入检查点文件 {CHECKPOINT_FILE}：{e}")

def save_tags(results):
"""保存所有打标结果到 CSV 和 Excel"""
if not results:
print("⚠️ [AutoTagFlow] 无结果可保存。")
return
try:
df = pd.DataFrame(results)
df.to_csv(TAGS_CSV, index=False, encoding='utf-8-sig')
df.to_excel(TAGS_XLSX, index=False)
print(f"✅ [AutoTagFlow] 最终结果已保存到 {TAGS_CSV} 和 {TAGS_XLSX}")
except Exception as e:
print(f"❌ [AutoTagFlow] 保存最终结果时发生错误：{e}")

def save_sample(results):
"""根据当前所有处理过的结果，生成抽样文件"""
if not results: return
try:
df = pd.DataFrame(results)
n_sample = min(SAMPLE_SIZE, len(df))
if n_sample > 0:
sample_df = df.sample(n=n_sample, random_state=42)
sample_df.to_csv(SAMPLE_CSV, index=False, encoding='utf-8-sig')
print(f" ✅ [AutoTagFlow] 已生成/更新抽样文件： ( 条)")
except Exception as e:
print(f"❌ [AutoTagFlow] 保存抽样文件时发生错误：{e}")

if name == "main":
if not os.path.exists(CASES_CSV):
print(f"❌ [AutoTagFlow] 错误：用例文件 {CASES_CSV} 不存在，请创建。")
sys.exit(1)
if not os.path.exists(LABELS_CSV):
print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在，请创建。")
sys.exit(1)

asyncio.run(main())

---

### 5. `README.md`

```
# AutoTagFlow

**AutoTagFlow** 是一个基于大模型的 **测试用例自动打标签工具**，支持大规模用例（10万条）处理，同时提供批次调试和自动抽样功能，便于人工审核标签质量。

---

## 📂 项目结构

```
AutoTagFlow/
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── run_tagger.py
├── README.md
├── .env                 # 环境变量 (API密钥等)
└── data/
    ├── cases.csv        # 待打标签用例 (列: case_id, text)
    └── labels.csv       # 标签库 (列: label, optional_desc(可选))
└── out/                 # 输出目录 (自动创建)
    ├── tags.csv         # 打标结果
    ├── tags.xlsx        # Excel 版本
    ├── sample_for_review.csv  # 自动抽样用于人工审查
    ├── checkpoint.jsonl       # 断点恢复文件
    ├── labels.faiss          # FAISS 索引文件 (首次运行生成)
    └── labels_meta.parquet   # 标签元数据文件 (首次运行生成)
```

---

## ⚡ 功能概览

1. **自动打标签**：使用多种大语言模型对测试用例进行多标签标注。
2. **向量召回**：利用模型生成的向量和 FAISS 索引，快速召回候选标签。
3. **LLM 精排**：通过大语言模型 API，对候选标签进行精细化语义判断，输出最相关的标签。
4. **Token 预算控制**：智能调整候选标签数量，确保 LLM 输入不超上下文限制。
5. **批次处理**：支持按批次（batch）处理大规模数据，防止内存或 token 超限。
6. **断点恢复**：生成 `checkpoint.jsonl`，支持中断后从上次进度继续处理。
7. **自动抽样**：每批处理完成后自动生成 `sample_for_review.csv`，便于人工检查标签质量。
8. **调试模式**：可只处理前 100 条用例，快速验证流程。
9. **限制处理条数**：通过命令行参数处理前 N 条。
10. **多模型支持**：支持 Google Gemini、百炼、Kimi、OpenGPT 等多种大语言模型。
11. **Docker & Makefile 一键运行**：无需本地环境配置，直接通过命令启动。

---

## 🔑 环境配置

### 1. `.env` 文件

在项目根目录（与 `Dockerfile`, `Makefile` 同级）创建一个名为 `.env` 的文件，并添加你的模型 API Key：

``env
# .env 文件内容

# Google Gemini API Key (默认使用)
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
# 可选: 指定要使用的 Gemini 模型 (默认 gemini-2.5-pro)
# GEMINI_GEN_MODEL=gemini-2.0-pro

# 百炼 API Key (如需使用百炼模型)
BAICHUAN_API_KEY=YOUR_BAICHUAN_API_KEY_HERE

# Kimi API Key (如需使用 Kimi 模型)
KIMI_API_KEY=YOUR_KIMI_API_KEY_HERE

# OpenGPT API Key (如需使用 OpenGPT 模型)
OPENGPT_API_KEY=YOUR_OPENGPT_API_KEY_HERE
```

### 2. data 目录

在项目根目录创建 data 文件夹，并放入以下文件：

**cases.csv**: 包含待打标签的测试用例。至少需要 case_id 和 text 两列。

```csv
case_id,text
1,用户登录失败后重试三次
2,输入错误验证码提示
3,系统无响应，用户无法进行任何操作
...
```

**labels.csv**: 包含标签库。至少需要 label 列，可选 optional_desc 列。

```csv
label,optional_desc
登录,用户进行登录操作
密码验证,用户输入密码时的校验
验证码,用于身份验证的动态码
系统异常,系统出现非预期行为
...
```

---

## 🚀 使用指南

### 1. 构建 Docker 镜像

```bash
make build
```

### 2. 运行打标任务

**全量运行 (10 万条用例)**：

```bash
make run
```

> 注意: 全量运行可能需要较长时间，建议在后台运行或使用 `make logs` 监控。

**调试模式 (只处理前 100 条)**：

```bash
make debug
```

**处理指定数量的用例 (例如前 500 条)**：

```bash
make limit N=500
```

> 将 500 替换为你需要的数量

### 3. 使用不同模型

默认使用 Google Gemini 模型，如需使用其他模型，可通过命令行参数指定：

```bash
# 使用百炼模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type baichuan

# 使用 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi

# 使用 OpenGPT 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type opengpt

# 指定具体模型名称
docker compose run --rm autotaqflow-run python run_tagger.py --model-type gemini --model-name gemini-2.0-pro
```

### 4. 查看日志

**查看全量运行日志**：

```bash
make logs
```

**查看调试模式日志**：

```bash
make logs-debug
```

### 5. 手动生成/更新抽样文件

在任何数据处理任务完成后，都可以手动运行此命令来生成或更新 `out/sample_for_review.csv`（最多 50 条）。

```bash
make review
```

### 6. 停止和清理 Docker 容器

```bash
make clean
```

---

## 📊 输出文件说明

- `out/tags.csv`: 包含所有处理过的用例的打标结果。
- `out/tags.xlsx`: tags.csv 的 Excel 版本，方便直接查看。
- `out/sample_for_review.csv`: 自动抽样生成的用例样本，用于人工评估打标质量。
- `out/checkpoint.jsonl`: 记录已处理的用例 ID，支持中断后恢复。
- `out/labels.faiss` & `out/labels_meta.parquet`: FAISS 索引和标签元数据，仅在首次构建时生成。

---

## 💡 自动抽样机制

每完成一个批次的处理，脚本会自动从所有已成功处理的用例中随机抽取 SAMPLE_SIZE 条（默认 50 条），并覆盖更新 `out/sample_for_review.csv`。

这意味着你可以在任务运行时随时查看最新的抽样结果。

`make review` 命令可用于在任务完成后手动重新生成抽样文件。

---

## 🔐 安全说明

项目通过 `.gitignore` 文件确保敏感信息不会被意外提交到代码仓库：

- `.env` 文件已被添加到 `.gitignore` 中，包含 API 密钥等敏感信息
- `out/` 目录中的输出文件不包含敏感信息，但可能包含业务相关数据，请根据实际需求处理

为确保安全：
1. 请勿手动将 `.env` 文件添加到 Git 跟踪中
2. 在共享代码仓库时，需单独告知协作者如何配置 `.env` 文件
3. 生产环境中应使用更安全的密钥管理方案

---

## 🤖 多模型支持

AutoTagFlow 现已支持多种大语言模型：

| 模型类型 | 参数值 | 默认模型 | API密钥环境变量 |
|---------|--------|---------|---------------|
| Google Gemini | `gemini` | `gemini-2.5-pro` | `GEMINI_API_KEY` |
| 百炼 | `baichuan` | `baichuan-default` | `BAICHUAN_API_KEY` |
| Kimi | `kimi` | `kimi-default` | `KIMI_API_KEY` |
| OpenGPT | `opengpt` | `opengpt-default` | `OPENGPT_API_KEY` |

> ⚠️ 注意：百炼、Kimi 和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

### 模型切换示例

```
# 使用默认的 Gemini 模型
make run

# 使用 Kimi 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi

# 使用指定的 Gemini 模型
docker compose run --rm autotaqflow-run python run_tagger.py --model-type gemini --model-name gemini-2.0-pro
```

---

## ⚙️ run_tagger.py 参数说明

- `--debug`: 启用调试模式，只处理前 100 条用例。
- `--limit N`: 限制处理前 N 条用例（优先级高于 --debug）。
- `--batch-size N`: 设置每批处理的用例数量（默认 1000）。
- `--topk K`: 设置 FAISS 检索的候选标签数量（默认 20）。
- `--max-labels N`: 设置 LLM 最终最多返回的标签数量（默认 5）。
- `--min-conf FLOAT`: 设置 LLM 输出标签的最小置信度阈值（默认 0.45）。
- `--model-type TYPE`: 设置使用的模型类型（gemini, baichuan, kimi, opengpt）。
- `--model-name NAME`: 设置具体的模型名称。

### 示例:

```
# 运行前 500 条，每批处理 200 条，LLM 最多返回 3 个标签，置信度至少 0.6
make limit N=500

# 使用 Kimi 模型处理前 1000 条
docker compose run --rm autotaqflow-run python run_tagger.py --model-type kimi --limit 1000
```

> 注意: 若要自定义 batch-size, topk 等参数，可直接修改 Makefile 的 command 部分，或使用 docker compose run 命令传递参数，例如:
> 
> ```bash
> docker compose run --rm autotaqflow-run python run_tagger.py --limit 500 --batch-size 200 --max-labels 3 --min-conf 0.6 --model-type kimi
> ```

---

## ⚠️ 注意事项

- **API Key**: 确保 .env 文件中对应模型的 API_KEY 设置正确。
- **数据文件**: 确认 `data/cases.csv` 和 `data/labels.csv` 文件存在且格式正确。
- **首次运行**: 首次运行时，脚本会生成 FAISS 索引，这可能需要一些时间。
- **资源消耗**: 处理大量数据时，可能会占用一定的 CPU、内存和网络带宽。
- **模型支持**: 百炼、Kimi 和 OpenGPT 模型的支持仍在开发中，目前仅提供接口框架。

AutoTagFlow 提供了一套完整、自动化、可扩展的解决方案，帮助您高效地为海量测试用例进行智能打标签.