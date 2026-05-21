import math
import re
from datetime import datetime
from pathlib import Path


PROFILE_PATH = Path("data") / "candidate_profile.md"


def read_candidate_profile() -> str:
    if not PROFILE_PATH.exists():
        return ""
    return PROFILE_PATH.read_text(encoding="utf-8")


def save_candidate_profile(content: str, mode: str = "replace") -> None:
    PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    cleaned = content.strip()
    if not cleaned:
        return

    if mode == "append" and PROFILE_PATH.exists():
        existing = PROFILE_PATH.read_text(encoding="utf-8").rstrip()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        PROFILE_PATH.write_text(
            f"{existing}\n\n---\n\n## 补充资料（{timestamp}）\n\n{cleaned}\n",
            encoding="utf-8",
        )
        return

    PROFILE_PATH.write_text(cleaned + "\n", encoding="utf-8")


def get_profile_stats() -> dict:
    content = read_candidate_profile()
    chunks = split_profile_chunks(content)
    return {
        "exists": bool(content.strip()),
        "path": str(PROFILE_PATH),
        "characters": len(content),
        "chunks": len(chunks),
        "updated_at": datetime.fromtimestamp(PROFILE_PATH.stat().st_mtime).isoformat()
        if PROFILE_PATH.exists()
        else None,
    }


def split_profile_chunks(content: str) -> list[str]:
    content = content.strip()
    if not content:
        return []

    sections = re.split(r"\n(?=#{1,4}\s+)", content)
    chunks: list[str] = []
    for section in sections:
        section = section.strip()
        if not section:
            continue
        if len(section) <= 1200:
            chunks.append(section)
            continue
        paragraphs = [p.strip() for p in section.split("\n\n") if p.strip()]
        current: list[str] = []
        current_len = 0
        for paragraph in paragraphs:
            if current and current_len + len(paragraph) > 1200:
                chunks.append("\n\n".join(current))
                current = []
                current_len = 0
            current.append(paragraph)
            current_len += len(paragraph)
        if current:
            chunks.append("\n\n".join(current))
    return chunks


def tokenize(text: str) -> set[str]:
    lowered = text.lower()
    english = re.findall(r"[a-z0-9_+#.-]{2,}", lowered)
    chinese_terms = re.findall(r"[\u4e00-\u9fff]{2,}", lowered)
    chinese_bigrams: list[str] = []
    for term in chinese_terms:
        chinese_bigrams.extend(term[i : i + 2] for i in range(max(len(term) - 1, 0)))
    return set(english + chinese_terms + chinese_bigrams)


def retrieve_candidate_profile(query: str, top_k: int = 4) -> list[dict]:
    chunks = split_profile_chunks(read_candidate_profile())
    if not chunks:
        return []

    query_tokens = tokenize(query)
    scored = []
    for index, chunk in enumerate(chunks):
        chunk_tokens = tokenize(chunk)
        if not chunk_tokens:
            continue
        overlap = len(query_tokens & chunk_tokens)
        density = overlap / math.sqrt(len(chunk_tokens))
        if overlap > 0:
            scored.append(
                {
                    "index": index + 1,
                    "score": round(density, 4),
                    "content": chunk,
                }
            )

    scored.sort(key=lambda item: item["score"], reverse=True)
    if scored:
        return scored[:top_k]

    return [
        {
            "index": index + 1,
            "score": 0,
            "content": chunk,
        }
        for index, chunk in enumerate(chunks[:top_k])
    ]


def build_profile_context(query: str, top_k: int = 4) -> str:
    matches = retrieve_candidate_profile(query, top_k=top_k)
    if not matches:
        return ""

    blocks = []
    for match in matches:
        blocks.append(
            f"### 候选人资料片段 {match['index']}（相关度 {match['score']}）\n{match['content']}"
        )
    return "\n\n".join(blocks)
