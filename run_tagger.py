#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoTagFlow - 测试用例自动打标签工具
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
from typing import List, Dict, Any, Tuple
from abc import ABC, abstractmethod

# -----------------------------
# 加载.env文件中的环境变量
# -----------------------------
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("⚠️ [AutoTagFlow] 提示：如需从.env文件加载环境变量，请安装 python-dotenv：pip install python-dotenv")

# -----------------------------
# Google GenAI SDK & Utilities
# -----------------------------
try:
    from google import genai
    from google.genai import types
except ImportError:
    print("❌ [AutoTagFlow] 警告：未找到 google-genai 库。如果使用Gemini模型，请先安装：pip install google-genai")

# -----------------------------
# OpenAI SDK & DashScope
# -----------------------------
try:
    from openai import OpenAI
except ImportError:
    print("❌ [AutoTagFlow] 警告：未找到 openai 库。如果使用OpenAI或DashScope模型，请先安装：pip install openai")

from tenacity import retry, stop_after_attempt, wait_exponential_jitter

# -----------------------------
# 配置项
# -----------------------------
DEFAULT_BATCH_SIZE = 1000      # 每批处理条数
DEFAULT_TOPK_LABELS = 20       # 每条用例检索候选标签 Top-K
SAMPLE_SIZE = 50               # 每批抽样条数
OUT_DIR = "out"
DATA_DIR = "data"
CASES_CSV = os.path.join(DATA_DIR, "cases.csv")
LABELS_CSV = os.path.join(DATA_DIR, "labels.csv")

# FAISS / Embedding 配置
EMBEDDING_SIZE = 768 # 推荐维度，平衡性能与内存
FAISS_INDEX_PATH = os.path.join(OUT_DIR, "labels.faiss")
LABELS_META_PATH = os.path.join(OUT_DIR, "labels_meta.parquet")

# LLM 配置
GEMINI_EMB_MODEL = "gemini-embedding-001"
GEMINI_GEN_MODEL = os.getenv("GEMINI_GEN_MODEL", "gemini-2.5-pro") # 默认使用 2.5 Pro，可配置为 2.0 Pro 或 2.5 Flash
DASHSCOPE_MODEL = os.getenv("DASHSCOPE_MODEL", "qwen-plus") # 默认使用 qwen-plus
TOKEN_BUDGET = 12000 # 发送给模型的最大 token 预算

# 支持的模型列表
SUPPORTED_MODELS = ["gemini", "baichuan", "kimi", "opengpt", "dashscope"]

# 文件路径
CHECKPOINT_FILE = os.path.join(OUT_DIR, "checkpoint.jsonl")
TAGS_CSV = os.path.join(OUT_DIR, "tags.csv")
TAGS_XLSX = os.path.join(OUT_DIR, "tags.xlsx")
SAMPLE_CSV = os.path.join(OUT_DIR, "sample_for_review.csv")

# -----------------------------
# 命令行参数解析
# -----------------------------
parser = argparse.ArgumentParser(description="AutoTagFlow - 用例自动打标签工具")
parser.add_argument("--debug", action="store_true", help="调试模式，只处理前100条")
parser.add_argument("--limit", type=int, default=None, help="限制处理前N条用例")
parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="每批处理条数")
parser.add_argument("--topk", type=int, default=DEFAULT_TOPK_LABELS, help="候选标签Top-K")
parser.add_argument("--max-labels", type=int, default=5, help="LLM 最终最多返回的标签数")
parser.add_argument("--min-conf", type=float, default=0.45, help="LLM 输出标签的最小置信度阈值")
parser.add_argument("--model-type", type=str, default="gemini", choices=SUPPORTED_MODELS, help="使用的模型类型")
parser.add_argument("--model-name", type=str, default=None, help="具体的模型名称")

# -----------------------------
# 模型抽象基类
# -----------------------------
class LLMModel(ABC):
    """LLM模型抽象基类"""
    
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key
    
    @abstractmethod
    async def generate_content_async(self, prompt: str) -> str:
        """异步生成内容"""
        pass
    
    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """计算token数量"""
        pass

# -----------------------------
# Gemini模型实现
# -----------------------------
class GeminiModel(LLMModel):
    """Google Gemini模型实现"""
    
    def __init__(self, model_name: str, api_key: str):
        super().__init__(model_name, api_key)
        try:
            genai.configure(api_key=api_key)
            self.generation_model = genai.GenerativeModel(model_name)
            self.embedding_model = genai.GenerativeModel(GEMINI_EMB_MODEL)
        except Exception as e:
            print(f"❌ [AutoTagFlow] 错误：初始化 GenAI 客户端失败 - {e}")
            exit(1)
    
    async def generate_content_async(self, prompt: str) -> str:
        try:
            response = await self.generation_model.generate_content_async(
                prompt,
                generation_config=types.GenerationConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            return response.text
        except Exception as e:
            print(f"❌ [AutoTagFlow] Gemini API 调用失败：{e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        try:
            response = self.generation_model.count_tokens(text)
            return response.total_token_count
        except Exception as e:
            print(f"⚠️ [AutoTagFlow] 警告：无法精确计算 Token 数量 ({e})。使用近似估算。")
            return max(1, len(text) // 3)
    
    def embed_content(self, content: List[str]) -> List[np.ndarray]:
        """生成文本嵌入"""
        try:
            response = self.embedding_model.embed_content(
                content=content,
                config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_SIZE),
            )
            return [np.array(emb.values, dtype="float32") for emb in response.embeddings]
        except Exception as e:
            print(f"❌ [AutoTagFlow] Embedding API 调用失败：{e}")
            raise

# -----------------------------
# 百炼(DashScope/Qwen)模型实现
# -----------------------------
class DashScopeModel(LLMModel):
    """阿里云百炼平台模型实现"""
    
    def __init__(self, model_name: str, api_key: str):
        super().__init__(model_name, api_key)
        try:
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            )
        except Exception as e:
            print(f"❌ [AutoTagFlow] 错误：初始化 DashScope 客户端失败 - {e}")
            exit(1)
    
    async def generate_content_async(self, prompt: str) -> str:
        try:
            # 构建消息列表
            messages = [
                {"role": "system", "content": "你是一位专业的测试分析专家。请严格按照要求的JSON格式输出。"},
                {"role": "user", "content": prompt}
            ]
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                extra_body={"enable_thinking": False},  # 禁用思考过程以提高响应速度
            )
            
            return response.choices[0].message.content
        except Exception as e:
            print(f"❌ [AutoTagFlow] DashScope API 调用失败：{e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        # 简单的近似估算
        return max(1, len(text) // 3)

# -----------------------------
# 百炼模型实现（占位）
# -----------------------------
class BaichuanModel(LLMModel):
    """百炼模型实现（占位）"""
    
    def __init__(self, model_name: str, api_key: str):
        super().__init__(model_name, api_key)
        print("⚠️ [AutoTagFlow] 百炼模型支持正在开发中...")
        # TODO: 实现百炼模型的具体逻辑
    
    async def generate_content_async(self, prompt: str) -> str:
        # TODO: 实现百炼模型的异步内容生成
        return '{"labels": [], "scores": []}'
    
    def count_tokens(self, text: str) -> int:
        # 简单的近似估算
        return max(1, len(text) // 3)

# -----------------------------
# Kimi模型实现 (Moonshot AI)
# -----------------------------
class KimiModel(LLMModel):
    """Kimi模型实现 (Moonshot AI)"""
    
    def __init__(self, model_name: str, api_key: str):
        super().__init__(model_name, api_key)
        try:
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://api.moonshot.cn/v1",
            )
        except Exception as e:
            print(f"❌ [AutoTagFlow] 错误：初始化 Kimi 客户端失败 - {e}")
            exit(1)
    
    async def generate_content_async(self, prompt: str) -> str:
        try:
            # 构建消息列表
            messages = [
                {"role": "system", "content": "你是 Kimi，由 Moonshot AI 提供的人工智能助手。你是一位专业的测试分析专家，请严格按照要求的JSON格式输出。"},
                {"role": "user", "content": prompt}
            ]
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
            )
            
            return response.choices[0].message.content
        except Exception as e:
            print(f"❌ [AutoTagFlow] Kimi API 调用失败：{e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        # 简单的近似估算
        return max(1, len(text) // 3)

# -----------------------------
# OpenGPT模型实现（占位）
# -----------------------------
class OpenGPTModel(LLMModel):
    """OpenGPT模型实现（占位）"""
    
    def __init__(self, model_name: str, api_key: str):
        super().__init__(model_name, api_key)
        print("⚠️ [AutoTagFlow] OpenGPT模型支持正在开发中...")
        # TODO: 实现OpenGPT模型的具体逻辑
    
    async def generate_content_async(self, prompt: str) -> str:
        # TODO: 实现OpenGPT模型的异步内容生成
        return '{"labels": [], "scores": []}'
    
    def count_tokens(self, text: str) -> int:
        # 简单的近似估算
        return max(1, len(text) // 3)

# -----------------------------
# 模型工厂
# -----------------------------
def create_model(model_type: str, model_name: str, api_key: str) -> LLMModel:
    """创建模型实例的工厂方法"""
    if model_type == "gemini":
        return GeminiModel(model_name, api_key)
    elif model_type == "dashscope":
        return DashScopeModel(model_name, api_key)
    elif model_type == "kimi":
        return KimiModel(model_name, api_key)
    elif model_type == "baichuan":
        return BaichuanModel(model_name, api_key)
    elif model_type == "opengpt":
        return OpenGPTModel(model_name, api_key)
    else:
        raise ValueError(f"❌ [AutoTagFlow] 不支持的模型类型: {model_type}")

# -----------------------------
# 初始化模型客户端
# -----------------------------
def init_model(args):
    """根据参数初始化模型"""
    model_type = args.model_type
    model_name = args.model_name
    
    # 根据模型类型设置默认模型名称和API密钥环境变量
    if model_type == "gemini":
        if not model_name:
            model_name = GEMINI_GEN_MODEL
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            print("❌ [AutoTagFlow] 错误：请先设置环境变量 GEMINI_API_KEY（或 GOOGLE_API_KEY）")
            exit(1)
    elif model_type == "dashscope":
        if not model_name:
            model_name = DASHSCOPE_MODEL
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            print("❌ [AutoTagFlow] 错误：请先设置环境变量 DASHSCOPE_API_KEY")
            exit(1)
    elif model_type == "kimi":
        if not model_name:
            model_name = "moonshot-v1-8k"  # Kimi默认模型
        api_key = os.getenv("MOONSHOT_API_KEY")
        if not api_key:
            print("❌ [AutoTagFlow] 错误：请先设置环境变量 MOONSHOT_API_KEY")
            exit(1)
    elif model_type == "baichuan":
        if not model_name:
            model_name = "baichuan-default"  # 设置默认模型名
        api_key = os.getenv("BAICHUAN_API_KEY")
        if not api_key:
            print("❌ [AutoTagFlow] 错误：请先设置环境变量 BAICHUAN_API_KEY")
            exit(1)
    elif model_type == "opengpt":
        if not model_name:
            model_name = "opengpt-default"  # 设置默认模型名
        api_key = os.getenv("OPENGPT_API_KEY")
        if not api_key:
            print("❌ [AutoTagFlow] 错误：请先设置环境变量 OPENGPT_API_KEY")
            exit(1)
    else:
        print(f"❌ [AutoTagFlow] 错误：不支持的模型类型 {model_type}")
        exit(1)
    
    try:
        model = create_model(model_type, model_name, api_key)
        print(f"🚀 [AutoTagFlow] {model_type.upper()} 客户端初始化成功，模型：{model_name}")
        return model
    except Exception as e:
        print(f"❌ [AutoTagFlow] 错误：初始化 {model_type.upper()} 客户端失败 - {e}")
        exit(1)

# 解析命令行参数
args = parser.parse_args()

# 初始化模型
llm_model = init_model(args)

# -----------------------------
# 结构化输出 schema
# -----------------------------
# 定义一个 TypedDict 用于大模型响应的 JSON 结构
from typing import TypedDict

class TagResult(TypedDict):
    labels: List[str]
    scores: List[float]

TAG_SCHEMA = TagResult

# -----------------------------
# 工具函数
# -----------------------------
def load_labels() -> pd.DataFrame:
    """加载并预处理标签库"""
    print(f"🚀 [AutoTagFlow] 加载标签库：{LABELS_CSV}")
    if not os.path.exists(LABELS_CSV):
        print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在。")
        exit(1)
    df = pd.read_csv(LABELS_CSV)
    # 确保包含 'label' 列，并进行基础清理
    if 'label' not in df.columns:
        print(f"❌ [AutoTagFlow] 错误：标签库 {LABELS_CSV} 必须包含 'label' 列。")
        exit(1)
    df['label_norm'] = df['label'].astype(str).str.strip().str.lower()
    if 'optional_desc' in df.columns:
        df['label_with_desc'] = df['label_norm'] + df['optional_desc'].fillna('').astype(str).apply(lambda x: f" - {x}" if x else "")
    else:
        df['label_with_desc'] = df['label_norm']
    df.drop_duplicates(subset=["label_norm"], inplace=True)
    df.reset_index(drop=True, inplace=True)
    print(f"✅ [AutoTagFlow] 加载完成：{len(df)} 个唯一标签。")
    return df

def embed_texts(texts: List[str]) -> np.ndarray:
    """为文本列表生成 Embeddings，支持批量处理"""
    print(f"🚀 [AutoTagFlow] 为 {len(texts)} 条文本生成 Embeddings...")
    
    # 如果使用Gemini模型，使用其专用的嵌入API
    if isinstance(llm_model, GeminiModel):
        return llm_model.embed_content(texts)
    
    # 对于其他模型，暂时使用占位逻辑
    embs = []
    batch_size_embed = 128
    for i in tqdm(range(0, len(texts), batch_size_embed), desc="Embedding progress"):
        batch = texts[i:i+batch_size_embed]
        try:
            # TODO: 实现其他模型的嵌入逻辑
            # 目前为占位实现，生成随机向量
            for _ in batch:
                embs.append(np.random.rand(EMBEDDING_SIZE).astype("float32"))
        except Exception as e:
            print(f"❌ [AutoTagFlow] Embedding API 调用失败：{e}")
            continue
    print("✅ [AutoTagFlow] Embeddings 生成完成。")
    return np.vstack(embs)

def build_or_load_faiss(label_df: pd.DataFrame):
    """构建或加载 FAISS 索引"""
    if os.path.exists(FAISS_INDEX_PATH) and os.path.exists(LABELS_META_PATH):
        print(f"🚀 [AutoTagFlow] 加载现有 FAISS 索引...")
        try:
            index = faiss.read_index(FAISS_INDEX_PATH)
            meta_df = pd.read_parquet(LABELS_META_PATH)
            print(f"✅ [AutoTagFlow] 加载成功：索引 ({index.ntotal} 个向量) 和元数据 ({len(meta_df)} 个标签)。")
            return index, meta_df
        except Exception as e:
            print(f"❌ [AutoTagFlow] 加载 FAISS 索引失败：{e}。将重新构建。")

    print("🚀 [AutoTagFlow] 为标签库生成向量并构建 FAISS 索引...")
    label_texts_for_embedding = label_df['label_with_desc'].tolist()
    label_embs = embed_texts(label_texts_for_embedding)

    # 使用 HNSWFlat 索引，它在内存友好性和检索速度/精度之间有良好平衡
    # M 是 HNSW 图的度，efConstruction 控制构建索引时的搜索层级
    index = faiss.IndexHNSWFlat(EMBEDDING_SIZE, 32) # M=32 是一个常用值
    index.hnsw.efConstruction = 80 # efConstruction 越大，构建时间越长，但索引质量可能越高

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
        exit(1)

def faiss_search(index, qvec: np.ndarray, topk: int) -> tuple[List[int], List[float]]:
    """在 FAISS 索引中搜索最相似的 K 个标签"""
    # index.search 返回 D (距离/相似度) 和 I (索引)
    # 对于 IndexFlatL2, D 是 L2 距离，越小越相似。
    # 如果是 IndexFlatIP (内积)，D 就是余弦相似度（经过归一化后）。
    # 这里我们假设 embed_texts 已做了归一化，所以内积就是余弦相似度
    # 如果用 L2Distance, 需要取负数或进行转换来得到相似度
    try:
        D, I = index.search(qvec.astype("float32"), topk)
        # 假设 index.search 返回的是 L2 距离，我们需要将其转换为相似度。
        # 如果 index 是 IndexFlatIP 且向量已归一化，D 就是余弦相似度。
        # 这里我们简化处理，假设 D 是某种形式的“相似度得分”，值越大越好。
        # 实际应用中，若使用 L2 距离，可能需要 D = 1 - D 或其他转换。
        # 如果 embed_texts 已经做了 normalize_embeddings=True，IndexFlatIP 效果更好。
        # 这里我们用 IndexFlatL2 举例，直接返回索引，相似度得分后续处理
        return I[0].tolist(), D[0].tolist()
    except Exception as e:
        print(f"❌ [AutoTagFlow] FAISS 搜索失败：{e}")
        return [], []

def count_tokens_safe(prompt_text: str) -> int:
    """安全地估算 Token 数量"""
    return llm_model.count_tokens(prompt_text)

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

# -----------------------------
# 提示词模板（中文，严格要求JSON）
# -----------------------------
def build_labeling_prompt(case_text: str, candidates: List[str], max_labels: int, min_conf: float) -> str:
    """构建用于大模型打标签的 Prompt"""
    # 调整 Prompt，让模型明确知道只能从候选标签中选择
    # 强调 JSON 输出和数量限制
    prompt = f"""你是资深测试分析专家。请从以下"候选标签列表"中为"用例"选择**最相关的1~{max_labels}个标签**，并为每个选中的标签提供0~1之间的小数置信度（两位小数）。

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
async def llm_label_once(llm_model: LLMModel, prompt_text: str, max_labels: int, min_conf: float) -> Dict[str, Any]:
    """调用 LLM API 进行一次打标签，并强制结构化 JSON 输出"""
    try:
        content = await llm_model.generate_content_async(prompt_text)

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
        print(f"❌ [AutoTagFlow] LLM 返回的 JSON 解析失败。")
        return {"labels": [], "scores": []}
    except Exception as e:
        print(f"❌ [AutoTagFlow] LLM 调用或处理失败：{e}")
        return {"labels": [], "scores": []}

async def process_single_case(row, semaphore, index, label_meta, topk, max_labels=5, min_conf=0.45):
    """处理单个用例：Embedding + FAISS 检索 + Token 预算控制 + LLM 打标"""
    case_id = str(row.get("case_id"))
    text = str(row.get("text", "")).strip()

    if not case_id or not text:
        print(f"⚠️ [AutoTagFlow] 跳过无效用例：ID='{case_id}', Text='{text[:50]}...'")
        return None

    try:
        # 为用例文本生成向量嵌入
        vec = embed_texts([text])

        # 使用 FAISS 检索最相似的标签
        candidate_indices, distance_scores = faiss_search(index, vec, topk)
        
        candidates_with_scores = []
        if candidate_indices:
            for idx, dist in zip(candidate_indices, distance_scores):
                if idx < len(label_meta): 
                    candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
        
        if not candidates_with_scores:
            print(f"⚠️ [AutoTagFlow] 用例 {case_id} 未找到候选标签。")
            return {"case_id": case_id, "text": text, "tags": "", "scores": "", "model": args.model_type, "candidate_k": 0}

        # Token 预算控制：如果 prompt 太长，减少候选标签数量
        current_topk = topk
        prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], max_labels, min_conf)
        token_count = count_tokens_safe(prompt_template_base)
        
        while token_count > TOKEN_BUDGET and current_topk > 10: 
            current_topk = max(10, int(current_topk * 0.75)) 
            candidate_indices, distance_scores = faiss_search(index, vec, current_topk)
            candidates_with_scores = []
            if candidate_indices:
                for idx, dist in zip(candidate_indices, distance_scores):
                    if idx < len(label_meta):
                         candidates_with_scores.append((label_meta.iloc[idx]['label_with_desc'], dist))
            
            prompt_template_base = build_labeling_prompt(text, [c[0] for c in candidates_with_scores[:current_topk]], max_labels, min_conf)
            token_count = count_tokens_safe(prompt_template_base)

        # 使用信号量控制并发
        async with semaphore: 
            llm_result = await llm_label_once(
                llm_model,
                prompt_template_base, 
                max_labels=max_labels,
                min_conf=min_conf
            )
        
        tags_str = ";".join(llm_result.get("labels", []))
        scores_str = ";".join(map(str, llm_result.get("scores", [])))

        return {
            "case_id": case_id,
            "text": text,
            "tags": tags_str,
            "scores": scores_str,
            "model": args.model_type,
            "candidate_k": current_topk 
        }

    except Exception as e:
        print(f"❌ [AutoTagFlow] 处理用例 {case_id} 时发生意外错误：{e}")
        return None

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
            print(f"✅ [AutoTagFlow] 已生成/更新抽样文件：{SAMPLE_CSV} ({n_sample} 条)")
    except Exception as e:
        print(f"❌ [AutoTagFlow] 保存抽样文件时发生错误：{e}")

async def main():
    """主函数：处理整个打标流程"""
    # 创建输出目录
    os.makedirs(OUT_DIR, exist_ok=True)
    
    # 加载标签库
    label_df = load_labels()
    # 构建或加载 FAISS 索引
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

    # 根据命令行参数限制处理范围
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

    # 读取断点续跑的已完成用例 ID
    done_ids = read_checkpoint_done_ids()
    df_to_process = df_to_process[~df_to_process["case_id"].astype(str).isin(done_ids)]

    if df_to_process.empty:
        print("✅ [AutoTagFlow] 所有用例均已在检查点中标记为完成。")
        return

    print(f"🚀 [AutoTagFlow] 发现 {len(df_to_process)} 条待处理用例。")

    # 按批次处理
    all_rows_to_process = df_to_process.to_dict('records')
    batched_tasks = [
        all_rows_to_process[i:i+args.batch_size]
        for i in range(0, len(all_rows_to_process), args.batch_size)
    ]

    all_processed_results = [] 
    semaphore = asyncio.Semaphore(8)  # 控制并发数量

    print(f"🚀 [AutoTagFlow] 开始分批处理（共 {len(batched_tasks)} 批，每批最多 {args.batch_size} 条）...")

    # 添加命令行参数
    max_labels = args.max_labels if hasattr(args, 'max_labels') else 5
    min_conf = args.min_conf if hasattr(args, 'min_conf') else 0.45

    for batch_index, current_batch in enumerate(batched_tasks):
        if not current_batch: continue 
        
        print(f"  >>> 正在处理批次 {batch_index + 1}/{len(batched_tasks)} ({len(current_batch)} 条)...")
        
        batch_results = []
        tasks = []

        for row in current_batch:
            task = asyncio.create_task(
                process_single_case(row, semaphore, index, label_meta, args.topk, max_labels, min_conf)
            )
            tasks.append(task)
        
        for f in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc=f"  [批次 {batch_index+1}]"):
            result = await f
            if result: 
                batch_results.append(result)
        
        all_processed_results.extend(batch_results)

        # 保存检查点和抽样
        save_checkpoint(batch_results) 
        save_sample(all_processed_results)
        
        print(f"  ✅ [AutoTagFlow] 批次 {batch_index + 1} 完成。")

    print("\n🚀 [AutoTagFlow] 所有用例处理完毕，开始生成最终输出文件...")
    save_tags(all_processed_results) 

    print("✅ [AutoTagFlow] 打标流程完成！")
    print(f"   结果文件已保存至：")
    print(f"   - CSV: {TAGS_CSV}")
    print(f"   - Excel: {TAGS_XLSX}")
    print(f"   - 抽样文件: {SAMPLE_CSV}")
    print(f"   - 检查点文件: {CHECKPOINT_FILE}")

if __name__ == "__main__":
    # 检查必要文件是否存在
    if not os.path.exists(CASES_CSV):
        print(f"❌ [AutoTagFlow] 错误：用例文件 {CASES_CSV} 不存在，请创建。")
        sys.exit(1)
    if not os.path.exists(LABELS_CSV):
        print(f"❌ [AutoTagFlow] 错误：标签库文件 {LABELS_CSV} 不存在，请创建。")
        sys.exit(1)

    # 运行主函数
    asyncio.run(main())