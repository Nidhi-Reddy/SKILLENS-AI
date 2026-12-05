"""Static software-metrics engine (pure standard library).

Implements, for the project's own source code:
  * Size: physical LOC, source LOC (SLOC), comment / docstring / blank lines, comment ratio
  * McCabe cyclomatic complexity per function, with A-F ranks
  * Halstead metrics (vocabulary, length, volume, difficulty, effort)
  * Maintainability Index (SEI/Radon formulation, normalised to 0-100)
  * Chidamber & Kemerer object-oriented metrics per class: WMC, NOM, DIT, NOC, CBO, RFC, LCOM (Henderson-Sellers)
  * Module coupling: afferent Ca, efferent Ce, instability I = Ce / (Ca + Ce)
  * Code duplication (6-line normalised windows)
TypeScript/TSX files get an approximate regex-based report (size, functions, complexity).
"""
import ast
import hashlib
import math
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple, Optional

SKIP_DIRS = {"__pycache__", "node_modules", ".git", "dist", "venv", ".venv", "storage"}


def _rank_cc(cc: int) -> str:
    return "A" if cc <= 5 else "B" if cc <= 10 else "C" if cc <= 20 else "D" if cc <= 30 else "E" if cc <= 40 else "F"


def _rank_mi(mi: float) -> str:
    return "A" if mi >= 20 else "B" if mi >= 10 else "C"


class _CC(ast.NodeVisitor):
    """McCabe complexity of one function body (does not descend into nested defs/classes)."""
    def __init__(self):
        self.cc = 1

    def generic_visit(self, node):
        if isinstance(node, (ast.If, ast.For, ast.While, ast.AsyncFor, ast.ExceptHandler, ast.IfExp, ast.Assert)):
            self.cc += 1
        elif isinstance(node, ast.BoolOp):
            self.cc += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            self.cc += 1 + len(node.ifs)
        elif hasattr(ast, "match_case") and isinstance(node, ast.match_case):
            self.cc += 1
        super().generic_visit(node)

    def visit_FunctionDef(self, node):  # nested function: measured separately
        pass
    visit_AsyncFunctionDef = visit_FunctionDef
    visit_ClassDef = visit_FunctionDef
    visit_Lambda = visit_FunctionDef


def func_cc(fn: ast.AST) -> int:
    v = _CC()
    for stmt in fn.body:
        v.visit(stmt)
    return v.cc


OP_TYPES = (
    ast.If, ast.For, ast.While, ast.Return, ast.Try, ast.With,
    ast.Raise, ast.Assert, ast.Delete, ast.Yield, ast.Await,
    ast.Lambda, ast.Assign, ast.Call, ast.Subscript
)


def _collect_operator(n: ast.AST, ops: Counter) -> None:
    if isinstance(n, ast.BinOp):
        ops[type(n.op).__name__] += 1
    elif isinstance(n, ast.BoolOp):
        ops[type(n.op).__name__] += len(n.values) - 1
    elif isinstance(n, ast.UnaryOp):
        ops[type(n.op).__name__] += 1
    elif isinstance(n, ast.AugAssign):
        ops["Aug" + type(n.op).__name__] += 1
    elif isinstance(n, ast.Compare):
        for o in n.ops:
            ops[type(o).__name__] += 1
    elif isinstance(n, OP_TYPES):
        ops[type(n).__name__] += 1


def _collect_operand(n: ast.AST, operands: Counter) -> None:
    if isinstance(n, ast.Name):
        operands[n.id] += 1
    elif isinstance(n, ast.Attribute):
        operands["." + n.attr] += 1
    elif isinstance(n, ast.Constant):
        operands[repr(n.value)[:40]] += 1


def _collect_ops_and_operands(n: ast.AST, ops: Counter, operands: Counter) -> None:
    _collect_operator(n, ops)
    _collect_operand(n, operands)


def _halstead(tree: ast.AST) -> Dict[str, float]:
    ops, operands = Counter(), Counter()
    for n in ast.walk(tree):
        _collect_ops_and_operands(n, ops, operands)
    n1, n2, N1, N2 = len(ops), len(operands), sum(ops.values()), sum(operands.values())
    vocab, length = n1 + n2, N1 + N2
    vol = length * math.log2(vocab) if vocab > 1 else 0.0
    diff = (n1 / 2.0) * (N2 / float(n2)) if n2 else 0.0
    return {"n1": n1, "n2": n2, "N1": N1, "N2": N2, "vocabulary": vocab, "length": length, "volume": vol, "difficulty": diff, "effort": diff * vol}


def _collect_doc_lines(tree: ast.AST) -> set:
    doc_lines = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            f = n.body[0]
            if isinstance(f, ast.Expr) and isinstance(getattr(f, "value", None), ast.Constant) and isinstance(f.value.value, str):
                doc_lines.update(range(f.lineno, f.end_lineno + 1))
    return doc_lines


def _line_stats(code: str, tree: ast.AST) -> Dict[str, int]:
    lines = code.splitlines()
    doc_lines = _collect_doc_lines(tree)
    blank = sum(1 for l in lines if not l.strip())
    comment = sum(1 for l in lines if l.strip().startswith("#"))
    docs = len(doc_lines)
    sloc = max(0, len(lines) - blank - comment - docs)
    return {"loc": len(lines), "blank": blank, "comment": comment, "docstring": docs, "sloc": sloc}


def _maintainability(volume: float, cc: int, sloc: int, comment_ratio: float) -> float:
    if sloc == 0:
        return 100.0
    v = max(volume, 1.0)
    mi = 171 - 5.2 * math.log(v) - 0.23 * cc - 16.2 * math.log(max(sloc, 1)) + 50 * math.sin(math.sqrt(2.4 * comment_ratio))
    return max(0.0, min(100.0, mi * 100.0 / 171.0))


def _py_files(root: str) -> List[str]:
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        out += [os.path.join(dp, f) for f in fns if f.endswith(".py")]
    return sorted(out)


def _extract_ast_nodes(tree: ast.AST, rel: str):
    funcs, classes = [], []
    imports = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            cc = func_cc(n)
            length = (n.end_lineno or n.lineno) - n.lineno + 1
            params = len(n.args.args) + len(n.args.kwonlyargs)
            funcs.append({"file": rel, "name": n.name, "line": n.lineno, "cc": cc, "rank": _rank_cc(cc), "length": length, "params": params})
        elif isinstance(n, ast.ClassDef):
            classes.append((rel, n))
        elif isinstance(n, ast.ImportFrom) and n.module:
            imports.add(n.module)
        elif isinstance(n, ast.Import):
            imports.update(a.name for a in n.names)
    return funcs, classes, imports


def _extract_norm_lines(code: str):
    skip = ("(", ")", "else:", "try:", "pass", "return", "}")
    norm = []
    for i, l in enumerate(code.splitlines()):
        s = re.sub(r"\s+", " ", l.strip())
        if s and not s.startswith("#") and s not in skip:
            norm.append((i, s))
    return norm


def _compute_cbo_and_rfc(c: ast.ClassDef, names: set, methods: list) -> tuple[int, int]:
    refs, calls = set(), set()
    for n in ast.walk(c):
        if isinstance(n, ast.Name) and n.id in names and n.id != c.name:
            refs.add(n.id)
        if isinstance(n, ast.Call):
            calls.add(n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "?"))
    cbo = len(refs)
    rfc = len(methods) + len(calls)
    return cbo, rfc


def _analyze_ts_file(p: str, base: str) -> Dict[str, Any]:
    code = open(p, encoding="utf-8", errors="ignore").read()
    lines = code.splitlines()
    blank = sum(1 for l in lines if not l.strip())
    comment = sum(1 for l in lines if l.strip().startswith(("//", "/*", "*")))
    fn_cnt = len(re.findall(r"\bfunction\b|=>\s*[{(]?|\b(?:async\s+)?\w+\s*\([^)]*\)\s*(?::\s*[\w<>\[\]|]+\s*)?\{", code))
    branches = len(re.findall(r"\bif\s*\(|\bfor\s*\(|\bwhile\s*\(|\bcase\s+|&&|\|\||\?\s|\bcatch\s*\(", code))
    comps = len(re.findall(r"export default function|export function [A-Z]|const [A-Z]\w+\s*[:=]\s*(?:\([^)]*\)|React\.FC)", code))
    return {
        "path": os.path.relpath(p, base).replace("\\", "/"), "loc": len(lines), "sloc": len(lines) - blank - comment,
        "comment_lines": comment, "functions": fn_cnt, "cc_total": branches + 1, "cc_avg": round((branches + 1) / max(1, fn_cnt), 2),
        "components": comps
    }


def _calc_ranking_gains(items, top_k, y_true, k):
    mrr = next((1.0 / i for i, (r, _) in enumerate(items, start=1) if r == 1), 0.0)
    dcg = sum((2 ** r - 1) / math.log2(i + 1) for i, (r, _) in enumerate(top_k, start=1))
    idcg = sum((2 ** r - 1) / math.log2(i + 1) for i, r in enumerate(sorted(y_true, reverse=True)[:k], start=1))
    return mrr, (round(dcg / idcg, 4) if idcg else 0.0)


def _build_class_hierarchy(classes_raw):
    names = {c.name for _, c in classes_raw}
    bases_of = {}
    for _, c in classes_raw:
        cur_bases = []
        for b in c.bases:
            if isinstance(b, ast.Name):
                cur_bases.append(b.id)
            elif isinstance(b, ast.Attribute):
                cur_bases.append(b.attr)
            else:
                cur_bases.append("?")
        bases_of[c.name] = cur_bases
    noc = Counter(b for bs in bases_of.values() for b in bs if b in names)
    return names, bases_of, noc


def _compute_dit(name: str, bases_of: dict, names: set, seen=()) -> int:
    bs = bases_of.get(name, [])
    if name in seen or not bs:
        return 0
    return 1 + max((_compute_dit(b, bases_of, names, seen + (name,)) if b in names else 1) for b in bs)


def _aggregate_file_stats(files: list):
    sloc = loc = comments = 0
    vol = effort = mi_w_sum = 0.0
    for f in files:
        sloc += f["sloc"]
        loc += f["loc"]
        comments += f["comment_lines"] + f["docstring_lines"]
        vol += f["volume"]
        effort += f["effort"]
        mi_w_sum += f["mi"] * f["sloc"]
    mi_w = mi_w_sum / float(max(1, sloc))
    return sloc, loc, comments, vol, effort, mi_w


def _aggregate_func_stats(funcs: list):
    if not funcs:
        return [1], 1, 1, 0
    cc_all = []
    over_10 = 0
    for f in funcs:
        c = f["cc"]
        cc_all.append(c)
        if c > 10:
            over_10 += 1
    avg_cc = round(sum(cc_all) / len(cc_all), 2)
    max_cc = max(cc_all)
    return cc_all, avg_cc, max_cc, over_10


def _aggregate_ck_stats(ck: list):
    if not ck:
        return 0.0, 0.0
    wmc_sum = sum(c["WMC"] for c in ck)
    cbo_sum = sum(c["CBO"] for c in ck)
    n = max(1, len(ck))
    return round(wmc_sum / n, 2), round(cbo_sum / n, 2)


def _aggregate_ts_stats(ts_files: list):
    ts_loc = 0
    ts_comps = 0
    for f in ts_files:
        ts_loc += f["loc"]
        ts_comps += f.get("components", 0)
    return ts_loc, ts_comps


def _extract_self_attrs(methods):
    use = defaultdict(set)
    for m in methods:
        for n in ast.walk(m):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self":
                use[n.attr].add(m.name)
    method_names = {m.name for m in methods}
    return {a: ms for a, ms in use.items() if a not in method_names}


def _resolve_project_module(i: str, project: set):
    return next((p for p in project if p == i or p.startswith(i + ".") or i.startswith(p + ".")), None)


def _compute_module_coupling(modules: Dict[str, set], project: set):
    ce = {}
    for m, imps in modules.items():
        targets = set()
        for i in imps:
            t = _resolve_project_module(i, project)
            if t and t != m:
                targets.add(t)
        ce[m] = targets
    ca = Counter(t for targets in ce.values() for t in targets)
    return ce, ca


class SoftwareMetricsCalculator:
    @staticmethod
    def _file_record(path: str, base: str):
        """Metrics for one Python file. Returns (file_record, function_records, class_nodes, imports, normalised_lines) or None."""
        try:
            code = open(path, encoding="utf-8", errors="ignore").read()
            tree = ast.parse(code)
        except SyntaxError:
            return None
        rel = os.path.relpath(path, base).replace("\\", "/")
        ls, hal = _line_stats(code, tree), _halstead(tree)
        funcs, classes, imports = _extract_ast_nodes(tree, rel)
        total_cc = sum(f["cc"] for f in funcs) or 1
        ratio = (ls["comment"] + ls["docstring"]) / float(max(1, ls["loc"]))
        mi = _maintainability(hal["volume"], total_cc, ls["sloc"], ratio)
        rec = {
            "path": rel, "loc": ls["loc"], "sloc": ls["sloc"], "comment_lines": ls["comment"],
            "docstring_lines": ls["docstring"], "blank_lines": ls["blank"], "functions": len(funcs),
            "cc_total": total_cc, "cc_avg": round(total_cc / max(1, len(funcs)), 2),
            "volume": round(hal["volume"], 1), "difficulty": round(hal["difficulty"], 1),
            "effort": round(hal["effort"], 0), "mi": round(mi, 1), "mi_rank": _rank_mi(mi)
        }
        norm = _extract_norm_lines(code)
        return rec, funcs, classes, imports, norm

    @staticmethod
    def _class_metrics(classes_raw) -> List[Dict[str, Any]]:
        names, bases_of, noc = _build_class_hierarchy(classes_raw)
        out = []
        for rel, c in classes_raw:
            methods = [n for n in c.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            cbo, rfc = _compute_cbo_and_rfc(c, names, methods)
            wmc = sum(func_cc(m) for m in methods)
            loc = (c.end_lineno or c.lineno) - c.lineno + 1
            dit_val = _compute_dit(c.name, bases_of, names)
            out.append({"file": rel, "class": c.name, "WMC": wmc, "NOM": len(methods), "DIT": dit_val, "NOC": noc.get(c.name, 0),
                        "CBO": cbo, "RFC": rfc, "LCOM": SoftwareMetricsCalculator._lcom(methods), "loc": loc})
        return out

    @staticmethod
    def _lcom(methods) -> float:
        """Henderson-Sellers LCOM*: (mean(methods accessing each attribute) - m) / (1 - m)."""
        attrs = _extract_self_attrs(methods)
        if len(methods) <= 1 or not attrs:
            return 0.0
        mean_mf = sum(len(v) for v in attrs.values()) / float(len(attrs))
        return round(max(0.0, (mean_mf - len(methods)) / (1 - len(methods))), 2)

    @staticmethod
    def _coupling(modules: Dict[str, set]) -> List[Dict[str, Any]]:
        project = set(modules)
        ce, ca = _compute_module_coupling(modules, project)
        rows = []
        for m in sorted(project):
            e, a = len(ce.get(m, ())), ca.get(m, 0)
            instability = round(e / float(e + a), 2) if (e + a) else 0.0
            rows.append({"module": m, "Ca": a, "Ce": e, "instability": instability})
        return rows

    @staticmethod
    def _duplication(all_norm: Dict[str, list]) -> float:
        windows, total = defaultdict(int), 0
        for rel, norm in all_norm.items():
            total += len(norm)
            for k in range(len(norm) - 5):
                windows[hashlib.md5("\n".join(l for _, l in norm[k:k + 6]).encode()).hexdigest()] += 1
        dup = sum(v for v in windows.values() if v > 1)
        return round(100.0 * min(1.0, dup / float(max(1, total))), 1)

    @staticmethod
    def analyze_python(roots: List[str], base: str) -> Dict[str, Any]:
        files, funcs, classes_raw, modules, norms = [], [], [], {}, {}
        for root in roots:
            for path in _py_files(root):
                res = SoftwareMetricsCalculator._file_record(path, base)
                if not res:
                    continue
                rec, fns, cls, imports, norm = res
                files.append(rec)
                funcs += fns
                classes_raw += cls
                modules[rec["path"][:-3].replace("/", ".")] = imports
                norms[rec["path"]] = norm
        return {
            "files": files, "functions": funcs, "ck": SoftwareMetricsCalculator._class_metrics(classes_raw),
            "coupling": SoftwareMetricsCalculator._coupling(modules),
            "duplication_pct": SoftwareMetricsCalculator._duplication(norms)
        }

    @staticmethod
    def analyze_typescript(root: str, base: str) -> Dict[str, Any]:
        files = []
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for f in fns:
                if f.endswith((".ts", ".tsx")):
                    files.append(_analyze_ts_file(os.path.join(dp, f), base))
        return {"files": files}

    @staticmethod
    def _summary_block(py: Dict[str, Any], ts: Dict[str, Any]) -> Dict[str, Any]:
        files, funcs, ck = py["files"], py["functions"], py["ck"]
        sloc, loc, comments, vol, effort, mi_w = _aggregate_file_stats(files)
        cc_all, avg_cc, max_cc, over_10 = _aggregate_func_stats(funcs)
        avg_wmc, avg_cbo = _aggregate_ck_stats(ck)
        ts_files = ts["files"]
        ts_loc, ts_comps = _aggregate_ts_stats(ts_files)

        summary = {
            "python_files": len(files), "loc": loc, "sloc": sloc, "comment_ratio": round(comments / float(max(1, loc)), 3),
            "functions": len(funcs), "classes": len(ck), "avg_cc": avg_cc,
            "max_cc": max_cc, "functions_cc_over_10": over_10,
            "maintainability_index": round(mi_w, 1), "mi_rank": _rank_mi(mi_w),
            "halstead_volume": round(vol, 0), "halstead_effort": round(effort, 0),
            "duplication_pct": py["duplication_pct"],
            "avg_wmc": avg_wmc, "avg_cbo": avg_cbo,
            "ts_files": len(ts_files), "ts_loc": ts_loc, "ts_components": ts_comps
        }
        summary.update({"total_files": len(files), "total_lines_of_code": loc, "total_comment_lines": comments, "avg_cyclomatic_complexity": summary["avg_cc"]})
        return summary

    @staticmethod
    def calculate_codebase_metrics(target_dir: str = "backend", project_root: Optional[str] = None) -> Dict[str, Any]:
        from backend.config import ROOT_DIR
        base = project_root or ROOT_DIR
        py = SoftwareMetricsCalculator.analyze_python([os.path.join(base, d) for d in ("backend", "ml")], base)
        ts = SoftwareMetricsCalculator.analyze_typescript(os.path.join(base, "frontend", "src"), base)
        summary = SoftwareMetricsCalculator._summary_block(py, ts)
        ranks = Counter(f["rank"] for f in py["functions"])
        mi_w = summary["maintainability_index"]
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(), "summary": summary,
            "cc_rank_distribution": {k: ranks.get(k, 0) for k in "ABCDEF"},
            "files": sorted(py["files"], key=lambda f: f["mi"]),
            "hotspots": sorted(py["functions"], key=lambda f: -f["cc"])[:10],
            "ck": sorted(py["ck"], key=lambda c: -c["WMC"]),
            "coupling": sorted(py["coupling"], key=lambda c: -c["instability"]),
            "typescript": sorted(ts["files"], key=lambda f: -f["cc_total"]),
            "total_files": summary["python_files"], "total_lines_of_code": summary["loc"],
            "total_comment_lines": summary["total_comment_lines"],
            "avg_cyclomatic_complexity": summary["avg_cc"], "halstead_volume": summary["halstead_volume"],
            "maintainability_index": mi_w,
            "status": "EXCELLENT" if mi_w >= 65 else "GOOD" if mi_w >= 40 else "NEEDS ATTENTION"
        }

    @staticmethod
    def calculate_recruitment_metrics(y_true: List[int], y_pred: List[float], k: int = 3) -> Dict[str, float]:
        """Precision@K, Recall@K, MRR and NDCG for a scored ranking. Returns zeros for empty input (never invented values)."""
        if not y_true or not y_pred:
            return {"precision_at_k": 0.0, "recall_at_k": 0.0, "mrr": 0.0, "ndcg": 0.0}
        items = sorted(zip(y_true, y_pred), key=lambda x: x[1], reverse=True)
        top_k = items[:k]
        rel_count = sum(1 for r, _ in top_k if r == 1)
        total_rel = sum(1 for r in y_true if r == 1)
        mrr, ndcg = _calc_ranking_gains(items, top_k, y_true, k)
        return {
            "precision_at_k": round(rel_count / float(k), 4),
            "recall_at_k": round(rel_count / float(total_rel), 4) if total_rel else 0.0,
            "mrr": round(mrr, 4), "ndcg": ndcg
        }
