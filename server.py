#!/usr/bin/env python3
"""
高校专业综合评分系统 v6.0 — Web 服务器
124专业 x 6维度 x 8套权重预设 | 数据来源: MyCOS 2025 / NBS 2025 / 行业调研
纯 Python 标准库，零额外依赖。
启动: python server.py ，浏览器打开 http://localhost:8888
"""
import json, os, sys, webbrowser, threading, time, urllib.parse, io, gzip
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

# Fix Windows GBK encoding for emoji output
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except Exception:
        pass

ROOT = Path(__file__).parent

# ═══════════════ 维度定义 ═══════════════
DIMS = ["edu", "emp", "sal", "env", "comf", "stab"]
DIM_LABELS = {
    "edu": "升学潜力", "emp": "就业容易度", "sal": "薪资水平",
    "env": "工作环境", "comf": "工作舒适度", "stab": "职业稳定性"
}
DIM_HEADERS = ["升学", "就业", "薪资", "环境", "舒适", "稳定"]
DIM_ICONS = ["📚", "💼", "💰", "🏢", "😌", "🛡️"]

# ═══════════════ 维度评分标准 ═══════════════
DIM_RUBRIC = {
    "edu": {
        "desc": "研究生项目数量与质量、博士路径畅通度、保研率、交叉学科潜力",
        "high": "985/211保研率>25%, 博士点覆盖广, 可跨学科深造",
        "mid": "有硕士点但博士点少, 保研率10-20%",
        "low": "应用型专业, 以本科就业为主, 深造路径窄"
    },
    "emp": {
        "desc": "本科/硕士毕业6个月内去向落实率、行业需求量、招聘竞争度",
        "high": "毕业去向落实率>92%, 行业大量招人, 供不应求",
        "mid": "去向落实率85-92%, 供需基本平衡",
        "low": "去向落实率<85%, 岗位有限, 竞争激烈"
    },
    "sal": {
        "desc": "起薪+中期薪资(5-10年)相对全行业水平，参考NBS行业薪资",
        "high": "起薪>12K/月, 5年后>25K/月 (一线城市)",
        "mid": "起薪6-12K/月, 5年后12-25K/月",
        "low": "起薪<6K/月, 涨幅有限"
    },
    "env": {
        "desc": "工作物理环境: 10=现代化办公室/实验室, 5=工厂/混合, 1=野外/高危",
        "high": "恒温办公室/实验室, 城市CBD, 无物理危险",
        "mid": "办公室+现场混合, 偶有差旅/户外",
        "low": "工厂车间/野外/矿场/高危环境为主"
    },
    "comf": {
        "desc": "工作生活平衡WLB: 10=955不加班, 5=偶尔加班, 1=996+高强度",
        "high": "朝九晚五, 双休保障, 年假充足, 压力可控",
        "mid": "偶尔加班(每周<5h), 项目期适度繁忙",
        "low": "996/大小周常态, 24h on-call, 高压快节奏"
    },
    "stab": {
        "desc": "抗裁员能力、年龄歧视程度、行业生命周期、体制内岗位比例",
        "high": "体制内岗位多, 越老越吃香, 行业长期稳定",
        "mid": "有一定周期性波动, 中年后需转型管理",
        "low": "强周期性, 35岁危机明显, 行业波动大"
    }
}

# ═══════════════ 权重预设 ═══════════════
PRESETS = {
    "balanced": {
        "name": "🎯 均衡视角", "desc": "六维等权，全方位评估",
        "icon": "balance",
        "weights": {"edu": 1, "emp": 1, "sal": 1, "env": 1, "comf": 1, "stab": 1},
        "rationale": "升学·就业·薪资·环境·舒适·稳定同等重要。适合尚未明确方向、希望全面了解各专业综合实力的学生和家长。"
    },
    "high_salary": {
        "name": "💰 高薪导向", "desc": "薪资×5，追求经济回报",
        "icon": "trending_up",
        "weights": {"edu": 1, "emp": 1, "sal": 5, "env": 1, "comf": 0.5, "stab": 1},
        "rationale": "参考NBS 2025: IT/软件业年均24.9万居首，金融业21.3万第二。适合经济压力大或有明确财富目标的同学。⚠️高薪常伴高压与长工时。"
    },
    "employment": {
        "name": "💼 就业优先", "desc": "就业×4·薪资×3·稳定×2",
        "icon": "work",
        "weights": {"edu": 1, "emp": 4, "sal": 3, "env": 1, "comf": 1, "stab": 2},
        "rationale": "MyCOS 2025: 能源动力96.4%、电气95.8%就业率领跑。适合求稳求职的普通家庭考生，确保毕业即就业。"
    },
    "quality_of_life": {
        "name": "🌿 生活质量", "desc": "环境×4·舒适×4·稳定×3",
        "icon": "nature",
        "weights": {"edu": 1, "emp": 1, "sal": 1, "env": 4, "comf": 4, "stab": 3},
        "rationale": "约53%受访者存在加班现象，互联网996仍是常态。适合重视身心健康、拒绝'用命换钱'、追求WLB的同学。"
    },
    "grad_school": {
        "name": "📚 考研深造", "desc": "升学×5·环境×2，学术优先",
        "icon": "school",
        "weights": {"edu": 5, "emp": 1, "sal": 1, "env": 2, "comf": 1, "stab": 1},
        "rationale": "适合计划读研读博走学术道路的同学。基础学科(数理化生)升学路径最宽，工科中芯片/材料/航天等深造回报高。警惕学历通胀。"
    },
    "stable_career": {
        "name": "🛡️ 铁饭碗", "desc": "稳定×5·就业×3，体制首选",
        "icon": "shield",
        "weights": {"edu": 1, "emp": 3, "sal": 1, "env": 1, "comf": 2, "stab": 5},
        "rationale": "经济不确定性+互联网裁员潮下，985学生也挤向考公考编。推荐电气(电网)、核工程(中核)、航天(央企)、临床医学(体制内)等。"
    },
    "entrepreneur": {
        "name": "🚀 创业导向", "desc": "薪资×3·升学×3·就业×2",
        "icon": "rocket",
        "weights": {"edu": 3, "emp": 2, "sal": 3, "env": 1, "comf": 0.5, "stab": 0.5},
        "rationale": "适合有创业想法、不追求稳定的同学。CS/AI/金融/设计类专业创业门槛低，技术壁垒高。⚠️创业高风险，做好心理准备。"
    },
    "civil_service": {
        "name": "🏛️ 考公适配", "desc": "稳定×4·就业×3·舒适×3",
        "icon": "account_balance",
        "weights": {"edu": 1, "emp": 3, "sal": 1, "env": 3, "comf": 3, "stab": 4},
        "rationale": "适合以考公/考编/国企为目标的同学。法学/会计/中文/计算机/电气等专业在公务员招录中岗位多、适配度高。"
    }
}

# ═══════════════ 数据来源 ═══════════════
DATA_SOURCES = {
    "sources": [
        {"name": "麦可思研究院", "desc": "《2025年中国本科生就业蓝皮书》— 去向落实率、绿牌专业榜单、薪资排名、就业满意度", "url": "https://www.mycos.com.cn"},
        {"name": "国家统计局", "desc": "《2025年城镇单位就业人员年平均工资》— 19个行业门类薪资数据、区域差异", "url": "https://www.stats.gov.cn"},
        {"name": "教育部学位中心", "desc": "第五轮学科评估结果(2023)— 学科实力排名 A+/A/A-", "url": "https://www.cdgdc.edu.cn"},
        {"name": "工信部", "desc": "《十四五“信息化和工业化深度融合发展规划”》— 产业政策方向、重点领域", "url": "https://www.miit.gov.cn"},
        {"name": "知乎/脉脉/豆瓣", "desc": "行业职场真实反馈 — WLB、35岁危机、工作环境、公司评价", "url": ""},
        {"name": "BOSS直聘研究院", "desc": "《2025年应届生就业市场报告》— 行业需求变化、岗位竞争度", "url": "https://www.zhipin.com"},
    ],
    "key_findings": [
        "📈 能源动力类就业率96.4%全工科第一，电气类95.8%紧随其后",
        "🏅 2025绿牌专业: 电气工程、微电子、机械电子、新能源科学、车辆工程、机器人工程",
        "📉 计算机类就业率降至82.4%，首次低于全国均值86.7%，互联网红利期已过",
        "💰 IT/软件业年均248,752元全行业第一，金融业213,000元第二，科研技术182,064元第三",
        "⏰ 约53%受访者存在加班现象，互联网/金融996文化仍是常态",
        "🤖 AI/大模型对初级编程、翻译、基础设计岗位的替代压力显著上升",
        "🏥 人口老龄化+健康意识提升，医疗健康行业连续5年招聘增长超15%",
        "🔋 碳中和目标推动新能源/储能/电力行业人才需求爆发式增长",
        "🏗️ 房地产下行拖累土木/建筑类就业，但基础设施/水利仍保持稳定"
    ]
}

# ═══════════════ 安全响应头 ═══════════════
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}

# ═══════════════ 加载专业数据 ═══════════════
def load_majors():
    """从 JSON 文件加载专业数据"""
    p_v6 = ROOT / "majors_full_v6.json"
    p_orig = ROOT / "majors_full.json"
    p = p_v6 if p_v6.exists() else p_orig
    if p.exists():
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and len(data) > 0:
                return data
            print(f"[server] WARN: loaded {len(data) if isinstance(data, list) else 'invalid'} data from {p.name}")
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError) as e:
            print(f"[server] ERROR loading {p.name}: {e}")
    print(f"[server] ERROR: no data file found", flush=True)
    return []

MAJORS = load_majors()
print(f"[server] loaded {len(MAJORS)} majors")


class APIHandler(BaseHTTPRequestHandler):
    """HTTP 请求处理器"""
    # 减少默认超时
    timeout = 30

    def log_message(self, format, *args):
        """安静模式"""
        if self.path.startswith("/api/"):
            print(f"  {self.command} {self.path}")

    def _add_security_headers(self):
        """添加安全响应头"""
        for key, val in SECURITY_HEADERS.items():
            self.send_header(key, val)

    def _send_json(self, data, status=200):
        """发送 JSON 响应，自动 gzip 压缩"""
        body = json.dumps(data, ensure_ascii=False, indent=None).encode("utf-8")

        # gzip 压缩（大于 512 字节时启用）
        accept_encoding = self.headers.get("Accept-Encoding", "")
        use_gzip = "gzip" in accept_encoding.lower() and len(body) > 512
        if use_gzip:
            body = gzip.compress(body)

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-cache")
        if use_gzip:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", len(body))
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, rel_path, content_type):
        """发送静态文件，支持 ETag 缓存"""
        full = ROOT / rel_path
        if not full.exists():
            self.send_error(404, f"File not found: {rel_path}")
            return

        body = full.read_bytes()
        stat = full.stat()
        etag = f'"{stat.st_mtime}-{stat.st_size}"'

        # 检查客户端缓存
        if_none_match = self.headers.get("If-None-Match", "")
        if if_none_match == etag:
            self.send_response(304)
            self._add_security_headers()
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "public, max-age=3600")
        self.send_header("ETag", etag)
        self.send_header("Content-Length", len(body))
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _parse_qs(self):
        """解析查询参数"""
        parsed = urllib.parse.urlparse(self.path)
        return dict(urllib.parse.parse_qsl(parsed.query))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self._add_security_headers()
        self.end_headers()

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        params = self._parse_qs()

        # ─── 页面路由 ───
        if path == "/" or path == "/index.html":
            self._send_static("templates/index.html", "text/html; charset=utf-8")

        # ─── API 路由 ───
        elif path == "/api/majors":
            cat = params.get("category", "").strip()
            if cat and cat != "全部":
                majors = [m for m in MAJORS if m.get("category", "") == cat]
            else:
                majors = MAJORS
            self._send_json(majors)

        elif path == "/api/categories":
            cats = {}
            for m in MAJORS:
                c = m.get("category", "其他")
                cats[c] = cats.get(c, 0) + 1
            self._send_json([{"name": k, "count": v} for k, v in sorted(cats.items())])

        elif path == "/api/dims":
            self._send_json([
                {
                    "key": d, "label": DIM_LABELS[d],
                    "header": DIM_HEADERS[i], "icon": DIM_ICONS[i],
                    "rubric": DIM_RUBRIC.get(d, {})
                }
                for i, d in enumerate(DIMS)
            ])

        elif path == "/api/presets":
            self._send_json(PRESETS)

        elif path == "/api/rubric":
            self._send_json(DIM_RUBRIC)

        elif path == "/api/sources":
            self._send_json(DATA_SOURCES)

        elif path == "/api/search":
            q = params.get("q", "").strip().lower()
            if not q or len(q) < 1:
                self._send_json([])
                return
            results = []
            for m in MAJORS:
                score = 0
                name = m.get("name", "")
                if q in name.lower():
                    score = 100 if name.lower().startswith(q) else 80
                elif q in m.get("intro", "").lower():
                    score = 60
                elif q in m.get("subcategory", "").lower():
                    score = 70
                elif any(q in d.get("name", "").lower() for d in m.get("directions", [])):
                    score = 50
                if score > 0:
                    results.append({**m, "_search_score": score})
            results.sort(key=lambda x: x["_search_score"], reverse=True)
            self._send_json(results[:20])

        elif path == "/api/score":
            w_str = params.get("weights", "1,1,1,1,1,1")
            majors_filter = params.get("majors", "")
            cat = params.get("category", "")
            top_n = params.get("top", "0")

            # 输入验证
            try:
                w = [float(x) for x in w_str.split(",")]
            except ValueError:
                self._send_json({"error": "权重值必须为数字"}, 400)
                return
            if len(w) != 6:
                self._send_json({"error": "需要恰好6个权重值"}, 400)
                return
            # 限制权重范围防止极端值
            w = [max(0.0, min(10.0, x)) for x in w]
            try:
                top_n = int(top_n)
            except ValueError:
                top_n = 0

            weight_dict = dict(zip(DIMS, w))

            # 过滤
            selected = MAJORS
            if majors_filter:
                ids = set(majors_filter.split(","))
                selected = [m for m in MAJORS if m["id"] in ids]
            if cat and cat != "全部":
                selected = [m for m in selected if m.get("category", "") == cat]

            if not selected:
                self._send_json({"error": "没有匹配的专业"}, 404)
                return

            # 加权评分 — 始终基于全量数据计算 min/max 进行归一化
            # 这样即使只选 2 个专业对比，分数也有意义（不会永远是 100 vs 0）
            all_raw = [sum(weight_dict[d] * m["scores"][d] for d in DIMS) for m in MAJORS]
            mn, mx = min(all_raw), max(all_raw)

            raw_selected = [sum(weight_dict[d] * m["scores"][d] for d in DIMS) for m in selected]

            if mx == mn:
                norm = [50.0] * len(raw_selected)
            else:
                norm = [round((s - mn) / (mx - mn) * 100, 1) for s in raw_selected]

            results = []
            for m, s in zip(selected, norm):
                # Composite popularity score:
                # 35% weighted recent trend (2023-2025) + 25% employment + 20% salary + 20% AI resilience
                th = m.get("trend_history", {})
                recent_vals = [float(th.get(y, 5.0)) for y in ["2023", "2024", "2025"]]
                trend_recent = recent_vals[0] * 0.2 + recent_vals[1] * 0.3 + recent_vals[2] * 0.5
                emp = m["scores"].get("emp", 5)
                sal = m["scores"].get("sal", 5)
                ai_resilience = 10 - m.get("ai_risk", 5)
                popularity = round(trend_recent * 0.35 + emp * 0.25 + sal * 0.20 + ai_resilience * 0.20, 1)

                entry = {
                    "id": m["id"], "name": m["name"],
                    "category": m.get("category", ""),
                    "subcategory": m.get("subcategory", ""),
                    "scores": m["scores"], "final_score": s,
                    "intro": m.get("intro", ""),
                    "pros": m.get("pros", []), "cons": m.get("cons", []),
                    "daily": m.get("daily", ""),
                    "destinations": m.get("destinations", []),
                    "trend": m.get("trend", "stable"),
                    "trend_note": m.get("trend_note", ""),
                    "ai_risk": m.get("ai_risk", 5),
                    "school_sensitivity": m.get("school_sensitivity", 5),
                    "directions": m.get("directions", []),
                    "real_salary": m.get("real_salary", {}),
                    "study_difficulty": m.get("study_difficulty", 5),
                    "civil_service": m.get("civil_service", 5),
                    "gender_friendly": m.get("gender_friendly", 7),
                    "match_types": m.get("match_types", []),
                    "match_detail": m.get("match_detail", ""),
                    "trend_history": m.get("trend_history", {}),
                    "trend_analysis": m.get("trend_analysis", ""),
                    "history_note": m.get("history_note", ""),
                    "ai_analysis": m.get("ai_analysis", ""),
                    "recommend_schools": m.get("recommend_schools", {}),
                    "recommend_cities": m.get("recommend_cities", []),
                    "student_advice": m.get("student_advice", ""),
                    "popularity": popularity,
                }
                results.append(entry)

            results.sort(key=lambda x: x["final_score"], reverse=True)
            for i, r in enumerate(results):
                r["rank"] = i + 1

            if top_n > 0:
                results = results[:top_n]

            self._send_json(results)

        else:
            self.send_error(404, f"Not found: {path}")
            return


def open_browser(url):
    """自动打开浏览器 — 非阻塞，使用 subprocess 避免 webbrowser 卡死"""
    time.sleep(1.0)
    # 直接使用 subprocess，更可靠且不会卡死
    import subprocess
    try:
        if sys.platform == "win32":
            subprocess.Popen(["cmd", "/c", "start", url], shell=False)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", url])
        else:
            subprocess.Popen(["xdg-open", url])
    except Exception:
        # 最后 fallback
        try:
            webbrowser.open(url)
        except Exception:
            pass


def main():
    port = 8888
    for attempt in range(5):
        try:
            server = HTTPServer(("0.0.0.0", port + attempt), APIHandler)
            port = port + attempt
            break
        except OSError:
            if attempt == 4:
                print("Cannot start server, ports 8888-8892 all occupied")
                return
            continue

    url = f"http://localhost:{port}"
    print(f"[server v6.0] {url}  |  {len(MAJORS)} majors  |  Ctrl+C to stop")
    threading.Thread(target=open_browser, args=(url,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[server] stopped.")
        server.shutdown()


if __name__ == "__main__":
    main()
