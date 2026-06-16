from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from collections import Counter

import httpx


async def main() -> None:
    parser = argparse.ArgumentParser(description="Run a simple benchmark against the RAG API.")
    parser.add_argument("--file", default="data/eval/benchmark.jsonl")
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    benchmark = Path(args.file)
    rows = [json.loads(line) for line in benchmark.read_text(encoding="utf-8").splitlines() if line.strip()]

    passed = 0
    route_counter: Counter[str] = Counter()
    type_counter: Counter[str] = Counter()
    type_passed: Counter[str] = Counter()
    conversation_ids: dict[str, str] = {}
    outputs: list[dict] = []
    async with httpx.AsyncClient(timeout=120) as client:
        for row in rows:
            conversation_key = row.get("conversation")
            payload = {"question": row["question"]}
            if conversation_key and conversation_key in conversation_ids:
                payload["conversation_id"] = conversation_ids[conversation_key]
            response = await client.post(f"{args.api}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
            if conversation_key:
                conversation_ids[conversation_key] = data.get("conversation_id")
            answer = data.get("answer", "")
            expected = row.get("expected_keywords", [])
            hit = sum(1 for keyword in expected if keyword in answer)
            ok = hit >= max(1, len(expected) // 2)
            passed += int(ok)
            row_type = row.get("type", "unknown")
            route = data.get("rag_route", data.get("route"))
            route_counter[str(route)] += 1
            type_counter[row_type] += 1
            type_passed[row_type] += int(ok)
            result = {
                "id": row["id"],
                "type": row_type,
                "ok": ok,
                "route": data.get("route"),
                "rag_route": data.get("rag_route"),
                "keyword_hits": hit,
                "expected_keywords": expected,
                "source_count": len(data.get("sources", [])),
                "kg_source_count": len(data.get("kg_sources", [])),
                "has_citation": "[D" in answer or "[KG" in answer,
                "trace": data.get("trace"),
            }
            outputs.append(result)
            print(json.dumps(result, ensure_ascii=False))

    summary = {
        "score": f"{passed}/{len(rows)}",
        "accuracy": round(passed / len(rows), 4) if rows else 0.0,
        "route_distribution": dict(route_counter),
        "type_scores": {
            item_type: f"{type_passed[item_type]}/{count}"
            for item_type, count in sorted(type_counter.items())
        },
    }
    print(json.dumps(summary, ensure_ascii=False))
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8") as file:
            for item in outputs:
                file.write(json.dumps(item, ensure_ascii=False) + "\n")
            file.write(json.dumps({"summary": summary}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    asyncio.run(main())
