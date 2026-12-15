"""检查公开合成研究的元数据，按研究问题输出证据核对单。只读，不估计数值。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DESIGNS = {
    "planned": "预先登记输入设计、运行编号和失败处理。",
    "nominal": "单次名义结果无法识别输出分布或误差百分比。",
    "ensemble": "核对抽样或枚举权重、有效独立单位与失败记录。",
    "scenarios": "情景扫描不自动代表随机样本。",
    "repeats": "区分算法随机性与输入变化，确定性重复不能排除模型偏差。",
    "convergence": "核对网格及步长收敛假设，解的差异不能直接当作置信界。",
    "unknown": "先追查计算设计，暂不作概率解释。",
}
TARGETS = {"simulation": "模型输出", "physical": "物理响应", "observation": "未来观测"}
SCOPES = {
    "conditional": "分工况说明固定项与仍不确定的输入。",
    "population": "未核实工况域及权重前，保留分组结果，不默认等权。",
    "envelope": "报告已列情景范围，不能解释为概率区间或全域极值。",
    "joint": "保留联合实现，区分逐点与同时覆盖。",
    "contrast": "先对齐定义和配对单位，模型差异不能替代物理偏差。",
}
EVIDENCE = {
    "inputs": "输入与参数的联合依据",
    "sampling": "样本或枚举设计与失败记录",
    "numerics": "数值误差与收敛",
    "population": "目标工况域与权重",
    "alignment": "单位、坐标与配对关系",
    "dependence": "联合依赖与样本键",
    "discrepancy": "模型形式偏差",
    "validation": "独立评价与适用域",
    "measurement": "观测算子与测量误差",
}


def text_fields(obj: dict, fields: tuple[str, ...]) -> None:
    for key in fields:
        value = obj.get(key)
        if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
            raise ValueError(f"{key} 应为非空单行文本")


def index(items: object, label: str) -> dict[str, dict]:
    if not isinstance(items, list) or not items:
        raise ValueError(f"{label} 应为非空列表")
    result = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError(f"{label} 中的条目应为对象")
        text_fields(item, ("id",))
        key = item["id"]
        if key in result:
            raise ValueError(f"{label} 存在重复编号 {key}")
        result[key] = item
    return result


def selection(values: object, options: dict, label: str) -> list[str]:
    if (not isinstance(values, list) or not values
            or any(not isinstance(v, str) or v not in options for v in values)
            or len(set(values)) != len(values)):
        raise ValueError(f"{label} 应为非空列表，不能有重复或未知引用")
    return values


def plan(study: dict) -> str:
    if not isinstance(study, dict):
        raise ValueError("清单应为 JSON 对象")
    text_fields(study, ("study_id",))
    records = index(study.get("records"), "records")
    questions = index(study.get("questions"), "questions")
    for key, record in records.items():
        text_fields(record, ("model", "condition", "response", "unit", "support", "shape", "design"))
        if record["shape"] not in ("scalar", "series", "field", "vector", "other"):
            raise ValueError(f"{key} 的 shape 未识别")
        if record["design"] not in DESIGNS:
            raise ValueError(f"{key} 的 design 未识别")
        if record.get("can_rerun") is not None and type(record["can_rerun"]) is not bool:
            raise ValueError(f"{key} 的 can_rerun 应为 true、false 或 null")

    lines = [f"# {study['study_id']} 研究核对单", "仅检查元数据。证据未经核实，未计算数值或区间。"]
    for key, q in questions.items():
        text_fields(q, ("target", "estimand"))
        target = q["target"]
        if target not in TARGETS:
            raise ValueError(f"{key} 的 target 未识别")
        refs = selection(q.get("records"), records, f"{key}.records")
        scopes = selection(q.get("scopes"), SCOPES, f"{key}.scopes")
        if "contrast" in scopes and len(refs) < 2:
            raise ValueError(f"{key} 的对比问题至少需要两条记录")
        evidence = q.get("evidence", {})
        if not isinstance(evidence, dict) or not evidence.keys() <= EVIDENCE.keys():
            raise ValueError(f"{key} 的 evidence 应为使用已知证据键的对象")
        text_fields(evidence, tuple(evidence))

        lines.extend(["", f"## {key} · {TARGETS[target]} · {q['estimand']}"])
        checks = {"numerics"}
        if set(scopes) != {"envelope"}:
            checks.update(("inputs", "sampling"))
        if "population" in scopes:
            checks.add("population")
        if len(refs) > 1 or "joint" in scopes:
            checks.add("alignment")
        if "joint" in scopes or "contrast" in scopes:
            checks.add("dependence")
        if target != "simulation":
            checks.update(("discrepancy", "validation"))
        if target == "observation":
            checks.add("measurement")

        for ref in refs:
            r = records[ref]
            lines.append(f"- {ref} · {r['model']} · {r['condition']} · {r['response']} "
                         f"({r['unit']}, {r['shape']}) · {r['support']}。{DESIGNS[r['design']]}")
            if r["shape"] in ("series", "field"):
                lines.append("  - 标明提取顺序，勿将同一次运行的时空点当作独立样本。")
            if r["design"] in ("planned", "nominal", "unknown"):
                action = {True: "可规划补算，先核对输入依据。", False: "无法重算，查找已有样本或独立参考。",
                          None: "重算能力未知，先确认可用资料。"}
                lines.append("  - " + action[r.get("can_rerun")])
        lines.extend(f"- {SCOPES[s]}" for s in scopes)
        for name, label in EVIDENCE.items():
            if name in evidence:
                lines.append(f"- 待核对 · {label} · {evidence[name]}")
            elif name in checks:
                lines.append(f"- 未登记 · {label} · 补充依据或说明不适用原因。")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path, help="UTF-8 JSON 研究清单")
    args = parser.parse_args()
    try:
        print(plan(json.loads(args.study.read_text(encoding="utf-8-sig"))))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main()
